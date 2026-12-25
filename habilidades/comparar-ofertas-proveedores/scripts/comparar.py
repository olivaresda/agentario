"""Compara ofertas de proveedores en una base común: misma moneda, sin IVA, mismo alcance y mismo plazo de pago.

  python comparar.py config.json salida.xlsx
"""
import sys
from decimal import Decimal

from planillas import Libro, Problema, corre, fecha, lee_config, normal, pesos, redondea

D = lambda x: Decimal(str(x))
CERO = Decimal(0)
ESTADOS = {"cumple": "bien", "parcial": "ojo", "no responde": "ojo", "no cumple": "mal"}
CRITERIOS = ("precio", "plazo", "garantia", "tecnico")


def costos(cfg):
    iva = D(cfg.get("iva_pct", 0)) / 100
    tasa = D(cfg.get("tasa_anual_pct", 0)) / 100
    items, ofertas = cfg["items"], cfg["ofertas"]
    salida, avisos = [], []
    unit = {}
    for o in ofertas:
        m = o.get("moneda", cfg["moneda"])
        if m == cfg["moneda"]:
            cambio = Decimal(1)
        elif m in cfg.get("tipo_cambio", {}):
            tc = cfg["tipo_cambio"][m]
            if not tc.get("fuente"):
                raise Problema(f"el tipo de cambio {m} no cita fuente y fecha")
            cambio = D(tc["valor"])
        else:
            raise Problema(f"{o['proveedor']} cotiza en {m} y falta el tipo de cambio")
        if "precios_incluyen_iva" not in o:
            raise Problema(f"{o['proveedor']}: indica si sus precios incluyen IVA; si la oferta no lo dice, es una pregunta de aclaración")
        factor = cambio / (1 + iva if o["precios_incluyen_iva"] else 1)
        o["_factor"] = factor
        sobra = [k for k in o["precios"] if k not in {i["id"] for i in items}]
        if sobra:
            raise Problema(f"{o['proveedor']} tiene precios de ítems que no existen: {', '.join(sobra)}")
        unit[o["proveedor"]] = {i["id"]: None if o["precios"].get(i["id"]) is None else D(o["precios"][i["id"]]) * factor for i in items}
    for o in ofertas:
        p, faltan, total = o["proveedor"], [], CERO
        filas = []
        for i in items:
            u, estimado = unit[p][i["id"]], False
            if u is None:
                otros = [unit[q][i["id"]] for q in unit if unit[q][i["id"]] is not None]
                if not otros:
                    raise Problema(f"nadie cotizó el ítem {i['id']}; sácalo de la comparación o pídelo")
                u, estimado = max(otros), True  # se supone el precio más caro visto, para no premiar la omisión
                faltan.append(i["id"])
            filas.append((i, u, estimado))
            total += u * D(i["cantidad"])
        extra = sum((D(x["monto"]) * o["_factor"] for x in o.get("otros_costos", [])), CERO)
        neto = total + extra
        pago = o.get("pago") or [{"pct": 100, "dias": 0}]
        if sum(D(x["pct"]) for x in pago) != 100:
            raise Problema(f"{p}: los porcentajes de pago deben sumar 100")
        vp = sum((neto * D(x["pct"]) / 100 / (1 + tasa * D(x["dias"]) / 365) for x in pago), CERO)
        if faltan:
            nom = {i["id"]: i["descripcion"] for i in items}
            avisos.append(f"{p} no cotizó «{'», «'.join(nom[x] for x in faltan)}»: usé el precio más alto de los demás. Pídeselo antes de decidir.")
        if "flete_incluido" not in o:
            avisos.append(f"{p}: la oferta no aclara si el flete está incluido. Conviene preguntarlo.")
        salida.append({"o": o, "filas": filas, "items": total, "extra": extra, "neto": neto, "vp": vp, "faltan": faltan})
    return salida, avisos


def situacion(cfg, p):
    """Estado frente a los requisitos obligatorios. Un vacío se aclara; solo un «no cumple» explícito descarta."""
    malos, dudas = [], []
    for r in cfg.get("requisitos", []):
        c = r["cumplimiento"].get(p, {"estado": "no responde"})
        if c["estado"] not in ESTADOS:
            raise Problema(f"{r['id']}, {p}: estado «{c['estado']}»; usa {', '.join(ESTADOS)}")
        if c["estado"] in ("cumple", "parcial", "no cumple") and not c.get("cita"):
            raise Problema(f"{r['id']}, {p}: falta citar la página o frase de la oferta")
        if r.get("obligatorio"):
            if c["estado"] == "no cumple":
                malos.append(r["id"])
            elif c["estado"] != "cumple":
                dudas.append(r["id"])
    return malos, dudas


def puntajes(cfg, cs, pesos_):
    reqs = cfg.get("requisitos", [])
    valor = {"cumple": Decimal(1), "parcial": Decimal("0.5"), "no responde": CERO, "no cumple": CERO}
    menor = lambda xs: min(x for x in xs if x is not None) if any(x is not None for x in xs) else None
    vp = min(c["vp"] for c in cs)
    pl = menor([c["o"].get("plazo_entrega_dias") for c in cs])
    ga = max((c["o"].get("garantia_meses") or 0 for c in cs), default=0)
    out = {}
    for c in cs:
        o = c["o"]
        n = {"precio": vp / c["vp"],
             "plazo": CERO if o.get("plazo_entrega_dias") is None or pl is None else Decimal(1) if o["plazo_entrega_dias"] == 0 else D(pl) / D(o["plazo_entrega_dias"]),
             "garantia": D(o.get("garantia_meses") or 0) / ga if ga else CERO,
             "tecnico": sum((valor[r["cumplimiento"].get(o["proveedor"], {"estado": "no responde"})["estado"]] for r in reqs), CERO) / len(reqs) if reqs else CERO}
        out[o["proveedor"]] = (n, sum((n[k] * D(pesos_.get(k, 0)) for k in CRITERIOS), CERO))
    return out


def que_cambiaria(cfg, cs, sit, rank, pe):
    """Prueba lo que de verdad puede mover el primer lugar: respuestas pendientes, precios estimados, mejoras y pesos."""
    por = {c["o"]["proveedor"]: c for c in cs}
    lider = lambda nombres, pesos_=pe, base=None: max(nombres, key=lambda n: puntajes(cfg, base or [por[x] for x in nombres], pesos_)[n][1])
    primero, out = rank[0], []
    if sit[primero][1]:
        otros = rank[1:]
        out.append(f"{primero} aún no aclara {', '.join(sit[primero][1])}, que es obligatorio. Si no lo cumple, queda fuera"
                   + (f" y pasa a primer lugar {lider(otros)}." if otros else " y no queda ninguna oferta."))
    if por[primero]["faltan"] and len(rank) > 1:
        # ¿cuánto podría costar lo que no cotizó antes de perder el primer lugar?
        c, lo, hi = por[primero], CERO, por[primero]["neto"] * 3
        f_vp = c["vp"] / c["neto"]
        def gana(extra):
            base = [dict(x, vp=(x["neto"] + extra) * f_vp) if x is c else x for x in (por[n] for n in rank)]
            return lider(rank, base=base) == primero
        if gana(hi):
            out.append(f"{primero} no cotizó todo, pero seguiría primero aunque eso costara mucho más que lo estimado.")
        else:
            for _ in range(60):
                m = (lo + hi) / 2
                lo, hi = (m, hi) if gana(m) else (lo, m)
            est = sum((u * D(i["cantidad"]) for i, u, e in c["filas"] if e), CERO)
            out.append(f"{primero} seguiría primero mientras lo que no cotizó cueste menos de {pesos(est + lo)} netos (estimé {pesos(est)}).")
    for n in (x for x in por if sit[x][0]):
        # el que hoy no cumple, si corrigiera todos los obligatorios sin cambiar el precio
        cfg2 = dict(cfg, requisitos=[dict(r, cumplimiento={**r["cumplimiento"], n: {"estado": "cumple"}}) if r.get("obligatorio") else r for r in cfg["requisitos"]])
        todos = rank + [n]
        gana2 = max(todos, key=lambda x: puntajes(cfg2, [por[y] for y in todos], pe)[x][1]) == n
        out.append(f"{n} está fuera por {', '.join(sit[n][0])}. Si cumpliera lo obligatorio sin subir el precio, " + ("pasaría a primer lugar: vale la pena preguntarle." if gana2 else "tampoco ganaría."))
    pp = D(pe.get("precio", 0))
    movio = False
    if pp < 100 and len(rank) > 1:
        for delta in (-15, 15):
            np = min(max(pp + delta, CERO), Decimal(100))
            otros = {k: D(v) * (100 - np) / (100 - pp) for k, v in pe.items() if k != "precio"}
            q = lider(rank, {**otros, "precio": np})
            if q != primero:
                movio = True
                out.append(f"Si el precio pesara {np:.0f}% en vez de {pp:.0f}%, ganaría {q}.")
        if not movio:
            out.append("Cambiar el peso del precio en 15 puntos no altera el primer lugar.")
    if cfg.get("tipo_cambio") and len(rank) > 1:
        base = [dict(x, vp=x["vp"] * Decimal("1.1")) if x["o"].get("moneda", cfg["moneda"]) != cfg["moneda"] else x for x in (por[n] for n in rank)]
        q = lider(rank, base=base)
        out.append(f"Si la moneda extranjera subiera 10%, " + (f"ganaría {q}." if q != primero else "el primer lugar no cambia."))
    return out


def comparar(ruta, salida):
    cfg = lee_config(ruta)
    if len(cfg["ofertas"]) < 2:
        raise Problema("se necesitan al menos dos ofertas")
    nombres = [o["proveedor"] for o in cfg["ofertas"]]
    if len({normal(n) for n in nombres}) < len(nombres):
        raise Problema("hay proveedores repetidos")
    pe = cfg["pesos"]
    if set(pe) - set(CRITERIOS) or sum(D(v) for v in pe.values()) != 100:
        raise Problema(f"los pesos deben ser de {', '.join(CRITERIOS)} y sumar 100")
    if D(pe.get("tecnico", 0)) and not cfg.get("requisitos"):
        raise Problema("diste peso técnico, pero no hay requisitos que evaluar")
    cs, avisos = costos(cfg)
    sit = {n: situacion(cfg, n) for n in nombres}
    # un «no cumple» obligatorio saca del ranking y del puntaje; los vacíos por aclarar no
    en_carrera = [c for c in cs if not sit[c["o"]["proveedor"]][0]]
    pt = puntajes(cfg, en_carrera, pe) if en_carrera else {}
    rank = sorted(pt, key=lambda n: -pt[n][1])
    cambios = que_cambiaria(cfg, cs, sit, rank, pe) if rank else []
    maximo = cfg.get("entrega_maxima_dias")
    for o in cfg["ofertas"]:
        if maximo and o.get("plazo_entrega_dias") and o["plazo_entrega_dias"] > maximo:
            avisos.append(f"{o['proveedor']} entrega en {o['plazo_entrega_dias']} días y el máximo pedido es {maximo}.")
    con_validez = sorted((fecha(o["validez"]), o["proveedor"]) for o in cfg["ofertas"] if o.get("validez"))

    L = Libro(salida)
    N = len(cs)
    ancho = (34,) + (20,) * N
    h = L.hoja("Resumen", cfg.get("titulo", "Comparación de ofertas"), f"Cifras netas de IVA en {cfg['moneda']}. Ranking preliminar: la decisión es tuya.", ancho)
    L.fila(h, 3, [""] + nombres, "cab")
    texto = lambda n: ". ".join(t + ", ".join(x) for t, x in (("No cumple: ", sit[n][0]), ("Por aclarar: ", sit[n][1])) if x) or "Cumple lo obligatorio"
    nom_item = {i["id"]: i["descripcion"] for i in cfg["items"]}
    filas = [
        ("Requisitos obligatorios", [texto(n) for n in nombres], ["mal" if sit[n][0] else "ojo" if sit[n][1] else "bien" for n in nombres]),
        ("Costo neto comparable", [c["neto"] for c in cs], "num"),
        ("Costo según forma de pago", [redondea(c["vp"]) for c in cs], "num"),
        ("Plazo de entrega (días)", [c["o"].get("plazo_entrega_dias", "no indica") for c in cs], "num"),
        ("Garantía (meses)", [c["o"].get("garantia_meses", "no indica") for c in cs], "num"),
        ("Validez de la oferta", [c["o"].get("validez", "no indica") for c in cs], "texto"),
        ("Lo que no cotizó", [", ".join(nom_item[x] for x in c["faltan"]) or "nada" for c in cs], ["ojo" if c["faltan"] else "texto" for c in cs]),
        ("Puntaje (de 100)", [round(float(pt[n][1]), 1) if n in pt else "fuera" for n in nombres], "dec"),
        ("Lugar", [str(rank.index(n) + 1) + ("" if not (sit[n][1] or c["faltan"]) else ", por confirmar") if n in rank else "fuera" for n, c in zip(nombres, cs)], "totalt"),
    ]
    for k, (t, v, e) in enumerate(filas):
        L.fila(h, 4 + k, [t] + v, ["texto"] + (e if isinstance(e, list) else [e] * N))
    r = 5 + len(filas)
    for t, xs in (("Qué podría cambiar el primer lugar", cambios), ("Avisos", avisos)):
        if xs:
            L.pon(h, r, 0, t, "totalt")
            for x in xs:
                r += 1
                h.write(r, 0, x)
            r += 2

    h = L.hoja("Precios", "Precio unitario y total por ítem", "En amarillo, ítems que el proveedor no cotizó y se estimaron con el precio más alto.", (30, 11) + (14,) * (2 * N))
    L.fila(h, 3, ["Ítem", "Cantidad"] + [x for n in nombres for x in (f"{n} unitario", f"{n} total")], "cab")
    from xlsxwriter.utility import xl_col_to_name as col
    for k, i in enumerate(cfg["items"]):
        r = 4 + k
        L.pon(h, r, 0, f"{i['id']} {i['descripcion']}")
        L.pon(h, r, 1, D(i["cantidad"]), "num")
        for j, c in enumerate(cs):
            _, u, est = c["filas"][k]
            L.pon(h, r, 2 + 2 * j, u, "ojon" if est else "dec")
            L.pon(h, r, 3 + 2 * j, (f"=$B{r+1}*{col(2+2*j)}{r+1}", u * D(i["cantidad"])), "num")
    r = 4 + len(cfg["items"])
    conceptos = "; ".join(f"{c['o']['proveedor']}: " + ", ".join(x["concepto"] for x in c["o"]["otros_costos"]) for c in cs if c["o"].get("otros_costos"))
    L.fila(h, r, ["Otros costos" + (f" ({conceptos})" if conceptos else ""), None], "texto")
    L.fila(h, r + 1, ["Total neto comparable", None], "totalt")
    for j, c in enumerate(cs):
        t = col(3 + 2 * j)
        L.pon(h, r, 2 + 2 * j, None)
        L.pon(h, r, 3 + 2 * j, c["extra"], "num")
        L.pon(h, r + 1, 2 + 2 * j, None, "total")
        L.pon(h, r + 1, 3 + 2 * j, (f"=SUM({t}5:{t}{r+1})", c["neto"]), "total")
    h.freeze_panes(4, 2)

    if cfg.get("requisitos"):
        h = L.hoja("Requisitos", "Cumplimiento por requisito, con cita de cada oferta", "", (8, 44, 13) + (32,) * N)
        L.fila(h, 3, ["N.º", "Requisito", "Obligatorio"] + nombres, "cab")
        for k, q in enumerate(cfg["requisitos"]):
            cel = [q["cumplimiento"].get(n, {"estado": "no responde"}) for n in nombres]
            L.fila(h, 4 + k, [q["id"], q["texto"], "Sí" if q.get("obligatorio") else "No"] + [x["estado"] + (f" ({x['cita']})" if x.get("cita") else "") for x in cel],
                   ["texto"] * 3 + [ESTADOS[x["estado"]] for x in cel])
    h = L.hoja("Aclaraciones", "Preguntas antes de descartar a nadie", "Borradores: no se ha enviado nada.", (24, 12, 80))
    L.fila(h, 3, ["Proveedor", "Requisito", "Pregunta"], "cab")
    for k, x in enumerate(cfg.get("aclaraciones", [])):
        L.fila(h, 4 + k, [x["proveedor"], x.get("requisito", ""), x["pregunta"]])
    pend = {(n, q["id"]) for n in nombres for q in cfg.get("requisitos", [])
            if q["cumplimiento"].get(n, {"estado": "no responde"})["estado"] in ("no responde", "parcial")}
    pend |= {(c["o"]["proveedor"], i) for c in cs for i in c["faltan"]}
    sin = sorted(pend - {(x["proveedor"], x.get("requisito")) for x in cfg.get("aclaraciones", [])})
    if sin:
        avisos.append("faltan preguntas de aclaración para: " + "; ".join(f"{a} ({b})" for a, b in sin))

    h = L.hoja("Cómo se calculó", "Supuestos y puntaje", "", (30,) + (20,) * N)
    L.fila(h, 3, ["Criterio (peso)"] + nombres, "cab")
    for k, c in enumerate(CRITERIOS):
        L.fila(h, 4 + k, [f"{c.replace('garantia', 'garantía').replace('tecnico', 'técnico').capitalize()} ({pe.get(c, 0)}%)"] + [round(float(pt[n][0][c]), 4) if n in pt else "fuera" for n in nombres], ["texto"] + ["pct"] * N)
    notas = [f"IVA descontado: {cfg.get('iva_pct', 0)}% a quienes cotizaron con IVA incluido.",
             f"Tasa anual para valorar los plazos de pago: {cfg.get('tasa_anual_pct', 0)}%.",
             "Precio y plazo: el mejor obtiene 100% y los demás en proporción. Garantía: la más larga obtiene 100%.",
             "Quien no cumple un requisito obligatorio no recibe puntaje ni sirve de referencia para los demás.",
             "Técnico: cumple vale 1, parcial 0,5; no responde y no cumple valen 0."]
    notas += [f"{m}: {t['valor']} ({t['fuente']})" for m, t in cfg.get("tipo_cambio", {}).items()] + cfg.get("notas", [])
    for k, n in enumerate(notas):
        h.write(9 + k, 0, n)
    L.cierra()

    for c in sorted(cs, key=lambda c: c["vp"]):
        n = c["o"]["proveedor"]
        p = f"puntaje {float(pt[n][1]):.1f}".replace(".", ",") if n in pt else "sin puntaje"
        print(f"{n}: neto {pesos(c['neto'])}, según forma de pago {pesos(c['vp'])}, {p}. {texto(n)}")
    print("Ranking preliminar: " + " > ".join(rank) if rank else "Ninguna oferta cumple los requisitos obligatorios.")
    if cambios:
        print("Qué podría cambiar el primer lugar:")
        for x in cambios:
            print("  -", x)
    if con_validez:
        print(f"Vence primero la oferta de {con_validez[0][1]}, el {con_validez[0][0]:%d-%m-%Y}.")
    for a in avisos:
        print("AVISO:", a)
    print(f"Planilla guardada en {salida}")


def principal():
    if len(sys.argv) != 3:
        print(__doc__)
        return 1
    return comparar(sys.argv[1], sys.argv[2])


if __name__ == "__main__":
    corre(principal)
