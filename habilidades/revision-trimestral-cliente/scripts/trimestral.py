"""Cruza ventas, despachos y reclamos de un cliente y arma la presentación de la revisión trimestral.

  python trimestral.py calcular config.json
  python trimestral.py presentar config.json revision.pptx
"""
import re
import sys
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

from fuentes import BAJA, SUBE, cifras_ajenas
from laminas import Laminas
from planillas import Libro, Problema, corre, fecha, lee_config, normal, pesos, redondea, tabla
from textos import MESES

CERO = Decimal(0)
D_ = lambda x: Decimal(str(x))


def trimestre(f):
    return f.year, (f.month - 1) // 3 + 1


def antes(t, n=1):
    k = t[0] * 4 + t[1] - 1 - n
    return k // 4, k % 4 + 1


nom = lambda t: f"T{t[1]} {t[0]}"
var = lambda a, b: None if not b else (a - b) / abs(b) * 100
pc = lambda x, s=False: "sin base" if x is None else (f"{redondea(x, 1):+}" if s else f"{redondea(x, 1)}").replace(".", ",") + "%"


def calcula(c):
    m = re.fullmatch(r"T([1-4]) (\d{4})", c["trimestre"].strip().upper())
    if not m:
        raise Problema("«trimestre» se escribe así: T4 2026")
    T = (int(m[2]), int(m[1]))
    TA, TP = antes(T), antes(T, 4)
    avisos, r = [], {"T": T, "TA": TA, "TP": TP}
    if c.get("fecha_corte"):
        fc = fecha(c["fecha_corte"])
        if trimestre(fc) == T and trimestre(fc.fromordinal(fc.toordinal() + 1)) == T:
            avisos.append(f"el trimestre no ha terminado: los datos llegan al {fc:%d-%m-%Y}. Compararlo con trimestres completos lo muestra peor de lo que es.")
            r["parcial"] = fc
    v = c["ventas"]
    fs, a = tabla(v["archivo"], {k: v.get(k) for k in ("fecha", "producto", "unidades", "monto", "documento")}, v.get("hoja"), numericas=("unidades", "monto"), fechas=("fecha",))
    avisos += a
    alias = {normal(k): x for k, x in c.get("alias_productos", {}).items()}
    prod = lambda p: alias.get(normal(p), p)
    vistos, tot, por = {}, defaultdict(lambda: CERO), defaultdict(lambda: defaultdict(lambda: [CERO, CERO]))
    for f in fs:
        if not f["fecha"] or f["monto"] is None:
            raise Problema(f"{f['_archivo']}, fila {f['_fila']}: falta la fecha o el monto")
        if f.get("documento"):
            k = (f["documento"], normal(f["producto"]), f["monto"], f.get("unidades"))
            if k in vistos:
                avisos.append(f"{f['_archivo']}: las filas {vistos[k]} y {f['_fila']} son idénticas (documento {f['documento']}). " + ("Conté solo la primera." if c.get("ignorar_duplicados") else "Las conté ambas: confirma si es un duplicado."))
                if c.get("ignorar_duplicados"):
                    continue
            vistos[k] = f["_fila"]
        t = trimestre(f["fecha"])
        tot[t] += f["monto"]
        x = por[prod(f["producto"])][t]
        x[0] += f["monto"]
        x[1] += f.get("unidades") or CERO
    if T not in tot:
        raise Problema(f"no hay ventas en {nom(T)}")
    r["serie"] = [(t, tot.get(t)) for t in [antes(T, n) for n in range(4, -1, -1)] if t in tot]
    r["productos"] = sorted(({"producto": p, "ahora": q[T][0], "antes": q[TA][0], "ano": q[TP][0], "u": q[T][1], "u_ano": q[TP][1]} for p, q in por.items()), key=lambda x: -x["ahora"])
    r.update(venta=tot[T], venta_ant=tot.get(TA), venta_ano=tot.get(TP), var_ant=var(tot[T], tot.get(TA)), var_ano=var(tot[T], tot.get(TP)))
    if TP not in tot:
        avisos.append(f"no hay ventas de {nom(TP)}: sin el mismo trimestre del año anterior, un cambio puede ser solo de temporada.")
    d = c.get("despachos")
    if d:
        fs, a = tabla(d["archivo"], {k: d.get(k) for k in ("pedido", "producto", "comprometida", "entregada", "pedidas", "unidades")}, d.get("hoja"), numericas=("pedidas", "unidades"), fechas=("comprometida", "entregada"))
        avisos += a
        hist, ent = defaultdict(list), defaultdict(lambda: CERO)
        # un pedido con varias filas llega a tiempo si todas llegan a tiempo
        for f in fs:
            if not f["comprometida"]:
                raise Problema(f"{f['_archivo']}, fila {f['_fila']}: falta la fecha comprometida")
            t = trimestre(f["comprometida"])
            f["a_tiempo"] = bool(f["entregada"] and f["entregada"] <= f["comprometida"])
            f["completo"] = f.get("pedidas") is None or (f.get("unidades") or CERO) >= f["pedidas"]
            hist[t].append(f)
            if f["entregada"] and trimestre(f["entregada"]) == T:
                ent[prod(f["producto"])] += f.get("unidades") or CERO
        for t, xs in hist.items():
            ped = {}
            for i, f in enumerate(xs):
                k = f.get("pedido") or i
                if k in ped:
                    a = ped[k]
                    a["a_tiempo"], a["completo"] = a["a_tiempo"] and f["a_tiempo"], a["completo"] and f["completo"]
                    a["entregada"] = None if not a["entregada"] or not f["entregada"] else max(a["entregada"], f["entregada"])
                else:
                    ped[k] = dict(f)
            hist[t] = list(ped.values())
        g = hist.get(T)
        if not g:
            raise Problema(f"no hay despachos comprometidos en {nom(T)}")
        q = lambda xs, k: D_(sum(x[k] for x in xs)) / len(xs) * 100 if xs else None
        tarde = [f for f in g if not f["a_tiempo"]]
        r["despachos"] = {"n": len(g), "tarde": len(tarde), "a_tiempo": q(g, "a_tiempo"), "completos": q(g, "completo"), "sin_entregar": sum(not f["entregada"] for f in g),
                          "a_tiempo_ant": q(hist.get(TA), "a_tiempo"), "serie": [(t, q(hist[t], "a_tiempo"), len(hist[t])) for t in [antes(T, n) for n in range(4, -1, -1)] if hist.get(t)],
                          "atraso": D_(sum((f["entregada"] - f["comprometida"]).days for f in tarde if f["entregada"])) / max(sum(bool(f["entregada"]) for f in tarde), 1),
                          "por_producto": sorted(((p, sum(1 for f in tarde if prod(f["producto"]) == p)) for p in {prod(f["producto"]) for f in tarde}), key=lambda x: -x[1])}
        r["cruce"] = []
        if v.get("unidades") and d.get("unidades"):
            for p in sorted(set(ent) | {x["producto"] for x in r["productos"] if x["u"]}):
                u = por[p][T][1] if p in por else CERO
                if u != ent[p]:
                    v_ = (por[p][T][0] / u * (u - ent[p])) if u > ent[p] else CERO
                    r["cruce"].append((p, u, ent[p], u - ent[p], redondea(v_)))
                    if normal(p) in {normal(k) for k in c.get("diferencias_aclaradas", {})}:
                        continue
                    avisos.append(f"{p}: facturaste {pesos(u)} unidades y entregaste {pesos(ent[p])} en el trimestre. Aclara la diferencia de {pesos(abs(u - ent[p]))} antes de presentar.")
    q = c.get("reclamos")
    if q:
        fs, a = tabla(q["archivo"], {k: q.get(k) for k in ("id", "fecha", "tipo", "cerrado", "pedido")}, q.get("hoja"), fechas=("fecha", "cerrado"))
        g = [f for f in fs if trimestre(f["fecha"]) == T]
        cer = [f for f in g if f["cerrado"]]
        tipos = defaultdict(list)
        for f in g:
            tipos[f["tipo"]].append(f)
        r["reclamos"] = {"n": len(g), "ant": sum(trimestre(f["fecha"]) == TA for f in fs), "abiertos": len(g) - len(cer), "dias": D_(sum((f["cerrado"] - f["fecha"]).days for f in cer)) / len(cer) if cer else None,
                         "tipos": sorted(((k, len(x), sum(not f["cerrado"] for f in x)) for k, x in tipos.items()), key=lambda x: -x[1]), "viejos": sum(not f["cerrado"] and trimestre(f["fecha"]) < T for f in fs)}
        if r["reclamos"]["viejos"]:
            avisos.append(f"hay {r['reclamos']['viejos']} reclamo(s) de trimestres anteriores sin cerrar.")
    for i, p in enumerate(c.get("propuestas", []), 1):
        s = p.get("impacto")
        if s:
            x = next((x for x in r["productos"] if normal(x["producto"]) == normal(s.get("producto"))), None) if s.get("producto") else {"ahora": r["venta"]}
            if x is None:
                raise Problema(f"propuesta {i}: no hay ventas del producto «{s['producto']}»")
            p["monto"] = redondea(x["ahora"] * D_(s["pct"]) / 100)
            p["cuenta"] = f"{s['pct']}% sobre {'la venta total' if not s.get('producto') else s['producto']} de {nom(T)}"
    return r, avisos


def muestra(r, avisos):
    print(f"Ventas {nom(r['T'])}: {pesos(r['venta'])}. Contra {nom(r['TA'])}: {pc(r['var_ant'], True)}. Contra {nom(r['TP'])}: {pc(r['var_ano'], True)}.")
    print("  " + "; ".join(f"{nom(t)} {pesos(v)}" for t, v in r["serie"]))
    for x in r["productos"]:
        print(f"  {x['producto']}: {pesos(x['ahora'])} ({pc(var(x['ahora'], x['ano']), True)} contra {nom(r['TP'])}; {pc(var(x['ahora'], x['antes']), True)} contra {nom(r['TA'])})")
    d = r.get("despachos")
    if d:
        print(f"Despachos: {d['n']}; a tiempo {pc(d['a_tiempo'])} (trimestre anterior {pc(d['a_tiempo_ant'])}); completos {pc(d['completos'])}; {d['tarde']} tarde, {d['sin_entregar']} sin entregar; atraso medio {pesos(d['atraso'], 1)} días.")
        print("  Tarde por producto: " + ", ".join(f"{p} {n}" for p, n in d["por_producto"]))
    q = r.get("reclamos")
    if q:
        print(f"Reclamos: {q['n']} (trimestre anterior {q['ant']}); {q['abiertos']} abiertos; resolución media {pesos(q['dias'], 1)} días.")
        print("  " + ", ".join(f"{t} {n}" for t, n, _ in q["tipos"]))
    for a in avisos:
        print("AVISO:", a)


def calcular(ruta):
    c = lee_config(ruta)
    r, avisos = calcula(c)
    muestra(r, avisos)
    for p in c.get("propuestas", []):
        if p.get("monto") is not None:
            print(f"Propuesta «{p['titulo']}»: {pesos(p['monto'])} por trimestre ({p['cuenta']}).")


def valores(r, c):
    """Cifras que se pueden citar, por tema: (números, porcentajes)."""
    V = {"ventas": ([r["venta"], r["venta_ant"], r["venta_ano"]] + [v for _, v in r["serie"]] + [r["venta"] - x for x in (r["venta_ant"], r["venta_ano"]) if x], [r["var_ant"], r["var_ano"]]), "productos": ([], []), "servicio": ([], []), "reclamos": ([], []), "propuestas": ([], [])}
    for p in r["productos"]:
        V["productos"][0].extend([p["ahora"], p["antes"], p["ano"], p["u"], p["u_ano"], p["ahora"] - p["ano"], p["ahora"] - p["antes"]])
        V["productos"][1].extend([var(p["ahora"], p["ano"]), var(p["ahora"], p["antes"]), p["ahora"] / r["venta"] * 100])
    d, q = r.get("despachos"), r.get("reclamos")
    if d:
        ant = d["a_tiempo_ant"]
        V["servicio"][0].extend([d["n"], d["tarde"], d["n"] - d["tarde"], d["atraso"], d["sin_entregar"]] + [n for _, n in d["por_producto"]] + [s[2] for s in d["serie"]] + ([d["a_tiempo"] - ant] if ant is not None else []) + [abs(x[3]) for x in r["cruce"]])
        V["ventas"][0].append(sum(x[4] for x in r["cruce"]))
        V["servicio"][1].extend([d["a_tiempo"], 100 - d["a_tiempo"], ant, d["completos"]] + [s[1] for s in d["serie"]])
    if q:
        V["reclamos"][0].extend([q["n"], q["ant"], q["abiertos"], q["dias"]] + [n for t in q["tipos"] for n in t[1:]])
    V["propuestas"][0].extend(p.get("monto") for p in c.get("propuestas", []))
    V["propuestas"][1].extend(D_(p["impacto"]["pct"]) for p in c.get("propuestas", []) if p.get("impacto"))
    todo = tuple([x for t in V.values() for x in t[i]] for i in (0, 1))
    return {"titulo_ventas": V["ventas"], "nota_ventas": V["ventas"], "titulo_servicio": V["servicio"], "nota_servicio": V["servicio"], "titulo_reclamos": V["reclamos"]}, todo


def presentar(ruta, salida):
    c = lee_config(ruta)
    r, avisos = calcula(c)
    muestra(r, avisos)
    E, t, (V, V_todo) = [], c["textos"], valores(r, c)
    extra = [D_(n) for n in c.get("cifras_externas", {})]
    todo = {k: ([x] if isinstance(x, str) else list(x)) for k, x in t.items()}
    todo["propuestas"] = [p.get(k, "") for p in c.get("propuestas", []) for k in ("titulo", "detalle", "necesitamos", "sin_impacto")] + [p["impacto"].get("supuesto") or "" for p in c.get("propuestas", []) if p.get("impacto")]
    todo["soluciones"] = list(c.get("soluciones", {}).values())
    extra += [D_(n) for x in r["productos"] for n in re.findall(r"\d+", x["producto"])]
    # palabras que distinguen a cada producto: «cápsulas», «molido»
    pal = {x["producto"]: set(re.findall(r"[a-z]{4,}", normal(x["producto"]))) for x in r["productos"]}
    propia = {k: w - set().union(*(o for j, o in pal.items() if j != k)) for k, w in pal.items()}
    limpia = lambda x: re.sub(r"\b[Tt][1-4] \d{4}\b|\b\d{1,2}[-/]\d{1,2}[-/]\d{4}\b|\b\d{1,2} de (?:" + "|".join(MESES) + r")\b", " ", x)

    def sentido(k, frase):
        """El texto no puede decir que sube lo que baja, ni usar la cifra de otro producto."""
        tx = normal(frase)
        sube, baja = bool(SUBE.search(tx)), bool(BAJA.search(tx))
        nombra = [x for x in r["productos"] if propia[x["producto"]] & set(re.findall(r"[a-z]{4,}", tx))]
        if len(nombra) == 1:
            x = nombra[0]
            v1, v2, que = var(x["ahora"], x["ano"]), var(x["ahora"], x["antes"]), x["producto"]
            nums = [x["ahora"], x["antes"], x["ano"], x["u"], x["u_ano"], x["ahora"] - x["ano"], x["ahora"] - x["antes"]] + [n for p, n in (r.get("despachos") or {"por_producto": []})["por_producto"] if p == que] + [y for z in r.get("cruce", []) if z[0] == que for y in z[1:]] + V["titulo_servicio"][0][:2]
            for o in cifras_ajenas(limpia(frase), nums + extra, [v1, v2, x["ahora"] / r["venta"] * 100] + extra) if k != "propuestas" else []:
                E.append(f"{k}: «{o}» no corresponde a {que}: «{frase}»")
        elif nombra:
            return
        elif re.search(r"\b(ventas?|vendimos|compras?|compraron)\b", tx) or k == "titulo_ventas":
            v1, v2, que = r["var_ano"], r["var_ant"], "las ventas"
        elif re.search(r"\b(a tiempo|puntual\w*)\b", tx) or k == "titulo_servicio":
            d = r.get("despachos") or {}
            v1 = v2 = d["a_tiempo"] - d["a_tiempo_ant"] if d.get("a_tiempo_ant") is not None else None
            que = "la puntualidad"
        else:
            return
        vs = [z for z in (v1, v2) if z is not None]
        if k in ("titulo_productos", "nota_productos") and r["venta_ano"]:
            vs = [z for z in (v1,) if z is not None]  # ese gráfico ya compara contra el año anterior
        if len(vs) == 2 and sube != baja and (vs[0] > 0) != (vs[1] > 0) and k != "propuestas" and not re.search(r"\b(contra|respecto|ano|trimestre|desde)\b", tx):
            E.append(f"{k}: «{frase}». {que[0].upper() + que[1:]}: {pc(v1, True)} contra {nom(r['TP'])} y {pc(v2, True)} contra {nom(r['TA'])}. Di contra qué comparas")
            return
        if vs and sube != baja and k != "propuestas" and not (re.search(r"\batras\w+", tx) and que != "las ventas") and all((z > 0) != sube for z in vs):
            E.append(f"{k}: «{frase}» dice lo contrario de los datos de {que} ({'; '.join(pc(z, True) for z in vs)})")

    for k, xs in todo.items():
        for x in xs:
            for fr in re.split(r"(?<=[.;])\s+", x):
                sentido(k, fr)
            for o in cifras_ajenas(limpia(x), V.get(k, V_todo)[0] + extra, V.get(k, V_todo)[1] + extra):
                E.append(f"{k}: «{o}» no sale de los datos de ese tema. Corrígela o anota de dónde viene en «cifras_externas»")
    falta = {"titulo_resumen", "titulo_ventas", "titulo_productos", "titulo_servicio", "titulo_reclamos", "funciono", "no_funciono", "titulo_propuestas", "acuerdos"} - set(t)
    if falta:
        E.append(f"faltan textos: {', '.join(sorted(falta))}")
    pr = c.get("propuestas", [])
    if len(pr) != 3:
        E.append(f"hay {len(pr)} propuestas; deben ser tres")
    for p in pr:
        if not p.get("impacto") and not p.get("sin_impacto"):
            E.append(f"propuesta «{p['titulo']}»: falta «impacto» o, en «sin_impacto», por qué no se puede estimar")
        if p.get("impacto") and not p["impacto"].get("supuesto"):
            E.append(f"propuesta «{p['titulo']}»: explica en «supuesto» de dónde sale el {p['impacto']['pct']}%")
        if not p.get("necesitamos"):
            E.append(f"propuesta «{p['titulo']}»: falta «necesitamos», lo que se pide al cliente")
    d, q = r.get("despachos"), r.get("reclamos")
    if r.get("cruce") and not c.get("diferencias_aclaradas"):
        E.append("las unidades facturadas y entregadas no cuadran: aclara cada diferencia en «diferencias_aclaradas» antes de mostrar cifras al cliente")
    for p, *_ in r.get("cruce", []):
        if c.get("diferencias_aclaradas") and not any(normal(k) == normal(p) for k in c["diferencias_aclaradas"]):
            E.append(f"falta aclarar la diferencia de {p} en «diferencias_aclaradas»")
    for k, x in c.get("diferencias_aclaradas", {}).items():
        if len(str(x).split()) < 4:
            E.append(f"diferencias_aclaradas «{k}»: explica qué pasó; si nadie lo sabe, escribe que está sin aclarar y no presentes todavía")
    if not t.get("no_funciono") or not t.get("funciono"):
        E.append("«funciono» y «no_funciono» no pueden ir vacíos")
    sol = {normal(k): x for k, x in c.get("soluciones", {}).items()}
    for tp, _, _ in (q or {"tipos": []})["tipos"]:
        if normal(tp) not in sol:
            E.append(f"reclamos por «{tp}»: di en «soluciones» qué se hizo, o «Pendiente»")
    for x in r["productos"]:
        cae = var(x["ahora"], x["ano"] if r["venta_ano"] else x["antes"])
        if cae is not None and cae < -5 and any(set(re.findall(r"[a-z]{4,}", normal(x["producto"]))) <= set(re.findall(r"[a-z]{4,}", normal(f))) for f in t.get("funciono", [])):
            print(f"AVISO: «{x['producto']}» está en lo que funcionó y cayó {pc(abs(cae))}. Revísalo.")
    if E:
        for e in E:
            print("ERROR:", e)
        print(f"{len(E)} error(es). No guardé la presentación.")
        return 2
    pie = f"{c['proveedor']} · {c['cliente']} · {nom(r['T'])}" + (f" (datos al {r['parcial']:%d-%m-%Y})" if r.get("parcial") else "")
    mon = c.get("moneda", "$")
    P = Laminas(pie)
    P.portada(f"Revisión trimestral {nom(r['T'])}", c["cliente"], c["proveedor"])
    P.titulo(t["titulo_resumen"])
    k = [(f"{mon} {pesos(r['venta'])}", "Ventas del trimestre", f"{pc(r['var_ano'], True)} contra {nom(r['TP'])}")]
    if d:
        k.append((pc(d["a_tiempo"]), "Despachos a tiempo", f"{pc(d['a_tiempo_ant'])} en {nom(r['TA'])}" if d["a_tiempo_ant"] is not None else f"{d['n']} despachos"))
    if q:
        k.append((str(q["n"]), "Reclamos", f"{q['ant']} en {nom(r['TA'])}; {q['abiertos'] + q['viejos']} sin cerrar en total"))
    P.cifras(k)
    P.parrafos(t.get("resumen", []), 4.6)
    P.titulo(t["titulo_ventas"])
    P.columnas([nom(a) for a, _ in r["serie"]], [float(v) for _, v in r["serie"]], f"Ventas por trimestre ({mon})", "#,##0")
    P.nota((t.get("nota_ventas") or f"Contra {nom(r['TA'])}: {pc(r['var_ant'], True)}. Contra {nom(r['TP'])}: {pc(r['var_ano'], True)}.") + (f" Incluye {mon} {pesos(sinent)} facturados y no entregados en el trimestre." if (sinent := sum(x[4] for x in r.get("cruce", []))) else ""))
    P.titulo(t["titulo_productos"])
    ps = r["productos"][:6]
    if len(r["productos"]) > 6:
        o = r["productos"][6:]
        ps = ps + [{"producto": "Otros", **{k: sum((x[k] for x in o), CERO) for k in ("ahora", "antes", "ano")}}]
    comp, ct = ("ano", r["TP"]) if r["venta_ano"] else ("antes", r["TA"])
    P.barras([x["producto"] for x in ps], [(nom(ct), [float(x[comp]) for x in ps]), (nom(r["T"]), [float(x["ahora"]) for x in ps])], f"Ventas por producto ({mon})")
    P.nota(t.get("nota_productos") or f"Cambio contra {nom(ct)}: " + "; ".join(f"{x['producto']} {pc(var(x['ahora'], x[comp]), True)}" for x in ps) + ".")
    P.titulo(t["titulo_servicio"])
    if d:
        P.columnas([nom(a) for a, _, _ in d["serie"]], [float(redondea(v, 1)) for _, v, _ in d["serie"]], "Despachos entregados en la fecha comprometida (%)", '0.0"%"', 100)
        P.nota(t.get("nota_servicio") or f"{d['tarde']} de {d['n']} despachos llegaron tarde, {pesos(d['atraso'], 1)} días en promedio. Completos: {pc(d['completos'])}.")
    else:
        P.parrafos(["No hay datos de despacho en esta revisión."])
    P.titulo(t["titulo_reclamos"])
    if q and q["tipos"]:
        P.tabla(["Motivo", "Reclamos", "Sin cerrar", "Qué se hizo"], [[a, n, ab, sol[normal(a)]] for a, n, ab in q["tipos"]], (3.2, 1.3, 1.3, 6.1))
        P.nota((f"Los cerrados se resolvieron en {pesos(q['dias'], 1)} días en promedio. " if q["dias"] is not None else "") + (f"Además, {q['viejos']} de trimestres anteriores sigue{'n' if q['viejos'] > 1 else ''} sin cerrar." if q["viejos"] else ""))
    else:
        P.parrafos(["No hubo reclamos en el trimestre." if q else "No hay datos de reclamos en esta revisión."])
    P.titulo(t.get("titulo_balance", "Qué funcionó y qué no"))
    P.dos("Funcionó", t["funciono"], "No funcionó", t["no_funciono"])
    P.titulo(t["titulo_propuestas"])
    P.propuestas([(p["titulo"], p["detalle"], f"{mon} {pesos(p['monto'])} por trimestre (estimado)" if p.get("monto") is not None else "Sin estimar", (f"{p['cuenta']}. {p['impacto']['supuesto']}" if p.get("impacto") else p["sin_impacto"]), p["necesitamos"]) for p in pr])
    P.nota("Para acordar hoy: " + "; ".join(t["acuerdos"]))
    internas = [(w, x) for x in P.textos for w in c.get("palabras_internas", []) if normal(w) in normal(x)]
    if internas:
        for w, x in internas:
            print(f"ERROR: una lámina menciona «{w}», que es interno: «{x}». Esta presentación la ve el cliente")
        print(f"{len(internas)} error(es). No guardé la presentación.")
        return 2
    P.guarda(salida, f"Revisión trimestral {nom(r['T'])}", c["proveedor"])
    print("RELEE las láminas: el programa reconoce palabras internas, no la misma idea dicha de otra forma.")
    print(f"Presentación de {P.n} láminas: {salida}")
    respaldo(c, r, avisos, Path(salida).with_name(f"INTERNO-respaldo-{Path(salida).stem}.xlsx"))


def respaldo(c, r, avisos, sal):
    L = Libro(sal)
    h = L.hoja("Ventas", f"Respaldo de cifras: {c['cliente']}, {nom(r['T'])}", "Uso interno. Cada cifra de la presentación sale de aquí.", (34, 17, 17, 17, 34, 14, 13))
    L.fila(h, 3, ["Producto", nom(r["T"]), nom(r["TA"]), nom(r["TP"]), f"Contra {nom(r['TA'])}", f"Contra {nom(r['TP'])}", "Peso"], "cab")
    n, ult = 4, 4 + len(r["productos"])
    v = lambda a, b: a / b - 1 if b > 0 else None
    for i, x in enumerate(r["productos"] + [{"producto": "Total", "ahora": r["venta"], "antes": r["venta_ant"] or CERO, "ano": r["venta_ano"] or CERO}]):
        f, tot = n + i, x["producto"] == "Total" and n + i == ult
        col = lambda k, val: (f"=SUM({k}{n+1}:{k}{ult})", val) if tot else val
        L.fila(h, f, [x["producto"], col("B", x["ahora"]), col("C", x["antes"]), col("D", x["ano"]),
                      (f'=IF(C{f+1}>0,B{f+1}/C{f+1}-1,"")', v(x["ahora"], x["antes"]) if x["antes"] > 0 else ""), (f'=IF(D{f+1}>0,B{f+1}/D{f+1}-1,"")', v(x["ahora"], x["ano"]) if x["ano"] > 0 else ""), (f"=B{f+1}/B${ult+1}", x["ahora"] / r["venta"])],
               ["totalt", "total", "total", "total", "totalp", "totalp", "totalp"] if tot else ["texto", "num", "num", "num", "pct", "pct", "pct"])
    f = ult + 2
    if c.get("propuestas"):
        L.fila(h, f, ["Propuesta", "Base", "Supuesto %", "Impacto", "Explicación"], "cab")
        for p in c["propuestas"]:
            if p.get("monto") is None:
                continue
            f += 1
            base = p["monto"] * 0 + (next(x["ahora"] for x in r["productos"] if normal(x["producto"]) == normal(p["impacto"]["producto"])) if p["impacto"].get("producto") else r["venta"])
            L.fila(h, f, [p["titulo"], base, D_(p["impacto"]["pct"]) / 100, (f"=ROUND(B{f+1}*C{f+1},0)", p["monto"]), p["impacto"]["supuesto"]], ["texto", "num", "pct", "num", "texto"])
    h = L.hoja("Servicio y reclamos", "Despachos, reclamos y serie de ventas", "", (44, 18, 18, 18))
    f = 3
    L.fila(h, f, ["Trimestre", "Ventas", "Despachos", "A tiempo %"], "cab")
    sd = {t: (n, x) for t, x, n in (r.get("despachos") or {"serie": []})["serie"]}
    for t, x in r["serie"]:
        f += 1
        n, q_ = sd.get(t, (None, None))
        L.fila(h, f, [nom(t), x, n, q_ / 100 if q_ is not None else None], ["texto", "num", "num", "pct"])
    datos_ = []
    if r.get("despachos"):
        d = r["despachos"]
        datos_ += [("Despachos del trimestre", d["n"]), ("Tarde", d["tarde"]), ("Sin entregar", d["sin_entregar"]), ("Completos, %", d["completos"]), ("Atraso medio, días", d["atraso"])] + [(f"Tarde: {p}", n) for p, n in d["por_producto"]]
    if r.get("reclamos"):
        q = r["reclamos"]
        datos_ += [("Reclamos del trimestre", q["n"]), ("Reclamos del trimestre anterior", q["ant"]), ("Sin cerrar, del trimestre", q["abiertos"]), ("Sin cerrar, de antes", q["viejos"]), ("Resolución media, días", q["dias"])] + [(f"Reclamos: {a}", n) for a, n, _ in q["tipos"]]
    f += 2
    L.fila(h, f, ["Dato", "Valor"], "cab")
    for i, x in enumerate(datos_, 1):
        L.fila(h, f + i, x, ["texto", "dec"])
    h = L.hoja("Por aclarar", "Lo que no cuadra o hay que confirmar", "", (110,))
    xs = avisos + [f"{k}: {x}" for k, x in c.get("diferencias_aclaradas", {}).items()] + [f"Cifra externa {k}: {x}" for k, x in c.get("cifras_externas", {}).items()]
    for i, a in enumerate(xs or ["Nada pendiente."]):
        L.pon(h, 3 + i, 0, a)
    L.cierra()
    print(f"Respaldo interno: {sal}")


def principal():
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == "calcular":
        return calcular(a[1])
    if len(a) == 3 and a[0] == "presentar":
        return presentar(a[1], a[2])
    print(__doc__)
    return 1


if __name__ == "__main__":
    corre(principal)
