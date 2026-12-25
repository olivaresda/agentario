"""Proyecta la caja semana a semana en varios escenarios.

  python flujo.py proyectar config.json salida.xlsx
"""
import calendar
import datetime as dt
import json
import sys
from decimal import Decimal
from pathlib import Path

from planillas import Libro, Problema, corre, fecha, lee_config, normal, pesos, redondea, tabla

CERO = Decimal(0)
D = lambda x: Decimal(str(x))


def lee_vencimientos(cfg, nombre, avisos):
    c = cfg.get(nombre)
    if not c:
        return []
    filas, av = tabla(c["archivo"], {k: c.get(k) for k in ("quien", "vence", "monto", "documento")}, c.get("hoja"),
                      numericas=("monto",), fechas=("vence",))
    avisos += av
    salida = []
    for f in filas:
        if f["monto"] in (None, CERO):
            continue
        if f["vence"] is None:
            raise Problema(f"{f['_archivo']}, fila {f['_fila']}: «{f['quien']}» no tiene fecha de vencimiento")
        if f["monto"] < 0:
            avisos.append(f"{f['_archivo']}, fila {f['_fila']}: monto negativo de {f['quien']}; lo resté.")
        salida.append(f)
    return salida


def fechas_recurrentes(r, ini, fin):
    desde = max(fecha(r["desde"]), ini) if r.get("desde") else ini
    hasta = min(fecha(r["hasta"]), fin) if r.get("hasta") else fin
    if r["cada"] == "semana":
        d = ini + dt.timedelta(days=int(r.get("dia", 5)) - 1)
        while d <= hasta:
            if d >= desde:
                yield d
            d += dt.timedelta(days=7)
    elif r["cada"] == "mes":
        a, m = ini.year, ini.month
        while dt.date(a, m, 1) <= hasta:
            d = dt.date(a, m, calendar.monthrange(a, m)[1])
            if normal(r["dia"]) == "ultimo habil":
                d -= dt.timedelta(days=max(0, d.weekday() - 4))
            else:
                d = d.replace(day=min(int(r["dia"]), d.day))
            if desde <= d <= hasta:
                yield d
            a, m = (a + 1, 1) if m == 12 else (a, m + 1)
    elif r["cada"] == "una vez":
        d = fecha(r["fecha"])
        if ini <= d <= fin:
            yield d
    else:
        raise Problema(f"«{r['concepto']}»: «cada» debe ser semana, mes o una vez")


def aplica(cfg, cobros, pagos, cambios):
    """Devuelve cobros, pagos y recurrentes con los cambios de fecha y movimientos únicos de una decisión."""
    cobros, pagos, rec = [dict(f) for f in cobros], [dict(f) for f in pagos], list(cfg.get("recurrentes", []))
    for m in cambios.get("mover", []):
        hallados = [f for f in cobros + pagos if normal(f.get("documento")) == normal(m["documento"])]
        if len(hallados) != 1:
            raise Problema(f"«{m['documento']}» aparece {len(hallados)} veces en las listas; para moverlo debe estar una sola vez (indica la columna «documento»)")
        hallados[0]["vence"] = fecha(m["a"])
    rec += [dict(u, cada="una vez") for u in cambios.get("una_vez", [])]
    return cobros, pagos, rec


def movimientos(cfg, esc, cobros, pagos, recurrentes, ini, sem):
    """Lista de (fecha, tipo, concepto, monto, fuente) del escenario; lo que cae fuera del plazo va aparte."""
    fin = ini + dt.timedelta(days=7 * sem - 1)
    dias = lambda n: dt.timedelta(days=int(n))
    atraso = dias(esc.get("atraso_dias", 0))
    propio = {normal(k): dias(v) for k, v in cfg.get("atraso_por_cliente", {}).items()}
    ventas, gastos = D(esc.get("ventas", 1)), D(esc.get("gastos", 1))
    venc = cfg.get("vencidos", {"criterio": "excluir"})
    dentro, fuera = [], []

    def anota(d, *resto):
        (fuera if d > fin else dentro).append((d, *resto))

    nombre = lambda f: f["quien"] + (f" {f['documento']}" if f.get("documento") else "")
    for f in cobros:
        cita = f"{f['_archivo']}, fila {f['_fila']}"
        if f["vence"] < ini:
            if venc["criterio"] == "excluir":
                fuera.append((f["vence"], "Cobros", f"{nombre(f)} (vencido, no contado)", f["monto"], cita))
            else:
                parte = redondea(f["monto"] * D(venc.get("porcentaje", 100)) / 100, 2)
                anota(ini + dias(7 * (int(venc["semana"]) - 1)) + atraso, "Cobros", f"{nombre(f)} (vencido)", parte, cita)
                if parte != f["monto"]:
                    fuera.append((f["vence"], "Cobros", f"{nombre(f)} (vencido, parte no contada)", f["monto"] - parte, cita))
        else:
            anota(f["vence"] + atraso + propio.get(normal(f["quien"]), dias(0)), "Cobros", nombre(f), f["monto"], cita)
    for v in lista_ventas(cfg):
        espera, abiertos = int(v.get("dias_cobro", 0)), int(v.get("dias_abierto", 7))
        for s in range(sem):
            total = redondea(D(v["por_semana"][s] if isinstance(v["por_semana"], list) else v["por_semana"]) * ventas, 2)
            diario = redondea(total / abiertos, 2)
            for k in range(abiertos):  # la venta de la semana se reparte por igual entre los días abiertos
                anota(ini + dias(7 * s + k + espera) + (atraso if espera else dias(0)), "Ventas nuevas",
                      v.get("concepto", "Ventas") + f", semana {s+1}", diario if k < abiertos - 1 else total - diario * (abiertos - 1), "supuesto")
    for f in pagos:
        anota(max(f["vence"], ini), "Proveedores", nombre(f) + (" (vencido)" if f["vence"] < ini else ""), -f["monto"],
              f"{f['_archivo']}, fila {f['_fila']}")
    for r in recurrentes:
        if r["tipo"] not in ("ingreso", "egreso"):
            raise Problema(f"«{r['concepto']}»: el tipo debe ser ingreso o egreso")
        for d in fechas_recurrentes(r, ini, fin):
            m = D(r["monto"])
            if r["tipo"] == "egreso":
                m = -redondea(m * (gastos if r.get("variable", False) else 1), 2)
            anota(d, r.get("grupo", "Gastos fijos y otros" if r["tipo"] == "egreso" else "Otros ingresos"), r["concepto"], m, "supuesto")
    return dentro, fuera


def lista_ventas(cfg):
    v = cfg.get("ventas_nuevas") or []
    return v if isinstance(v, list) else [v]


def dia_a_dia(dentro, saldo0, ini, sem):
    """Saldo al cierre de cada día: una semana puede cerrar bien y aun así haber estado en rojo el viernes."""
    por_dia = {}
    for m in dentro:
        por_dia[m[0]] = por_dia.get(m[0], CERO) + m[3]
    saldo, serie = saldo0, []
    for k in range(7 * sem):
        d = ini + dt.timedelta(days=k)
        saldo += por_dia.get(d, CERO)
        serie.append((d, saldo))
    return serie


def critico(serie):
    peor = min(serie, key=lambda x: x[1])
    return next((x for x in serie if x[1] < 0), None), peor


def proyectar(ruta, salida):
    cfg = lee_config(ruta)
    avisos = []
    cobros, pagos = lee_vencimientos(cfg, "cobros", avisos), lee_vencimientos(cfg, "pagos", avisos)
    ini, sem = fecha(cfg["inicio"]), int(cfg.get("semanas", 13))
    saldo0, minimo = D(cfg["saldo_inicial"]), D(cfg.get("caja_minima", 0))
    if "base" not in cfg["escenarios"]:
        raise Problema("falta el escenario «base»")
    vencidos = sum((f["monto"] for f in cobros if f["vence"] < ini), CERO)
    if vencidos and "vencidos" not in cfg:
        raise Problema(f"hay {pesos(vencidos)} en cobros ya vencidos al {ini:%d-%m-%Y}. Pregunta qué hacer con ellos y anótalo en «vencidos»")

    rec = cfg.get("recurrentes", [])
    if pagos and any(r.get("variable") and r["cada"] == "semana" and not r.get("desde") for r in rec):
        avisos.append("Hay facturas de proveedores por pagar y además compras semanales desde la primera semana. Si compras a crédito, "
                      "estás contando dos veces: usa «desde» con la fecha del primer pago de las compras nuevas.")
    if any(f["vence"] >= ini for f in cobros) and not any(int(v.get("dias_cobro", 0)) for v in lista_ventas(cfg)):
        avisos.append("Tienes clientes a crédito, pero no hay ventas nuevas a crédito en los supuestos: después de la última factura esos ingresos caen a cero.")

    L = Libro(salida)
    hr = L.hoja("Resumen", f"Flujo de caja: {sem} semanas desde el {ini:%d-%m-%Y}",
                f"{cfg.get('empresa', '')} · Cifras en {cfg.get('moneda', '$')}. Es una proyección: depende de los supuestos de la última hoja.",
                (22, 18, 18, 18, 22, 22, 26, 26))
    L.fila(hr, 3, ["Escenario", "Saldo final", "Saldo más bajo", "Semana más baja", "Primera semana bajo cero",
                   f"Primera semana bajo el mínimo ({pesos(minimo)})", "Primer día bajo cero*", "Día más bajo*"], "cab")
    grafico = L.wb.add_chart({"type": "line"})
    colores = ["#2E5BFF", "#B3261E", "#0F7F57", "#C98A00"]
    resumen, todos = {}, []
    for i, (nombre, esc) in enumerate(cfg["escenarios"].items()):
        dentro, fuera = movimientos(cfg, esc, cobros, pagos, rec, ini, sem)
        serie = dia_a_dia(dentro, saldo0, ini, sem)
        rojo, dia_peor = critico(serie)
        sem_de = lambda m: (m[0] - ini).days // 7
        grupos = list(dict.fromkeys(m[1] for m in sorted(dentro, key=lambda m: m[3] < 0)))
        h = L.hoja(nombre.capitalize(), f"Escenario {nombre}", "Los totales y saldos son fórmulas: cambia un monto de esta hoja y verás el efecto en los saldos y en el Resumen.",
                   (24,) + (13,) * sem)
        h.freeze_panes(5, 1)
        L.fila(h, 3, ["Semana"] + [f"{s+1}" for s in range(sem)], "cab")
        L.fila(h, 4, ["Desde"] + [ini + dt.timedelta(days=7 * s) for s in range(sem)], ["texto"] + ["fecha"] * sem)
        col = lambda s: L_col(s + 1)
        matriz = {g: [sum((m[3] for m in dentro if m[1] == g and sem_de(m) == s), CERO) for s in range(sem)] for g in grupos}
        r0 = 6
        L.fila(h, 5, ["Saldo inicial"] + [None] * sem, "num")
        for k, g in enumerate(grupos):
            L.fila(h, r0 + k, [g] + matriz[g], ["texto"] + ["num"] * sem)
        rn, rs = r0 + len(grupos), r0 + len(grupos) + 1
        saldos, saldo = [], saldo0
        for s in range(sem):
            neto = sum((matriz[g][s] for g in grupos), CERO)
            L.pon(h, 5, s + 1, saldo0 if s == 0 else (f"={col(s-1)}{rs+1}", saldo), "num")
            L.pon(h, rn, s + 1, (f"=SUM({col(s)}{r0+1}:{col(s)}{rn})" if grupos else "=0", neto), "num")
            saldo += neto
            L.pon(h, rs, s + 1, (f"={col(s)}6+{col(s)}{rn+1}", saldo), "total")
            saldos.append(saldo)
        L.pon(h, 5, 0, "Saldo inicial")
        L.pon(h, rn, 0, "Movimiento neto")
        L.pon(h, rs, 0, "Saldo final", "totalt")
        rango = f"'{nombre.capitalize()}'!B{rs+1}:{col(sem-1)}{rs+1}"
        peor = min(range(sem), key=lambda s: saldos[s])
        primera = lambda lim: next((s + 1 for s in range(sem) if saldos[s] < lim), None)
        cero, bajo = primera(CERO), primera(minimo)
        L.fila(hr, 4 + i, [nombre.capitalize(), (f"='{nombre.capitalize()}'!{col(sem-1)}{rs+1}", saldos[-1]), (f"=MIN({rango})", saldos[peor]),
                           (f'="Semana "&MATCH(MIN({rango}),{rango},0)', f"Semana {peor+1}"),
                           (f'=IFERROR("Semana "&MATCH(TRUE,INDEX({rango}<0,0),0),"Ninguna")', f"Semana {cero}" if cero else "Ninguna"),
                           (f'=IFERROR("Semana "&MATCH(TRUE,INDEX({rango}<{minimo},0),0),"Ninguna")', f"Semana {bajo}" if bajo else "Ninguna"),
                           f"{rojo[0]:%d-%m-%Y}: {pesos(rojo[1])}" if rojo else "Ninguno", f"{dia_peor[0]:%d-%m-%Y}: {pesos(dia_peor[1])}"],
               ["texto", "num", "num", "texto", "texto", "texto", "mal" if rojo else "bien", "mal" if dia_peor[1] < 0 else "ojo" if dia_peor[1] < minimo else "bien"])
        grafico.add_series({"name": nombre.capitalize(), "categories": f"='{nombre.capitalize()}'!$B$4:${col(sem-1)}$4",
                            "values": f"='{nombre.capitalize()}'!$B${rs+1}:${col(sem-1)}${rs+1}",
                            "line": {"color": colores[i % 4], "width": 2.25}})
        resumen[nombre] = {"saldo_final": str(saldos[-1]), "saldo_minimo": str(saldos[peor]), "semana_minima": peor + 1,
                           "primera_semana_negativa": cero, "primera_bajo_minimo": bajo, "saldos": [str(x) for x in saldos],
                           "primer_dia_negativo": rojo and {"fecha": str(rojo[0]), "saldo": str(rojo[1])},
                           "dia_mas_bajo": {"fecha": str(dia_peor[0]), "saldo": str(dia_peor[1])},
                           "saldo_diario": {str(d): str(x) for d, x in serie},
                           "fuera_del_plazo": [{"fecha": str(f[0]), "tipo": f[1], "concepto": f[2], "monto": str(f[3]), "fuente": f[4]} for f in fuera]}
        juntos = {}
        for m in dentro:
            k = (sem_de(m), m[1], m[2], m[4])
            f0, x = juntos.get(k, (m[0], CERO))
            juntos[k] = (min(f0, m[0]), x + m[3])
        todos += [(nombre, k[0], d, k[1], k[2], x, k[3]) for k, (d, x) in juntos.items()]
        print(f"{nombre}: " + (f"primer día en rojo, {rojo[0]:%d-%m-%Y} con {pesos(rojo[1])}" if rojo else "nunca queda en rojo")
              + f"; día más bajo, {dia_peor[0]:%d-%m-%Y} con {pesos(dia_peor[1])}")
        print(f"   Al cierre de semana: {'bajo cero desde la ' + str(cero) + ' (' + pesos(saldos[cero-1]) + ')' if cero else 'nunca bajo cero'}; "
              f"{'bajo el mínimo desde la ' + str(bajo) if bajo else 'siempre sobre el mínimo'}; saldo final {pesos(saldos[-1])}")
        pend = sum((f[3] for f in fuera if f[3] > 0), CERO)
        if pend:
            print(f"   No contado en el plazo: {pesos(pend)} en ingresos ({sum(f[3] > 0 for f in fuera)} partidas)")
        limite = rojo[0] if rojo else dia_peor[0]
        mayores = sorted((m for m in dentro if m[0] <= limite), key=lambda m: m[3])[:3]
        print(f"   Mayores salidas hasta el {limite:%d-%m}: " + "; ".join(f"{m[2]} {pesos(-m[3])} ({m[0]:%d-%m})" for m in mayores))
    hr.write(4 + len(cfg["escenarios"]), 0, "* Día a día, con las ventas repartidas por igual en la semana. Se calculó al crear la planilla y no cambia si editas montos.")
    grafico.set_title({"name": "Saldo al cierre de cada semana"})
    grafico.set_size({"width": 860, "height": 340})
    grafico.set_legend({"position": "bottom"})
    grafico.set_y_axis({"num_format": "#,##0", "major_gridlines": {"visible": True, "line": {"color": "#DCE4F5"}}})
    grafico.set_x_axis({"name": "Semana", "label_position": "low"})
    hr.insert_chart(6 + len(cfg["escenarios"]), 0, grafico)

    decisiones = cfg.get("decisiones", [])
    if decisiones:
        nombres = list(cfg["escenarios"])
        h = L.hoja("Decisiones", "Qué pasa si haces cada cosa", "Día más bajo y primer día en rojo de todo el período, por escenario.", (46,) + (22,) * (2 * len(nombres)))
        L.fila(h, 3, ["Decisión"] + [x for n in nombres for x in (f"{n.capitalize()}: día más bajo", f"{n.capitalize()}: primer día en rojo")], "cab")
        print("Decisiones probadas:")
        for k, dec in enumerate([{"nombre": "Sin cambios"}] + decisiones):
            c2, p2, r2 = aplica(cfg, cobros, pagos, dec)
            fila, partes = [dec["nombre"]], []
            for n in nombres:
                d2, _ = movimientos(cfg, cfg["escenarios"][n], c2, p2, r2, ini, sem)
                s2 = dia_a_dia(d2, saldo0, ini, sem)
                rojo, peor_dia = critico(s2)
                fila += [f"{pesos(peor_dia[1])} ({peor_dia[0]:%d-%m})", f"{rojo[0]:%d-%m} ({pesos(rojo[1])})" if rojo else "nunca"]
                partes.append(f"{n}: " + (f"en rojo desde el {rojo[0]:%d-%m} ({pesos(rojo[1])}), mínimo {pesos(peor_dia[1])}" if rojo else f"nunca en rojo, mínimo {pesos(peor_dia[1])}"))
                resumen[n].setdefault("decisiones", {})[dec["nombre"]] = {str(d): str(x) for d, x in s2}
            L.fila(h, 4 + k, fila, ["texto"] + [e for j in range(len(nombres)) for e in ("texto", "bien" if fila[2 + 2 * j] == "nunca" else "mal")])
            print(f"  - {dec['nombre']}. " + " | ".join(partes))

    h = L.hoja("Movimientos", "Todo lo que entra y sale, con su fuente", "Es el respaldo de los escenarios: cambiar algo aquí no los modifica.", (14, 10, 13, 22, 40, 16, 34))
    L.fila(h, 3, ["Escenario", "Semana", "Fecha", "Tipo", "Concepto", "Monto", "Fuente"], "cab")
    for k, (n, s, d, t, c, x, f) in enumerate(sorted(todos, key=lambda x: (list(cfg["escenarios"]).index(x[0]), x[1], -x[5]))):
        L.fila(h, 4 + k, [n, s + 1, d, t, c, x, f], ["texto", "num", "fecha", "texto", "texto", "num", "texto"])
    if todos:
        h.autofilter(3, 0, 3 + len(todos), 6)

    h = L.hoja("Supuestos", "Supuestos y avisos", "", (46, 70))
    ven = cfg.get("vencidos", {})
    pct = lambda x: "sin cambio" if D(x) == 1 else f"{(D(x) - 1) * 100:+.0f}%"
    cuando = lambda r: f"cada semana, día {r.get('dia', 5)}" if r["cada"] == "semana" else f"cada mes, {'último día hábil' if normal(r['dia']) == 'ultimo habil' else 'día ' + str(r['dia'])}" if r["cada"] == "mes" else f"una vez, el {r['fecha']}"
    sup = [("Saldo inicial", pesos(saldo0)), ("Caja mínima", pesos(minimo)),
           ("Cobros ya vencidos", "no hay" if not vencidos else f"{pesos(vencidos)}, no se cuentan" if ven["criterio"] == "excluir"
            else f"{pesos(vencidos)}, se cuenta {ven.get('porcentaje', 100)}% en la semana {ven['semana']}")]
    sup += [(v.get("concepto", "Ventas nuevas"), ("según la semana" if isinstance(v["por_semana"], list) else pesos(D(v["por_semana"])) + " por semana")
             + (f", se cobran a {v['dias_cobro']} días" if int(v.get("dias_cobro", 0)) else ", al contado")) for v in lista_ventas(cfg)]
    sup += [(f"Atraso habitual de {k}", f"{v} días") for k, v in cfg.get("atraso_por_cliente", {}).items()]
    sup += [(f"Escenario {n}", f"ventas {pct(e.get('ventas', 1))}, clientes a crédito pagan {e.get('atraso_dias', 0)} días más tarde, gastos variables {pct(e.get('gastos', 1))}")
            for n, e in cfg["escenarios"].items()]
    sup += [(r["concepto"], f"{r['tipo']} de {pesos(D(r['monto']))}, {cuando(r)}" + (f", desde el {r['desde']}" if r.get("desde") else "") + (", varía con las ventas" if r.get("variable") else "")) for r in rec]
    sup += [(s, "") if isinstance(s, str) else s for s in cfg.get("notas", [])] + [("Aviso", a) for a in avisos]
    L.fila(h, 3, ["Supuesto", "Valor"], "cab")
    for k, (a, b) in enumerate(sup):
        L.fila(h, 4 + k, [a, b])
    L.cierra()
    ruta_json = Path(salida).with_name(Path(salida).stem + "-cifras.json")
    ruta_json.write_text(json.dumps(resumen, ensure_ascii=False, indent=1), encoding="utf-8")
    for a in avisos:
        print("AVISO:", a)
    print(f"Planilla guardada en {salida}; cifras en {ruta_json}")


def L_col(i):
    from xlsxwriter.utility import xl_col_to_name
    return xl_col_to_name(i)


def principal():
    if len(sys.argv) != 4 or sys.argv[1] != "proyectar":
        print(__doc__)
        return 1
    return proyectar(sys.argv[2], sys.argv[3])


if __name__ == "__main__":
    corre(principal)
