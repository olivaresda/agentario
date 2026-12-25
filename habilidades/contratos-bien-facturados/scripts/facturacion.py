"""Compara lo que cada contrato permite cobrar con lo que de verdad se facturó, mes a mes.

  python facturacion.py citas   config.json
  python facturacion.py comparar config.json salida.xlsx
"""

import datetime as dt
import sys
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

from documentos import SIN_TEXTO, comprime, numeros_en, paginas_de
from planillas import Libro, Problema, corre, fecha, lee_config, normal, pesos, redondea, tabla, ubica


D = lambda x: Decimal(str(x))
CERO = Decimal(0)
mes_de = lambda d: (d.year, d.month)
mtxt = lambda m: f"{m[1]:02d}-{m[0]}"


def meses(desde, hasta):
    a, m = mes_de(desde)
    while (a, m) <= mes_de(hasta):
        yield (a, m)
        a, m = (a + 1, 1) if m == 12 else (a, m + 1)


def mes_mas(m, n):
    k = m[0] * 12 + m[1] - 1 + n
    return (k // 12, k % 12 + 1)


def en_mes(regla, m):
    """Una regla rige en el mes si empieza a más tardar en él y no terminó antes."""
    d, h = fecha(regla.get("desde")), fecha(regla.get("hasta"))
    return (not d or mes_de(d) <= m) and (not h or m <= mes_de(h))


def toca(regla, concepto):
    return not regla.get("conceptos") or normal(concepto) in map(normal, regla["conceptos"])


def precio(con, c, m, sin=None):
    """Precio unitario pactado para el mes. `sin` omite reajustes o descuentos, para reconocer errores típicos."""
    p, pasos = D(c["precio"]), []
    for r in sorted(con.get("reajustes", []), key=lambda r: fecha(r["desde"])):
        if sin != "reajustes" and toca(r, c["concepto"]) and mes_de(fecha(r["desde"])) <= m:
            p = D(r["precio"]) if r.get("precio") is not None else p * (1 + D(r["pct"]) / 100)
            pasos.append((f"precio nuevo {pesos(p)}" if r.get("precio") is not None else f"reajuste {r['pct']}%") + f" desde {r['desde']} ({r['cita_lugar']})")
    for r in con.get("descuentos", []):
        rige = en_mes(r, m) if sin != "fin_descuento" else mes_de(fecha(r["desde"])) <= m if r.get("desde") else True
        if sin != "descuentos" and toca(r, c["concepto"]) and rige:
            p *= 1 - D(r["pct"]) / 100
            pasos.append(f"descuento {r['pct']}% ({r['cita_lugar']})")
    return redondea(p, 2), pasos


def corresponde(con, c, m):
    """¿Este concepto se cobra en este mes?"""
    ini, fin = fecha(con["inicio"]), fecha(con.get("termino"))
    if m < mes_de(ini) or (fin and m > mes_de(fin)) or not en_mes(c, m):
        return False
    cada = c.get("cada", "mes")
    if cada == "mes":
        return True
    base = mes_de(fecha(c.get("desde")) or ini)
    pasados = (m[0] - base[0]) * 12 + m[1] - base[1]
    salto = {"trimestre": 3, "semestre": 6, "año": 12}
    if cada == "una vez":
        return pasados == 0
    if cada not in salto:
        raise Problema(f"{con['cliente']}, {c['concepto']}: «cada» debe ser mes, trimestre, semestre, año o una vez")
    return pasados % salto[cada] == 0


def carga(ruta):
    cfg = lee_config(ruta)
    ini, fin = fecha(cfg["desde"]), fecha(cfg["hasta"])
    alias = {normal(k): v for k, v in cfg.get("alias_clientes", {}).items()}
    mapa = {normal(k): v for k, v in cfg.get("alias_conceptos", {}).items()}
    claves = ("cliente", "fecha", "periodo", "concepto", "cantidad", "neto", "documento", "vence")
    f = cfg["facturas"]
    filas, avisos = tabla(f["archivo"], {k: f.get(k) for k in claves}, f.get("hoja"), numericas=("cantidad", "neto"), fechas=("fecha", "vence", "periodo"))
    contratos = {normal(c["cliente"]): c for c in cfg["contratos"]}
    for c in cfg["contratos"]:
        nombres = [normal(x["concepto"]) for x in c["conceptos"]]
        if len(set(nombres)) < len(nombres):
            raise Problema(f"{c['cliente']}: hay dos conceptos con el mismo nombre; si cambió el precio, usa «reajustes»")
    if len(contratos) < len(cfg["contratos"]):
        raise Problema("hay dos contratos con el mismo cliente; usa nombres distintos («Cliente, contrato 2») y asigna sus facturas con «alias_clientes»")
    for x in filas:
        x["cliente"] = alias.get(normal(x["cliente"]), x["cliente"])
        x["concepto_factura"], x["concepto"] = x["concepto"], mapa.get(normal(x["concepto"]), x["concepto"])
        if x["neto"] is None or x["fecha"] is None:
            raise Problema(f"{x['_archivo']}, fila {x['_fila']}: falta la fecha o el monto")
        x["mes"] = mes_de(x.get("periodo") or x["fecha"])
    fuera = [x for x in filas if not mes_de(ini) <= x["mes"] <= mes_de(fin)]
    if fuera:
        avisos.append(f"{len(fuera)} líneas facturadas son de otros meses y no se revisaron: filas {', '.join(str(x['_fila']) for x in fuera[:12])}.")
    filas = [x for x in filas if mes_de(ini) <= x["mes"] <= mes_de(fin)]
    uso = {}
    if cfg.get("cantidades"):
        q = cfg["cantidades"]
        us, av = tabla(q["archivo"], {k: q.get(k) for k in ("cliente", "mes", "concepto", "cantidad")}, q.get("hoja"), numericas=("cantidad",), fechas=("mes",))
        avisos += av
        for u in us:
            k = (normal(alias.get(normal(u["cliente"]), u["cliente"])), normal(mapa.get(normal(u["concepto"]), u["concepto"])), mes_de(u["mes"]))
            uso[k] = uso.get(k, CERO) + (u["cantidad"] or CERO)
    return cfg, ini, fin, contratos, filas, uso, avisos


def reglas(con):
    for c in con["conceptos"]:
        yield f"{c['concepto']}: precio", c
    yield f"vigencia: {con['inicio']} a {con.get('termino') or 'indefinido'}", con.get("vigencia", {})
    if con.get("plazo_pago_dias") is not None:
        yield f"plazo de pago: {con['plazo_pago_dias']} días", con.get("pago", {})
    for clave in ("reajustes", "descuentos", "otras_clausulas"):
        for r in con.get(clave, []):
            yield r.get("tema", clave[:-1]), r


def revisa_citas(cfg):
    """Cada precio, reajuste y descuento debe citar una frase que exista en el contrato."""
    errores, a_ojo, cache, dudas = [], [], {}, []
    for con in cfg["contratos"]:
        for tema, r in reglas(con):
            nombre = f"{con['cliente']}, {tema}"
            if not r.get("cita") or not r.get("archivo") or not r.get("cita_lugar"):
                errores.append(f"{nombre}: falta «archivo», «cita_lugar» o «cita»")
                continue
            a = ubica(r["archivo"])
            if a not in cache:
                cache[a] = {l: comprime(t) for l, t in paginas_de(a)}
            faltan = [k for k in ("precio", "pct", "incluidas") if r.get(k) is not None and D(r[k]) not in numeros_en(r["cita"])]
            if faltan:
                dudas.append(f"{nombre}: la cita no trae el número de {', '.join(faltan)}; compruébalo")
            if r["cita_lugar"] not in cache[a]:
                errores.append(f"{nombre}: {r['archivo']} no tiene «{r['cita_lugar']}»; tiene {', '.join(list(cache[a])[:6])}")
            elif len(cache[a][r["cita_lugar"]]) < SIN_TEXTO:
                a_ojo.append(f"{nombre}: {r['archivo']}, {r['cita_lugar']}: «{r['cita']}»")
            elif comprime(r["cita"]) not in cache[a][r["cita_lugar"]]:
                otra = [l for l, t in cache[a].items() if comprime(r["cita"]) in t]
                errores.append(f"{nombre}: la cita no aparece tal cual en {r['archivo']}, {r['cita_lugar']}" + (f"; está en {', '.join(otra)}" if otra else ""))
    return errores, a_ojo, dudas


def citas(ruta):
    cfg = lee_config(ruta)
    errores, a_ojo, dudas = revisa_citas(cfg)
    for e in errores:
        print("ERROR:", e)
    for d in dudas:
        print("AVISO:", d)
    for x in a_ojo:
        print("COMPROBAR A OJO (página escaneada):", x)
    print(f"{len(errores)} error(es) en las citas." if errores else "Las citas existen en los contratos. Falta que tú compruebes que cada número y fecha de la configuración dice lo mismo que su cita.")
    return 2 if errores else 0


def detalle_meses(ds):
    """08-2026 (4 unidades), 11-2026 (2 unidades)"""
    return ", ".join(mtxt(d["mes"]) + (f" ({pesos(d['cant'], 0 if d['cant'] % 1 == 0 else 1)} por cobrar)" if d.get("cant") is not None else "") for d in ds)


def comparar(ruta, salida):
    cfg, ini, fin, contratos, filas, uso, avisos = carga(ruta)
    errores, a_ojo, dudas = revisa_citas(cfg)
    avisos += dudas
    for con in contratos.values():
        i, t = fecha(con["inicio"]), fecha(con.get("termino"))
        if i.day != 1 and mes_de(ini) <= mes_de(i) <= mes_de(fin):
            avisos.append(f"{con['cliente']}: parte el {i:%d-%m-%Y}. Calculé ese mes completo; si se pactó proporcional, ajústalo.")
        if t and (t + dt.timedelta(1)).day != 1 and mes_de(ini) <= mes_de(t) <= mes_de(fin):
            avisos.append(f"{con['cliente']}: termina el {t:%d-%m-%Y}. Calculé ese mes completo; si se pactó proporcional, ajústalo.")
    if errores:
        raise Problema("hay citas que no calzan; corre «citas» y corrígelas primero")
    tol = D(cfg.get("tolerancia", 1))
    difs, detalle, usadas, sin_dato = [], [], set(), []

    por = defaultdict(list)
    for x in filas:
        por[(normal(x["cliente"]), normal(x["concepto"]), x["mes"])].append(x)
    for kc, con in contratos.items():
        for c in con["conceptos"]:
            for m in meses(ini, fin):
                k = (kc, normal(c["concepto"]), m)
                fs = por.get(k, [])
                usadas.update(id(f) for f in fs)
                fact = sum((f["neto"] for f in fs), CERO)
                docs = ", ".join(f"{f.get('documento') or 'fila ' + str(f['_fila'])}" for f in fs)
                debe, pasos, motivo, cant = CERO, [], "", Decimal(1)
                if corresponde(con, c, m):
                    p, pasos = precio(con, c, m)
                    if c.get("tipo", "fijo") == "por unidad":
                        cant = uso.get(k)
                        if cant is None:
                            sin_dato.append((con["cliente"], c["concepto"], m, fact, docs))
                            continue
                        cant = max(cant - D(c.get("incluidas", 0)), CERO)
                    else:
                        cant = D(c.get("cantidad", 1))
                    debe = redondea(p * cant, 2)
                elif not fs:
                    continue
                dif = fact - debe
                if abs(dif) > tol:
                    alt = lambda sin: redondea(precio(con, c, m, sin)[0] * cant, 2)
                    cerca = lambda x: abs(fact - x) <= tol
                    iguales = [f for f in fs if f["neto"] > 0]
                    if not corresponde(con, c, m):
                        motivo = "Se cobró fuera de lo que cubre el contrato (fecha o frecuencia)"
                    elif not fs:
                        motivo = "No se facturó"
                        if m == mes_de(fin):
                            avisos.append(f"{con['cliente']}, {c['concepto']}, {mtxt(m)}: es el último mes revisado; comprueba que no se haya facturado al mes siguiente.")
                    elif len(iguales) > 1 and len({f["neto"] for f in iguales}) == 1 and cerca(debe * len(iguales)):
                        motivo = "Parece facturado más de una vez"
                        vecinos = [n for n in (mes_mas(m, -1), mes_mas(m, 1)) if mes_de(ini) <= n <= mes_de(fin) and corresponde(con, c, n) and not por.get((k[0], k[1], n))]
                        if vecinos:
                            motivo += f"; pero {' y '.join(mtxt(n) for n in vecinos)} no tiene factura y una podría ser de ese mes"
                    elif cerca(alt("reajustes")):
                        motivo = "Se cobró el precio sin el reajuste pactado"
                    elif cerca(alt("descuentos")):
                        motivo = "No se aplicó el descuento pactado"
                    elif cerca(alt("fin_descuento")):
                        motivo = "Se siguió aplicando un descuento que ya terminó"
                        pasos = pasos + [f"descuento {r['pct']}% hasta {r['hasta']} ({r['cita_lugar']})" for r in con.get("descuentos", []) if toca(r, c["concepto"]) and r.get("hasta") and mes_de(fecha(r["hasta"])) < m]
                    elif c.get("tipo") == "por unidad" and p and (fact / p) % 1 == 0:
                        motivo = f"Se cobraron {pesos(fact / p)} unidades y corresponden {pesos(cant)}"
                    else:
                        motivo = "Diferencia por revisar: no calza con un error típico"
                    difs.append({"cliente": con["cliente"], "concepto": c["concepto"], "mes": m, "debe": debe, "fact": fact, "dif": dif, "motivo": motivo, "cant": cant if c.get("tipo") == "por unidad" else None,
                                 "docs": docs or "sin factura", "cita": f"{Path(c['archivo']).name}, {c['cita_lugar']}" + (f"; {'; '.join(pasos)}" if pasos else "")})
                detalle.append((con["cliente"], c["concepto"], m, cant, debe, fact, docs, "; ".join(pasos)))
    for x in filas:
        if id(x) not in usadas:
            hay = normal(x["cliente"]) in contratos
            difs.append({"cliente": x["cliente"], "concepto": x["concepto_factura"], "mes": x["mes"], "debe": None, "fact": x["neto"], "dif": x["neto"],
                         "motivo": "El concepto no está en el contrato" if hay else "No tengo el contrato de este cliente", "docs": x.get("documento") or f"fila {x['_fila']}", "cita": "—"})
    plazos = []
    for x in filas:
        con = contratos.get(normal(x["cliente"]))
        if con and x.get("vence") and con.get("plazo_pago_dias") is not None and (x["vence"] - x["fecha"]).days != int(con["plazo_pago_dias"]):
            plazos.append(f"{x['cliente']}, {x.get('documento') or 'fila ' + str(x['_fila'])}: da {(x['vence'] - x['fecha']).days} días para pagar y el contrato dice {con['plazo_pago_dias']}: debía vencer el {x['fecha'] + dt.timedelta(int(con['plazo_pago_dias'])):%d-%m-%Y}.")

    # un mismo error repetido varios meses es un solo hallazgo
    grupos = {}
    for d in difs:
        grupos.setdefault((d["cliente"], d["concepto"], d["motivo"], d["dif"] > 0, d["debe"] is None), []).append(d)
    hall = sorted(grupos.items(), key=lambda g: -abs(sum(d["dif"] for d in g[1])))
    clase = lambda k: "Por aclarar" if k[4] else "Cobramos de más" if k[3] else "Dejamos de cobrar"
    accion = {"Dejamos de cobrar": "Factura complementaria, si el contrato y el plazo lo permiten", "Cobramos de más": "Nota de crédito o devolución", "Por aclarar": "Buscar el respaldo (anexo, orden de compra) antes de corregir"}
    tot = defaultdict(lambda: defaultdict(lambda: CERO))
    for k, ds in hall:
        tot[k[0]][clase(k)] += abs(sum(d["dif"] for d in ds))

    L = Libro(salida)
    h = L.hoja("Resumen", "¿Se está cobrando lo que se firmó?", f"{cfg.get('empresa', '')} · {mtxt(mes_de(ini))} a {mtxt(mes_de(fin))} · Montos netos en {cfg.get('moneda', '$')}. Borrador para revisión.", (34, 20, 20, 20, 40))
    L.fila(h, 3, ["Cliente", "Dejamos de cobrar", "Cobramos de más", "Por aclarar", "Situación"], "cab")
    nombres = [c["cliente"] for c in cfg["contratos"]] + sorted({x for x in tot if normal(x) not in contratos})
    pend = {s[0] for s in sin_dato}
    for i, n in enumerate(nombres):
        t = tot.get(n, {})
        v = [t.get(k, CERO) for k in ("Dejamos de cobrar", "Cobramos de más", "Por aclarar")]
        est = ("Con diferencias", "ojo") if any(v) else ("Falta la cantidad usada", "ojo") if n in pend else ("Sin diferencias en lo revisado", "bien")
        L.fila(h, 4 + i, [n] + v + [est[0] + (" y falta la cantidad usada" if any(v) and n in pend else "")], ["texto", "num", "num", "num", est[1]])
    r = 4 + len(nombres)
    g = lambda k: sum((t.get(k, CERO) for t in tot.values()), CERO)
    L.fila(h, r, ["Total"] + [(f"=SUM({c}5:{c}{r})", g(k)) for c, k in zip("BCD", ("Dejamos de cobrar", "Cobramos de más", "Por aclarar"))] + [""], ["totalt", "total", "total", "total", "totalt"])
    r += 2
    if cfg.get("notas") or avisos or plazos or sin_dato or a_ojo:
        L.fila(h, r, ["Para tener en cuenta"], "cab")
        r += 1
    for a in cfg.get("notas", []) + avisos + plazos + [f"Sin revisar: {c}, {q}, {mtxt(m)}. Falta la cantidad usada (se facturó {pesos(f)}{', ' + d if d else ''})." for c, q, m, f, d in sin_dato] + [f"Comprobar a ojo, página escaneada: {x}" for x in a_ojo]:
        h.write(r, 0, a)
        r += 1
    h = L.hoja("Hallazgos", "Cada diferencia, con su respaldo", "Un error repetido varios meses aparece como un solo hallazgo. El motivo es una pista del programa: confírmalo.", (26, 24, 18, 22, 16, 38, 30, 44, 34))
    L.fila(h, 3, ["Cliente", "Concepto", "Tipo", "Meses", "Monto", "Motivo probable", "Facturas", "Respaldo en el contrato", "Corrección sugerida"], "cab")
    for i, (k, ds) in enumerate(hall):
        c = clase(k)
        L.fila(h, 4 + i, [k[0], k[1], c, detalle_meses(ds), abs(sum(d["dif"] for d in ds)), k[2], ", ".join(dict.fromkeys(d["docs"] for d in ds)), ds[-1]["cita"], accion[c]],
               ["texto", "texto", "mal" if c == "Cobramos de más" else "ojo", "texto", "num", "texto", "texto", "texto", "texto"])
    h = L.hoja("Mes a mes", "Lo pactado contra lo facturado", "", (28, 26, 11, 12, 16, 16, 16, 26, 50))
    L.fila(h, 3, ["Cliente", "Concepto", "Mes", "Cantidad", "Debió cobrarse", "Se facturó", "Diferencia", "Facturas", "Ajustes aplicados al precio"], "cab")
    for i, (cl, co, m, q, de, fa, do, pa) in enumerate(detalle):
        n = 5 + i
        L.fila(h, 4 + i, [cl, co, mtxt(m), q, de, fa, (f"=F{n}-E{n}", fa - de), do, pa], ["texto", "texto", "texto", "num", "num", "num", "num", "texto", "texto"])
    h.freeze_panes(4, 0)
    h = L.hoja("Contratos", "De dónde salió cada condición", "Citas textuales. Compara cada número con su cita.", (28, 30, 34, 60, 28))
    L.fila(h, 3, ["Cliente", "Tema", "Lo que se usó", "Cita del contrato", "Dónde"], "cab")
    r = 4
    for con in cfg["contratos"]:
        for tema, x in reglas(con):
            usado = "; ".join(f"{k}: {pesos(D(x[k]), 2 if D(x[k]) % 1 else 0) if isinstance(x[k], (int, float)) else x[k]}" for k in ("precio", "cantidad", "incluidas", "cada", "pct", "desde", "hasta") if x.get(k) is not None)
            L.fila(h, r, [con["cliente"], tema.capitalize(), usado, x["cita"], f"{Path(x['archivo']).name}, {x['cita_lugar']}"])
            r += 1
    L.cierra()

    print(f"Revisé {len(contratos)} contratos y {len(filas)} líneas facturadas. Dejamos de cobrar {pesos(g('Dejamos de cobrar'))}; cobramos de más {pesos(g('Cobramos de más'))}; por aclarar {pesos(g('Por aclarar'))}.")
    for k, ds in hall:
        print(f"  {clase(k).upper()} {pesos(abs(sum(d['dif'] for d in ds)))}: {k[0]}, {k[1]}, {detalle_meses(ds)}. {k[2]}. [{', '.join(dict.fromkeys(d['docs'] for d in ds))}]")
    for c, q, m, f, d in sin_dato:
        print(f"  SIN REVISAR: {c}, {q}, {mtxt(m)}: falta la cantidad usada")
    for a in avisos + plazos + [f"comprobar a ojo {x}" for x in a_ojo]:
        print("AVISO:", a)
    print(f"Planilla guardada en {salida}")


def principal():
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == "citas":
        return citas(a[1])
    if len(a) == 3 and a[0] == "comparar":
        return comparar(a[1], a[2])
    print(__doc__)
    return 1


if __name__ == "__main__":
    corre(principal)
