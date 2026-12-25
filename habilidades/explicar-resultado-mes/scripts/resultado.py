"""Compara el resultado del mes con el presupuesto.

  python resultado.py cuadrar  config.json
  python resultado.py analizar config.json analisis.json
  python resultado.py planilla config.json analisis.json explicaciones.json salida.xlsx
"""
import json
import sys
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

from planillas import Libro, Problema, corre, lee_config, normal, pesos, tabla

CERO = Decimal(0)


def carga(ruta):
    cfg = lee_config(ruta)
    r = cfg["resumen"]
    filas, avisos = tabla(r["archivo"], {k: r.get(k) for k in ("cuenta", "real", "presupuesto", "anterior")},
                          r.get("hoja"), numericas=("real", "presupuesto", "anterior"))
    filas = [f for f in filas if f["cuenta"]]
    tipos = {normal(k): v for k, v in cfg["tipos"].items()}
    subt = {normal(k): v for k, v in cfg.get("subtotales", {}).items()}
    malos = sorted({v for v in tipos.values() if v not in ("ingreso", "gasto")})
    if malos:
        raise Problema(f"el tipo de cuenta debe ser «ingreso» o «gasto», no {malos}")
    huerfanas = [f["cuenta"] for f in filas if normal(f["cuenta"]) not in tipos and normal(f["cuenta"]) not in subt]
    if huerfanas:
        raise Problema(f"faltan por clasificar en la configuración: {', '.join(huerfanas)}")
    cuentas = [dict(f, tipo=tipos[normal(f["cuenta"])]) for f in filas if normal(f["cuenta"]) in tipos]
    vistas = [normal(c["cuenta"]) for c in cuentas]
    repetidas = sorted({c["cuenta"] for c in cuentas if vistas.count(normal(c["cuenta"])) > 1})
    if repetidas:
        raise Problema(f"cuentas repetidas en el resumen: {', '.join(repetidas)}")
    ausentes = [k for k in cfg["tipos"] if normal(k) not in vistas]
    if ausentes:
        raise Problema(f"la configuración nombra cuentas que no están en el archivo: {', '.join(ausentes)}")
    for c in cuentas:
        for k in ("real", "presupuesto"):
            if c[k] is None:
                avisos.append(f"{c['cuenta']}: sin dato en «{r[k]}» (fila {c['_fila']}); lo tomé como cero.")
                c[k] = CERO
        c["anterior"] = c.get("anterior")
    detalle = None
    if cfg.get("detalle"):
        d = cfg["detalle"]
        detalle, av = tabla(d["archivo"], {k: d.get(k) for k in ("cuenta", "monto", "fecha", "glosa", "documento")},
                            d.get("hoja"), numericas=("monto",), fechas=("fecha",))
        avisos += av
        signo = {k: Decimal(v) for k, v in cfg.get("signo_detalle", {"ingreso": 1, "gasto": 1}).items()}
        for m in detalle:
            m["monto"] = (m["monto"] or CERO) * signo.get(tipos.get(normal(m["cuenta"])), Decimal(1))
    return cfg, cuentas, [f for f in filas if normal(f["cuenta"]) in subt], subt, detalle, avisos


def resultado(cuentas, campo):
    return sum((c[campo] or CERO) * (1 if c["tipo"] == "ingreso" else -1) for c in cuentas)


def cuadratura(cfg, cuentas, subtotales, subt, detalle):
    tol = Decimal(str(cfg.get("tolerancia", 1)))
    por = {normal(c["cuenta"]): c for c in cuentas}
    fallas = []
    for s in subtotales:
        por_s = subt[normal(s["cuenta"])]
        for campo in ("real", "presupuesto"):
            if s[campo] is None:
                continue
            try:
                esperado = sum((por[normal(x)][campo] for x in por_s.get("suma", [])), CERO) \
                    - sum((por[normal(x)][campo] for x in por_s.get("resta", [])), CERO)
            except KeyError as e:
                raise Problema(f"el subtotal «{s['cuenta']}» usa una cuenta que no existe: {e}")
            if abs(esperado - s[campo]) > tol:
                fallas.append({"que": f"Subtotal «{s['cuenta']}» ({campo})", "archivo": str(s[campo]),
                               "calculado": str(esperado), "diferencia": str(s[campo] - esperado)})
    if detalle is not None:
        suma = defaultdict(lambda: CERO)
        for m in detalle:
            suma[normal(m["cuenta"])] += m["monto"]
        for k in sorted(set(suma) - set(por)):
            fallas.append({"que": f"El detalle tiene la cuenta «{k}», que no está en el resumen", "archivo": "0",
                           "calculado": str(suma[k]), "diferencia": str(-suma[k])})
        for k, c in por.items():
            if abs(suma[k] - c["real"]) > tol:
                fallas.append({"que": f"{c['cuenta']}: resumen contra detalle", "archivo": str(c["real"]),
                               "calculado": str(suma[k]), "diferencia": str(c["real"] - suma[k])})
    return fallas


def cuadrar(ruta):
    cfg, cuentas, st, subt, det, avisos = carga(ruta)
    for a in avisos:
        print("AVISO:", a)
    print(f"Cuentas: {len(cuentas)}. Resultado real {pesos(resultado(cuentas, 'real'))}, "
          f"presupuesto {pesos(resultado(cuentas, 'presupuesto'))}.")
    if det is None:
        print("AVISO: sin detalle contable no puedo comprobar las cuentas ni buscar causas.")
    fallas = cuadratura(cfg, cuentas, st, subt, det)
    if fallas:
        print(f"NO CUADRA: {len(fallas)} diferencia(s). Detente y muéstralas a la persona.")
        for f in fallas:
            print(f"  - {f['que']}: archivo {pesos(Decimal(f['archivo']))}, calculado {pesos(Decimal(f['calculado']))}, "
                  f"diferencia {pesos(Decimal(f['diferencia']))}")
        return 2
    print("CUADRA: subtotales y detalle coinciden con el resumen." if det is not None else "CUADRAN los subtotales.")


def analizar(ruta, salida):
    cfg, cuentas, st, subt, det, avisos = carga(ruta)
    fallas = cuadratura(cfg, cuentas, st, subt, det)
    if fallas and not cfg.get("diferencias_aceptadas_por"):
        raise Problema("los datos no cuadran; corre «cuadrar» y resuélvelo con la persona. Si decide seguir igual, "
                       "anota su nombre en «diferencias_aceptadas_por»")
    u = cfg["umbral"]
    um, up = Decimal(str(u["monto"])), Decimal(str(u["porcentaje"])) / 100
    regla = u.get("regla", "ambos")
    lineas = []
    for c in cuentas:
        var = c["real"] - c["presupuesto"]
        efecto = var if c["tipo"] == "ingreso" else -var
        pct = var / abs(c["presupuesto"]) if c["presupuesto"] else None
        pm, pp = abs(var) >= um, pct is None and var != 0 or pct is not None and abs(pct) >= up
        relevante = (pm and pp) if regla == "ambos" else (pm or pp)
        movs = sorted((m for m in det or [] if normal(m["cuenta"]) == normal(c["cuenta"])), key=lambda m: -abs(m["monto"]))
        contrarios = [m for m in movs if m["monto"] < 0 and abs(m["monto"]) >= um]
        lineas.append({
            "cuenta": c["cuenta"], "tipo": c["tipo"], "fila": c["_fila"],
            "real": str(c["real"]), "presupuesto": str(c["presupuesto"]),
            "anterior": None if c["anterior"] is None else str(c["anterior"]),
            "variacion": str(var), "variacion_pct": None if pct is None else str(round(pct, 4)),
            "efecto_en_resultado": str(efecto), "relevante": bool(relevante),
            "ojo_compensacion": bool(not relevante and contrarios),
            "movimientos": [{"cita": f"{m['_archivo']}, fila {m['_fila']}", "fecha": str(m.get("fecha") or ""),
                             "glosa": m.get("glosa", ""), "documento": m.get("documento", ""), "monto": str(m["monto"])}
                            for m in movs[:25]],
            "movimientos_total": len(movs)})
    lineas.sort(key=lambda x: (not x["relevante"], -abs(Decimal(x["efecto_en_resultado"]))))
    totales = {t: {k: str(sum((c[k] for c in cuentas if c["tipo"] == t), CERO)) for k in ("real", "presupuesto")} for t in ("ingreso", "gasto")}
    out = {"totales": totales, "empresa": cfg.get("empresa", ""), "periodo": cfg.get("periodo", ""), "moneda": cfg.get("moneda", "$"),
           "umbral": u, "avisos": avisos, "diferencias": fallas,
           "resultado_real": str(resultado(cuentas, "real")), "resultado_presupuesto": str(resultado(cuentas, "presupuesto")),
           "lineas": lineas}
    Path(salida).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    dif = Decimal(out["resultado_real"]) - Decimal(out["resultado_presupuesto"])
    print(f"Resultado {pesos(Decimal(out['resultado_real']))}: {pesos(abs(dif))} {'sobre' if dif >= 0 else 'bajo'} el presupuesto"
          + (f" ({pesos(abs(dif / Decimal(out['resultado_presupuesto'])) * 100, 1)}%)." if Decimal(out["resultado_presupuesto"]) else "."))
    for t, nombre in (("ingreso", "Ingresos"), ("gasto", "Gastos")):
        re_, pr = (Decimal(totales[t][k]) for k in ("real", "presupuesto"))
        print(f"  {nombre}: {pesos(re_)}, {pesos(abs(re_ - pr))} {'sobre' if re_ >= pr else 'bajo'} el presupuesto.")
    for l in lineas:
        marca = "RELEVANTE" if l["relevante"] else "revisar: hay movimientos que se compensan" if l["ojo_compensacion"] else ""
        p = "sin presupuesto" if l["variacion_pct"] is None else f"{float(l['variacion_pct']) * 100:+.1f}%".replace('.', ',')
        print(f"  {l['cuenta']}: variación {pesos(Decimal(l['variacion']))} ({p}), efecto en resultado "
              f"{pesos(Decimal(l['efecto_en_resultado']))} {marca}")


ESTADOS = {"respaldada": "bien", "parcial": "ojo", "sin explicar": "mal", "se compensa": "ojo", "informativa": "texto"}


def planilla(ruta_cfg, ruta_an, ruta_ex, salida):
    a = json.loads(Path(ruta_an).read_text(encoding="utf-8"))
    ex = {normal(k): v for k, v in json.loads(Path(ruta_ex).read_text(encoding="utf-8")).items()}
    conocidas = {normal(l["cuenta"]) for l in a["lineas"]}
    errores = [f"«{k}» no es una cuenta del análisis" for k in ex if k not in conocidas]
    revision = []
    for l in a["lineas"]:
        e = ex.get(normal(l["cuenta"]))
        if not l["relevante"] and not e:
            if l["ojo_compensacion"]:
                errores.append(f"«{l['cuenta']}» parece normal, pero tiene movimientos grandes que se compensan: anótalos como causas, aunque no sumen la variación")
            continue
        if not e:
            errores.append(f"falta la explicación de «{l['cuenta']}», que es relevante")
            continue
        explicado = CERO
        for c in e.get("causas", []):
            if not c.get("fuente"):
                errores.append(f"{l['cuenta']}: la causa «{c.get('texto', '')}» no cita su fuente")
            explicado += Decimal(str(c.get("monto", 0)))
        if not l["relevante"]:  # movimientos que se compensan: se muestran, no tienen que sumar la variación
            revision.append((l, e, explicado, CERO, "se compensa" if l["ojo_compensacion"] else "informativa"))
            continue
        resto = Decimal(l["variacion"]) - explicado
        # el estado sale de la cuenta, no de la opinión: con saldo sin explicar no puede decir «respaldada»
        tol = max(Decimal(1), abs(Decimal(l["variacion"])) * Decimal("0.02"))
        estado = "sin explicar" if not e.get("causas") else "respaldada" if abs(resto) <= tol and not e.get("dudas") else "parcial"
        if estado != "respaldada" and not e.get("confirmar_con"):
            errores.append(f"{l['cuenta']}: queda {estado}; indica en «confirmar_con» quién puede aclararlo (nombre o cargo). Saldo sin explicar: {pesos(resto)}")
        revision.append((l, e, explicado, resto, estado))
    if errores:
        raise Problema("corrige las explicaciones:\n  - " + "\n  - ".join(errores))

    L = Libro(salida)
    p = a["periodo"]
    h = L.hoja("Resumen", f"Resultado de {p} contra presupuesto", f"{a['empresa']} · Cifras en {a['moneda']}. Borrador para revisión.",
               (34, 16, 16, 16, 12, 18, 16, 16))
    con_ant = any(l["anterior"] is not None for l in a["lineas"])
    r = 3
    L.fila(h, r, ["Cuenta", "Real", "Presupuesto", "Variación", "Var. %", "Efecto en resultado", "¿Relevante?"] + (["Mes anterior"] if con_ant else []), "cab")
    orden = sorted(a["lineas"], key=lambda l: l["fila"])
    ini = r + 2
    for l in orden:
        r += 1
        n = r + 1
        real, pre = Decimal(l["real"]), Decimal(l["presupuesto"])
        L.fila(h, r, [l["cuenta"], real, pre, (f"=B{n}-C{n}", real - pre),
                      (f'=IF(C{n}=0,"",D{n}/ABS(C{n}))', float((real - pre) / abs(pre)) if pre else ""),
                      (f"={'' if l['tipo'] == 'ingreso' else '-'}D{n}", Decimal(l["efecto_en_resultado"])),
                      "Sí" if l["relevante"] else "Compensaciones" if l["ojo_compensacion"] else ""],
               ["texto", "num", "num", "num", "pct", "num", "ojo" if l["relevante"] or l["ojo_compensacion"] else "texto"])
        if con_ant:
            L.pon(h, r, 7, None if l["anterior"] is None else Decimal(l["anterior"]), "num")
    fin = r + 1
    r += 1
    signo = lambda col: "=" + "".join(("+" if l["tipo"] == "ingreso" else "-") + f"{col}{ini + i}" for i, l in enumerate(orden))
    rr, rp = Decimal(a["resultado_real"]), Decimal(a["resultado_presupuesto"])
    L.fila(h, r, ["Resultado", (signo("B"), rr), (signo("C"), rp), (f"=B{r+1}-C{r+1}", rr - rp),
                  (f'=IF(C{r+1}=0,"",D{r+1}/ABS(C{r+1}))', float((rr - rp) / abs(rp)) if rp else ""),
                  (f"=SUM(F{ini}:F{fin})", rr - rp), ""], ["totalt", "total", "total", "total", "totalp", "total", "totalt"])
    r += 2
    u = a["umbral"]
    for t in [f"Relevante: diferencias desde {pesos(Decimal(str(u['monto'])))} {'y' if u.get('regla', 'ambos') == 'ambos' else 'o'} {u['porcentaje']}% del presupuesto."] + a["avisos"] + [f"Diferencia sin resolver: {d['que']} ({d['diferencia']})" for d in a["diferencias"]]:
        h.write(r, 0, t)
        r += 1

    h = L.hoja("Explicaciones", "Qué explica cada variación relevante", "Cada causa cita su fuente. Lo que no tiene respaldo queda como «sin explicar».",
               (26, 16, 44, 16, 34, 16, 26))
    r = 3
    L.fila(h, r, ["Cuenta", "Variación", "Causa", "Monto", "Fuente", "Estado", "Confirmar con"], "cab")
    fila_de = {l["cuenta"]: ini + i for i, l in enumerate(orden)}
    for l, e, explicado, resto, estado in revision:
        prim = r + 2
        variacion = (f"='Resumen'!D{fila_de[l['cuenta']]}", Decimal(l["variacion"]))
        for i, c in enumerate(e.get("causas", []) or []):
            r += 1
            L.fila(h, r, [l["cuenta"] if i == 0 else "", variacion if i == 0 else None, c["texto"], Decimal(str(c["monto"])),
                          c["fuente"], estado if i == 0 else "", e.get("confirmar_con", "") if i == 0 else ""],
                   ["texto", "num", "texto", "num", "texto", ESTADOS[estado] if i == 0 else "texto", "texto"])
        if estado in ("se compensa", "informativa"):
            continue
        if not e.get("causas") or abs(resto) > 1:
            r += 1
            saldo = (f"=B{prim}-SUM(D{prim}:D{r})", resto) if e.get("causas") else (f"=B{prim}", resto)
            L.fila(h, r, ["" if e.get("causas") else l["cuenta"], None if e.get("causas") else variacion,
                          "Saldo sin explicar" + (f": {e['dudas']}" if e.get("dudas") else ""), saldo, "—",
                          "sin explicar", e.get("confirmar_con", "")], ["texto", "num", "texto", "num", "texto", "mal", "texto"])
    L.cierra()
    for l, e, explicado, resto, estado in revision:
        if estado in ("se compensa", "informativa"):
            print(f"  {l['cuenta']}: {estado}; {len(e.get('causas', []))} movimientos anotados")
            continue
        print(f"  {l['cuenta']}: {estado}; explicado {pesos(explicado)} de {pesos(Decimal(l['variacion']))}, saldo {pesos(resto)}")
    print(f"Planilla guardada en {salida}")


def principal():
    a = sys.argv[1:]
    usos = {"cuadrar": (cuadrar, 1), "analizar": (analizar, 2), "planilla": (planilla, 4)}
    if not a or a[0] not in usos or len(a) - 1 != usos[a[0]][1]:
        print(__doc__)
        return 1
    return usos[a[0]][0](*a[1:])


if __name__ == "__main__":
    corre(principal)
