"""Calcula qué parte de un alza de precios está justificada por los índices y el contrato.

  python alza.py calcular config.json salida.xlsx
"""
import sys
from decimal import Decimal

from planillas import Libro, Problema, corre, fecha, lee_config, pesos, tabla

D = lambda x: Decimal(str(x))
CERO = Decimal(0)
por100 = lambda x: f"{float(x) * 100:+.2f}%".replace(".", ",")


def calcular(ruta, salida):
    cfg = lee_config(ruta)
    avisos = []
    if isinstance(cfg["productos"], list):
        prods = [{"producto": p["producto"], **{k: D(p[k]) if p.get(k) else None for k in ("precio_actual", "precio_pedido", "volumen_anual")},
                  "precio_venta": D(p["precio_venta"]) if p.get("precio_venta") else None} for p in cfg["productos"]]
    else:
        c = cfg["productos"]
        nums = ("precio_actual", "precio_pedido", "volumen_anual", "precio_venta")
        prods, avisos = tabla(c["archivo"], {k: c.get(k) for k in ("producto",) + nums}, c.get("hoja"), numericas=nums)
        prods = [p for p in prods if p["producto"]]
    alza_general = cfg.get("alza_pedida_pct")
    for p in prods:
        if p.get("precio_pedido") is None and alza_general is not None:
            p["precio_pedido"] = p["precio_actual"] * (1 + D(alza_general) / 100)
        for k in ("precio_actual", "precio_pedido", "volumen_anual"):
            if not p.get(k):
                raise Problema(f"{p['producto']}: falta «{k}»")
    f = cfg["formula"]
    comps, fijo = f["componentes"], D(f.get("peso_fijo", 0))
    if abs(sum((D(c["peso"]) for c in comps), fijo) - 1) > D("0.0001"):
        raise Problema("los pesos de la fórmula, con la parte fija, deben sumar 1")
    justificada = CERO
    for c in comps:
        if not c.get("fuente"):
            raise Problema(f"el índice «{c['nombre']}» no cita su fuente (sitio y fecha, o documento)")
        if D(c["base"]) <= 0:
            raise Problema(f"el índice «{c['nombre']}» tiene un valor base inválido")
        c["var"] = D(c["actual"]) / D(c["base"]) - 1
        justificada += D(c["peso"]) * c["var"]
    sin_tope = justificada
    if f.get("umbral_pct") is not None and abs(justificada) < D(f["umbral_pct"]) / 100:
        justificada = CERO
        avisos.append(f"La fórmula da {por100(sin_tope)}, menos que el umbral de {f['umbral_pct']}% del contrato: no corresponde reajuste.")
    if f.get("tope_pct") is not None and justificada > D(f["tope_pct"]) / 100:
        justificada = D(f["tope_pct"]) / 100
        avisos.append(f"El contrato limita el alza a {f['tope_pct']}%; la fórmula daba {por100(sin_tope)}.")
    if cfg.get("provisional"):
        avisos.append(f"El cálculo es provisional: {cfg['provisional']}")
    av = cfg.get("aviso")
    if av:
        dias = (fecha(av["rige"]) - fecha(av["recibido"])).days
        avisos.append(f"El aviso llegó {dias} días antes de regir; el contrato pide {av['dias_exigidos']}: " + ("cumple." if dias >= int(av["dias_exigidos"]) else "no cumple el plazo."))
    contra = D(cfg["contraoferta_pct"]) / 100 if cfg.get("contraoferta_pct") is not None else None

    L = Libro(salida)
    h = L.hoja("Índices", f"¿Cuánto justifica la fórmula? {cfg.get('proveedor', '')}",
               f"Compara {cfg['fecha_base']} con {cfg['fecha_actual']}. {f.get('origen', '')}", (34, 11, 14, 14, 13, 15, 50))
    L.fila(h, 3, ["Componente", "Peso", "Valor base", "Valor actual", "Variación", "Aporte al alza", "Fuente"], "cab")
    r = 3
    for c in comps:
        r += 1
        n = r + 1
        L.fila(h, r, [c["nombre"], D(c["peso"]), D(c["base"]), D(c["actual"]), (f"=D{n}/C{n}-1", c["var"]), (f"=B{n}*E{n}", D(c["peso"]) * c["var"]), c["fuente"]],
               ["texto", "pct", "dec", "dec", "pct", "pct", "texto"])
    if fijo:
        r += 1
        L.fila(h, r, ["Parte fija (no se reajusta)", fijo, None, None, None, CERO, f.get("origen", "")], ["texto", "pct", "dec", "dec", "pct", "pct", "texto"])
    r += 1
    L.fila(h, r, ["Alza según fórmula", (f"=SUM(B5:B{r})", Decimal(1)), None, None, None, (f"=SUM(F5:F{r})", sin_tope), ""],
           ["totalt", "totalp", "total", "total", "total", "totalp", "totalt"])
    r += 1
    L.fila(h, r, ["Alza justificada (con umbral y tope del contrato)", None, None, None, None, justificada, "Este valor alimenta la hoja Productos"],
           ["totalt", "total", "total", "total", "total", "totalp", "totalt"])
    celda = f"'Índices'!$F${r+1}"

    cab = ["Producto", "Precio actual", "Precio pedido", "Alza pedida", "Precio justificado", "Volumen anual", "Costo anual hoy",
           "Costo extra pedido", "Costo extra justificado", "Diferencia a negociar"]
    margen = any(p.get("precio_venta") for p in prods)
    if margen:
        cab += ["Precio de venta", "Margen hoy", "Margen si acepto", "Margen justificado"]
    h = L.hoja("Productos", "Efecto por producto y al año", f"Cifras en {cfg.get('moneda', '$')}.", (30,) + (14,) * (len(cab) - 1))
    L.fila(h, 3, cab, "cab")
    tot = [CERO] * 4
    for k, p in enumerate(prods):
        r = 4 + k
        n = r + 1
        a, b, v = p["precio_actual"], p["precio_pedido"], p["volumen_anual"]
        j = a * (1 + justificada)
        vals = [a * v, (b - a) * v, (j - a) * v, (b - j) * v]
        tot = [x + y for x, y in zip(tot, vals)]
        fila = [p["producto"], a, b, (f"=C{n}/B{n}-1", b / a - 1), (f"=B{n}*(1+{celda})", j), v, (f"=B{n}*F{n}", vals[0]),
                (f"=(C{n}-B{n})*F{n}", vals[1]), (f"=(E{n}-B{n})*F{n}", vals[2]), (f"=H{n}-I{n}", vals[3])]
        est = ["texto", "dec", "dec", "pct", "dec", "num", "num", "num", "num", "num"]
        if margen:
            pv = p.get("precio_venta")
            m = lambda c, x: (f"=1-{c}{n}/K{n}", 1 - x / pv) if pv else ""
            fila += [pv, m("B", a), m("C", b), m("E", j)]
            est += ["dec", "pct", "pct", "pct"]
        L.fila(h, r, fila, est)
    n = 4 + len(prods)
    L.fila(h, n, ["Total", None, None, (f"=H{n+1}/G{n+1}", tot[1] / tot[0]), None, None] + [(f"=SUM({c}5:{c}{n})", t) for c, t in zip("GHIJ", tot)],
           ["totalt", "total", "total", "totalp", "total", "total", "total", "total", "total", "total"])

    h = L.hoja("Escenarios", "Qué me cuesta cada respuesta", "", (38, 14, 20, 20))
    L.fila(h, 3, ["Respuesta", "Alza", "Costo anual", "Costo extra al año"], "cab")
    esc = [("Rechazar el alza", CERO), ("Aceptar solo lo justificado", justificada)]
    if contra is not None:
        esc.append(("Contraoferta", contra))
    esc.append(("Aceptar lo pedido", tot[1] / tot[0]))
    for k, (nom, x) in enumerate(sorted(esc, key=lambda e: e[1])):
        q = 5 + k
        L.fila(h, 4 + k, [nom, x, (f"='Productos'!$G${n+1}*(1+B{q})", tot[0] * (1 + x)), (f"='Productos'!$G${n+1}*B{q}", tot[0] * x)], ["texto", "pct", "num", "num"])
    for k, a in enumerate(avisos + cfg.get("notas", [])):
        h.write(6 + len(esc) + k, 0, a)
    L.cierra()

    print(f"Alza pedida: {por100(tot[1] / tot[0])} (promedio según tu gasto). Justificada: {por100(justificada)}.")
    for c in comps:
        print(f"  {c['nombre']}: varió {por100(c['var'])}, pesa {float(D(c['peso'])) * 100:.0f}% y aporta {por100(D(c['peso']) * c['var'])}")
    print(f"Costo anual hoy {pesos(tot[0])}. Extra pedido {pesos(tot[1])}; extra justificado {pesos(tot[2])}; en discusión {pesos(tot[3])}.")
    print(f"Cada mes que se posterga el alza justificada ahorra {pesos(tot[2] / 12)}.")
    if contra is not None:
        print(f"Contraoferta de {por100(contra)}: cuesta {pesos(tot[0] * contra)} extra al año, {pesos(tot[1] - tot[0] * contra)} menos que lo pedido.")
    if cfg.get("pago_dias"):
        d = cfg["pago_dias"]
        x = tot[0] * (1 + justificada) / 365 * (D(d["hoy"]) - D(d["propuesto"]))
        print(f"Pagar a {d['propuesto']} días en vez de {d['hoy']} adelanta {pesos(x)} de caja, una sola vez.")
    for p in prods:
        x = p["precio_pedido"] / p["precio_actual"] - 1
        print(f"  {p['producto']}: piden {por100(x)}" + (" (bajo lo justificado)" if x <= justificada else ""))
    for a in avisos:
        print("AVISO:", a)
    print(f"Planilla guardada en {salida}")


def principal():
    if len(sys.argv) != 4 or sys.argv[1] != "calcular":
        print(__doc__)
        return 1
    return calcular(sys.argv[2], sys.argv[3])


if __name__ == "__main__":
    corre(principal)
