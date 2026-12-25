"""Calcula los indicadores de personas por área, sin mostrar a nadie en particular.

  python personas.py calcular config.json salida.xlsx
"""
import calendar
import datetime as dt
import json
import sys
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

from planillas import Libro, Problema, corre, fecha, lee_config, normal, pesos, tabla

CERO = Decimal(0)
VOLUNTARIA, OTRA = "voluntaria", "otra"


def rango(m):
    return dt.date(m[0], m[1], 1), dt.date(m[0], m[1], calendar.monthrange(*m)[1])


def atras(m, n):
    k = m[0] * 12 + m[1] - 1 - n
    return (k // 12, k % 12 + 1)


def habiles(m, feriados):
    a, b = rango(m)
    return sum(1 for i in range((b - a).days + 1) if (a + dt.timedelta(i)).weekday() < 5 and a + dt.timedelta(i) not in feriados)


def activo(p, d):
    """Sigue en la empresa al cierre de ese día. La fecha de salida es el último día trabajado."""
    return p["ingreso"] <= d and (not p["salida"] or p["salida"] > d)


def carga(cfg):
    c = cfg["dotacion"]
    gente, avisos = tabla(c["archivo"], {k: c.get(k) for k in ("id", "area", "ingreso", "salida", "tipo_salida", "motivo")}, c.get("hoja"), fechas=("ingreso", "salida"))
    tipos = {normal(k): v for k, v in cfg.get("tipos_salida", {}).items()}
    vistos = set()
    for p in gente:
        lugar = f"{p['_archivo']}, fila {p['_fila']}"
        if not p["ingreso"] or not p["area"]:
            raise Problema(f"{lugar}: falta el área o la fecha de ingreso")
        if p.get("salida") and p["salida"] < p["ingreso"]:
            raise Problema(f"{lugar}: la salida es anterior al ingreso")
        k = (p["id"], p["ingreso"])
        if k in vistos:
            raise Problema(f"{lugar}: persona repetida con el mismo ingreso; corrige el archivo antes de calcular")
        vistos.add(k)
        if p.get("salida"):
            t = normal(p.get("tipo_salida"))
            if t not in tipos:
                raise Problema(f"{lugar}: no sé si «{p.get('tipo_salida')}» es una salida voluntaria; indícalo en «tipos_salida»")
            if tipos[t] not in (VOLUNTARIA, OTRA):
                raise Problema("«tipos_salida» solo acepta voluntaria u otra")
            p["clase"] = tipos[t]
    return gente, avisos


def carga_mov(cfg, clave, campo, gente, avisos):
    """Suma días de ausencia u horas extra por (área, mes) y guarda el máximo de una sola persona."""
    c = cfg.get(clave)
    if not c:
        return None
    filas, av = tabla(c["archivo"], {k: c.get(k) for k in ("id", "mes", campo)}, c.get("hoja"), numericas=(campo,), fechas=("mes",))
    avisos += av
    por_id = defaultdict(list)
    for p in gente:
        por_id[p["id"]].append(p)
    suma, perdidos, uno = defaultdict(lambda: CERO), 0, defaultdict(lambda: CERO)
    for f in filas:
        a, b = rango((f["mes"].year, f["mes"].month))
        ps = [p for p in por_id.get(f["id"], []) if p["ingreso"] <= b and (not p["salida"] or p["salida"] >= a)]
        if not ps:
            perdidos += 1
            continue
        suma[(ps[-1]["area"], (f["mes"].year, f["mes"].month))] += f[campo] or CERO
        uno[(ps[-1]["area"], (f["mes"].year, f["mes"].month), f["id"])] += f[campo] or CERO
    if perdidos:
        avisos.append(f"{perdidos} registros de {clave.replace('_', ' ')} no calzan con nadie activo ese mes y no se contaron.")
    suma.default_factory = None
    return suma, uno


def agrupa(gente, m, minimo, n_meses):
    """Junta las áreas chicas para que nadie quede identificado, ni siquiera por resta."""
    a, b = rango(m)
    tam = {ar: min(sum(activo(p, rango(atras(m, k))[1]) for p in gente if p["area"] == ar) for k in range(n_meses)) for ar in {p["area"] for p in gente}}
    chicas = sorted((x for x in tam if tam[x] < minimo), key=lambda x: tam[x])
    if chicas:
        resto = sorted((x for x in tam if x not in chicas), key=lambda x: tam[x])
        while resto and (len(chicas) < 2 or sum(tam[x] for x in chicas) < minimo):
            chicas.append(resto.pop(0))
    nombre = "Áreas chicas agrupadas"
    return {x: nombre if x in chicas else x for x in tam}, chicas


def calcula(gente, aus, ext, grupo, m, feriados):
    a, b = rango(m)
    ps = [p for p in gente if grupo is None or p["g"] == grupo]
    ini, fin = sum(activo(p, a - dt.timedelta(1)) for p in ps), sum(activo(p, b) for p in ps)
    ing = sum(a <= p["ingreso"] <= b for p in ps)
    sal = [p for p in ps if p["salida"] and a <= p["salida"] <= b]
    vol = [p for p in sal if p["clase"] == VOLUNTARIA]
    prom = Decimal(ini + fin) / 2
    areas = {p["area"] for p in ps}
    dias = None if aus is None else sum((v for (ar, mm), v in aus.items() if ar in areas and mm == m), CERO)
    horas = None if ext is None else sum((v for (ar, mm), v in ext.items() if ar in areas and mm == m), CERO)
    return {"inicio": ini, "ingresos": ing, "salidas": len(sal), "voluntarias": len(vol), "final": fin, "promedio": prom,
            "nuevas": sum((p["salida"] - p["ingreso"]).days < 365 for p in sal),
            "ausentismo": None if dias is None or not prom else dias / (prom * habiles(m, feriados)),
            "extra": None if horas is None or not prom else horas / prom}


def calcular(ruta, salida):
    cfg = lee_config(ruta)
    f = fecha(cfg["mes"])
    m, n = (f.year, f.month), int(cfg.get("meses_tendencia", 6))
    minimo = int(cfg.get("minimo_personas", 5))
    if minimo < 5:
        raise Problema("«minimo_personas» no puede ser menor que 5: con grupos más chicos se puede identificar a alguien")
    feriados = {fecha(x) for x in cfg.get("feriados", [])}
    gente, avisos = carga(cfg)
    (aus, aus_uno), (ext, ext_uno) = (carga_mov(cfg, k, v, gente, avisos) or (None, None) for k, v in (("ausencias", "dias"), ("horas_extra", "horas")))
    primero = min(p["ingreso"] for p in gente)
    if not any(p["salida"] for p in gente):
        avisos.append("El archivo no trae ninguna salida. Si solo incluye a quienes siguen trabajando, la rotación no se puede calcular.")
    mapa, chicas = agrupa(gente, m, minimo, n)
    for p in gente:
        p["g"] = mapa[p["area"]]
    grupos = sorted({p["g"] for p in gente}, key=lambda g: (g == "Áreas chicas agrupadas", g))
    if chicas:
        solas = [x for x in chicas if any(sum(activo(p, rango(atras(m, k))[1]) for p in gente if p["area"] == x) < minimo for k in range(n))]
        resto = [x for x in chicas if x not in solas]
        avisos.append(f"Agrupé {', '.join(sorted(solas))} por tener menos de {minimo} personas en algún mes" + (f", y sumé {', '.join(sorted(resto))} para que no se deduzca por resta." if resto else "."))
    serie = {g: [calcula(gente, aus, ext, g, atras(m, k), feriados) for k in range(n - 1, -1, -1)] for g in grupos + [None]}
    # si una sola persona concentra las ausencias o las horas de un grupo, el dato habla de ella: no se muestra
    for clave, uno, minim in (("ausentismo", aus_uno, 5), ("extra", ext_uno, 10)):
        for i, k in enumerate(range(n - 1, -1, -1)):
            tapados = []
            for g in grupos:
                v = [x for (ar, mm, _), x in (uno or {}).items() if mapa[ar] == g and mm == atras(m, k)]
                if v and max(v) >= minim and max(v) * 2 > sum(v):
                    tapados.append(g)
            for g in tapados + ([None] if len(tapados) == 1 else []):
                serie[g][i][clave] = None
            if tapados:
                avisos.append(f"No muestro {'el ausentismo' if clave == 'ausentismo' else 'las horas extra'} de {', '.join(tapados)} en {atras(m, k)[1]:02d}-{atras(m, k)[0]}{' ni el total' if len(tapados) == 1 else ''}: más de la mitad corresponde a una sola persona.")
    anual, n_sal = {}, {}
    for g in grupos + [None]:
        doce = [calcula(gente, aus, ext, g, atras(m, k), feriados) for k in range(12)]
        prom = sum(x["promedio"] for x in doce) / 12
        n_sal[g] = sum(x["salidas"] for x in doce)
        anual[g] = Decimal(n_sal[g]) / prom if prom else None
        n_vol = sum(x["voluntarias"] for x in doce)
    # Quién se fue se sabe; si renunció o la despidieron, no. Por eso el tipo de salida nunca va por área ni en números.
    otras = n_sal[None] - n_vol
    if n_sal[None] < 5 or not n_vol or not otras:
        tipo = "No se muestra cuántas salidas fueron voluntarias: son pocas o todas del mismo tipo."
    else:
        tipo = f"{'Más' if n_vol > otras else 'La mitad o menos'} {'de la mitad ' if n_vol > otras else ''}de las salidas de 12 meses en toda la empresa fueron voluntarias."
    completo = rango(atras(m, 11))[0]
    primera = min((p["salida"] for p in gente if p["salida"]), default=None)
    if primera and primera > completo + dt.timedelta(31):
        avisos.append(f"La primera salida del archivo es de {primera:%m-%Y} y la rotación se mide desde {completo:%m-%Y}. Confirma que no falten salidas anteriores.")
    if any(p["salida"] and p["salida"] > rango(m)[1] for p in gente):
        avisos.append("SOLO PARA RECURSOS HUMANOS: el archivo trae salidas con fecha posterior al mes. No se usaron. No las menciones en el informe ni en el chat.")
    if "feriados" not in cfg:
        avisos.append("No se indicaron feriados. El ausentismo cuenta todos los días de lunes a viernes de cada mes mostrado.")
    for nombre, datos in (("ausencias", aus), ("horas extra", ext)):
        vacios = [atras(m, k) for k in range(n - 1, -1, -1) if datos is not None and not any(mm == atras(m, k) for _, mm in datos)]
        if vacios:
            raise Problema(f"no hay ningún registro de {nombre} en {', '.join(f'{x[1]:02d}-{x[0]}' for x in vacios)}; baja «meses_tendencia» o completa el archivo, porque saldría como cero")
    vac = defaultdict(list)
    if cfg.get("vacantes"):
        c = cfg["vacantes"]
        vs, av = tabla(c["archivo"], {k: c.get(k) for k in ("area", "abierta", "cerrada")}, c.get("hoja"), fechas=("abierta", "cerrada"))
        avisos += av
        b = rango(m)[1]
        for v in vs:
            if v["area"] not in mapa:
                raise Problema(f"la vacante de la fila {v['_fila']} es de «{v['area']}», que no está en la dotación")
            if v["abierta"] <= b and (not v.get("cerrada") or v["cerrada"] > b):
                vac[mapa[v["area"]]].append((b - v["abierta"]).days)
    u = {"rotacion_anual_pct": 20, "ausentismo_pct": 5, "horas_extra": 12, "vacante_dias": 60, **cfg.get("alertas", {})}
    pc = lambda x: "—" if x is None else f"{float(x) * 100:.1f}%".replace(".", ",")
    senales = {}
    for g in grupos:
        s, xs = [], serie[g]
        x = xs[-1]
        if anual[g] is not None and anual[g] * 100 >= u["rotacion_anual_pct"]:
            s.append(f"rotación de 12 meses en {pc(anual[g])} (alerta desde {u['rotacion_anual_pct']}%)")
        if x["ausentismo"] is not None and x["ausentismo"] * 100 >= u["ausentismo_pct"]:
            s.append(f"ausentismo de {pc(x['ausentismo'])} (alerta desde {u['ausentismo_pct']}%)")
        for k, nom in (("ausentismo", "ausentismo"), ("extra", "horas extra por persona")):
            t = [y[k] for y in xs[-3:]]
            todo = [y[k] for y in xs if y[k] is not None]
            antes = sum(todo[:-1]) / len(todo[:-1]) if len(todo) > 3 else None
            if None not in t and antes and t[-1] >= antes * Decimal("1.5"):
                s.append(f"{nom} {pesos((t[-1] / antes - 1) * 100)}% sobre el promedio de los meses anteriores")
            elif len(t) == 3 and None not in t and t[0] < t[1] < t[2] == max(todo) and t[2] >= t[0] * Decimal("1.2"):
                s.append(f"{nom}: subió dos meses seguidos y es el más alto del período")
        if x["extra"] is not None and x["extra"] >= u["horas_extra"]:
            s.append(f"{pesos(x['extra'], 1)} horas extra por persona (alerta desde {u['horas_extra']})")
        if vac[g] and max(vac[g]) >= u["vacante_dias"]:
            s.append(f"una vacante lleva {max(vac[g])} días abierta (alerta desde {u['vacante_dias']})")
        nuevas, vols = sum(y["nuevas"] for y in xs), sum(y["salidas"] for y in xs)
        if vols >= 3 and nuevas * 2 >= vols:
            s.append(f"al menos la mitad de las salidas de {n} meses fueron de personas con menos de un año")
        senales[g] = s
    motivos = defaultdict(Counter)
    a0, b0 = rango(atras(m, 11))[0], rango(m)[1]
    for p in gente:
        if p["salida"] and a0 <= p["salida"] <= b0 and p["clase"] == VOLUNTARIA:
            motivos[p["g"]][p.get("motivo") or "sin dato"] += 1

    L = Libro(salida)
    tm = f"{m[1]:02d}-{m[0]}"
    h = L.hoja("Resumen", f"Informe de personas, {tm}", f"{cfg['empresa'] + ' · ' if cfg.get('empresa') else ''}Solo por área. Lo que podría señalar a una persona no se muestra: mira la última hoja.", (28, 12, 18, 18, 14, 14, 12, 12))
    L.fila(h, 3, ["Área", "Personas al cierre", "Salidas, 12 meses", "Rotación, 12 meses", "Ausentismo", "Horas extra por persona", "Vacantes", "Señales"], "cab")
    for i, g in enumerate(grupos + [None]):
        x, t = serie[g][-1], g is None
        n_abiertas = sum(len(v) for v in vac.values()) if t else len(vac[g])
        suma = f"=SUM(B5:B{4 + i})", f"=SUM(G5:G{4 + i})"
        L.fila(h, 4 + i, [g or "Total empresa", (suma[0], x["final"]) if t else x["final"], n_sal[g], anual[g],
                          "no se muestra" if x["ausentismo"] is None and aus is not None else x["ausentismo"], "no se muestra" if x["extra"] is None and ext is not None else x["extra"], (suma[1], n_abiertas) if t else n_abiertas, "" if t else len(senales[g])],
               ["totalt", "total", "total", "totalp", "totalp", "totald", "total", "total"] if t else ["texto", "num", "num", "pct", "pct", "dec", "num", "ojo" if len(senales[g]) >= 2 else "num"])
        if x["inicio"] + x["ingresos"] - x["salidas"] != x["final"]:
            raise Problema(f"la dotación de {g or 'la empresa'} no cuadra: revisa fechas de ingreso y salida")
    x = serie[None][-1]
    r = 6 + len(grupos)
    h.write(r, 0, f"En el mes, toda la empresa: {x['inicio']} personas al inicio, {x['ingresos']} ingresos, {x['salidas']} salidas, {x['final']} al cierre.")
    h.write(r + 1, 0, tipo)
    r += 3
    for a in avisos:
        if a.startswith(("Agrupé", "No muestro")):
            h.write(r, 0, a)
            r += 1
    h = L.hoja("Señales", "Áreas que conviene mirar", "Una señal invita a conversar, no prueba que alguien se vaya a ir. Las reglas y sus límites están en la última hoja.", (28, 90))
    L.fila(h, 3, ["Área", "Señales"], "cab")
    for i, g in enumerate(sorted(grupos, key=lambda g: -len(senales[g]))):
        L.fila(h, 4 + i, [g, "\n".join("• " + s for s in senales[g]) or "Ninguna este mes"], ["texto", "ojo" if senales[g] else "texto"])
    h = L.hoja("Tendencia", f"Últimos {n} meses", "", (28, 26) + (11,) * n)
    L.fila(h, 3, ["Área", "Indicador"] + [f"{atras(m, k)[1]:02d}-{atras(m, k)[0]}" for k in range(n - 1, -1, -1)], "cab")
    r = 4
    for g in grupos + [None]:
        for k, nom, e in (("final", "Personas al cierre", "num"), ("ausentismo", "Ausentismo", "pct"), ("extra", "Horas extra por persona", "dec")):
            if any(x[k] is not None for x in serie[g]):
                L.fila(h, r, [g or "Total empresa", nom] + ["reservado" if x[k] is None else x[k] for x in serie[g]], ["texto", "texto"] + [e] * n)
                r += 1
    h = L.hoja("Motivos de salida", "Salidas voluntarias de los últimos 12 meses, toda la empresa", "Porcentajes aproximados. No se separa por área: con pocos casos se sabría el motivo de cada persona.", (60, 14))
    todos = sum(motivos.values(), Counter())
    filas_m = junta(todos)
    L.fila(h, 3, ["Motivo", "Parte del total"], "cab")
    # un motivo casi unánime revela el de cada persona que salió
    if sum(todos.values()) < 5 or not filas_m or filas_m[0][1] * 5 > sum(todos.values()) * 4:
        filas_m = [("No se muestra: son muy pocos casos o casi todos tienen el mismo motivo", None)]
    for i, (mo, k) in enumerate(filas_m):
        L.fila(h, 4 + i, [mo, k and f"cerca de {round(k * 10 / sum(todos.values())) * 10}%"])
    h = L.hoja("Cómo se calculó", "Definiciones", "", (34, 90))
    L.fila(h, 3, ["Indicador", "Cómo se calcula"], "cab")
    for i, x in enumerate([("Dotación promedio", "Promedio entre el inicio y el cierre del mes. La fecha de salida es el último día trabajado."),
                           ("Rotación, 12 meses", "Todas las salidas de 12 meses, por cualquier causa, divididas por la dotación promedio de esos meses."),
                           ("Ausentismo", "Días de ausencia divididos por dotación promedio × días hábiles (lunes a viernes, sin los feriados indicados). No se distingue la causa."),
                           ("Horas extra por persona", "Horas extra del mes divididas por la dotación promedio."),
                           ("Alertas", f"Rotación {u['rotacion_anual_pct']}%, ausentismo {u['ausentismo_pct']}%, horas extra {u['horas_extra']}, vacante {u['vacante_dias']} días. Son valores de referencia, no una norma: se cambian en «alertas»."),
                           ("Qué se oculta", f"Los grupos con menos de {minimo} personas van juntos. No se dice cuántas salidas de un área fueron renuncias o despidos, ni se muestra un indicador si más de la mitad viene de una sola persona. Quien dirige un área agrupada podría restar sus propios datos: tenlo presente al repartir el informe."),
                           ("Registros ausentes", "Una persona sin registro de ausencias u horas extra en el mes cuenta como cero."),
                           ("Qué no se usa", "Nombres, sueldos, licencias médicas, embarazo, edad, sexo, sindicato ni predicciones sobre una persona.")]):
        L.fila(h, 4 + i, x)
    L.cierra()
    cif = {"mes": tm, "areas": {g or "Total empresa": {"salidas_12m": n_sal[g], "rotacion_12m": None if anual[g] is None else str(anual[g]), "vacantes_dias": vac[g] if g else None, "senales": senales.get(g, []),
           "serie": [{k: None if x[k] is None else str(x[k]) for k in ("final", "ausentismo", "extra")} for x in serie[g]]} for g in grupos + [None]}, "tipo_de_salida": tipo, "avisos": avisos}
    Path(salida).with_name(Path(salida).stem + "-cifras.json").write_text(json.dumps(cif, ensure_ascii=False, indent=1), encoding="utf-8")
    for g in grupos + [None]:
        x = serie[g][-1]
        if g is None:
            print(f"En el mes, toda la empresa: {x['inicio']} + {x['ingresos']} ingresos - {x['salidas']} salidas = {x['final']} personas")
        print(f"{g or 'TOTAL'}: {x['final']} personas; salidas en 12 meses: {n_sal[g]}; rotación {pc(anual[g])}; "
              f"ausentismo {pc(x['ausentismo'])}; horas extra por persona {'—' if x['extra'] is None else pesos(x['extra'], 1)}")
        for s in senales.get(g, []):
            print("   señal:", s)
    print(tipo)
    for a in avisos:
        print("AVISO:", a)
    print(f"Planilla guardada en {salida}")


def junta(c):
    grandes = [(k, v) for k, v in c.most_common() if v >= 3]
    resto = sum(v for v in c.values() if v < 3)
    return grandes + ([("otros o menos de 3", resto)] if resto else [])


def principal():
    if len(sys.argv) != 4 or sys.argv[1] != "calcular":
        print(__doc__)
        return 1
    return calcular(sys.argv[2], sys.argv[3])


if __name__ == "__main__":
    corre(principal)
