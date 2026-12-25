"""Arma el resumen de una página para gerencia y mantiene al día el registro de decisiones.

  python gerencia.py extraer carpeta_documentos trabajo
  python gerencia.py calcular config.json
  python gerencia.py resumen trabajo config.json resumen.docx
"""
import re
import sys
from decimal import Decimal
from pathlib import Path

from documentos import numeros_en
from fuentes import BAJA, PROPUESTA, SUBE, Fuentes, cifras_ajenas, extraer, fecha_citada
from planillas import Libro, Problema, corre, fecha, lee_config, normal, pesos, tabla
from textos import coincide, datos
from word import Doc

D_ = lambda x: Decimal(str(x))
d_m = lambda f: f"{f:%d-%m-%Y}" if f else "—"
NEGATIVO = re.compile(r"\b(rechaz\w+|no (?:se|ha|han|hemos|pud\w+)|falta\w*|pendientes?|atras\w+|retom\w+|sin respuesta)\b")
CERRADA = ("cumplida", "anulada")


def cifra(x, u):
    dec = 1 if x is not None and x % 1 else 0
    return ("$ " if u == "$" else "") + pesos(x, dec) + ("%" if u == "%" else f" {u}" if u and u != "$" else "") if x is not None else "—"


def indicadores(cfg):
    c = cfg["indicadores"]
    fs, av = tabla(c["archivo"], {k: c.get(k) for k in ("indicador", "real", "meta", "anterior", "unidad", "mejor", "corte")}, c.get("hoja"), numericas=("real", "meta", "anterior"), fechas=("corte",))
    desde, hasta, tol = fecha(cfg["desde"]), fecha(cfg["hasta"]), D_(cfg.get("tolerancia_pct", 5))
    for x in fs:
        m = normal(x["mejor"])
        if m not in ("mayor", "menor"):
            raise Problema(f"«{x['indicador']}»: la columna «mejor» debe decir mayor o menor (¿es bueno que suba o que baje?)")
        x["notas"], x["color"] = [], "gris"
        if x["real"] is None:
            x["notas"].append("sin dato esta semana")
        elif x["meta"] is None:
            x["notas"].append("sin meta definida")
        else:
            falta = (x["meta"] - x["real"]) * (1 if m == "mayor" else -1)
            pct = falta / abs(x["meta"]) * 100 if x["meta"] else (Decimal(0) if falta <= 0 else Decimal(100))
            x["color"] = "verde" if falta <= 0 else "amarillo" if pct <= tol else "rojo"
        if x["real"] is not None and x.get("anterior") is not None:
            x["cambio"] = x["real"] - x["anterior"]
            if x["cambio"] and (x["cambio"] > 0) != (m == "mayor"):
                x["notas"].append("empeoró contra la semana anterior")
        if x.get("corte") and not desde <= x["corte"] <= hasta:
            x["notas"].append(f"dato del {d_m(x['corte'])}, no de esta semana")
            av.append(f"«{x['indicador']}» tiene un dato del {d_m(x['corte'])}: no es de esta semana.")
            x["color"] = "gris"
    return fs, av


def registro(cfg):
    c = cfg.get("registro")
    if not c:
        return [], []
    fs, av = tabla(c["archivo"], {k: c.get(k) for k in ("id", "decision", "fecha", "responsable", "plazo", "estado")}, c.get("hoja"), fechas=("fecha", "plazo"))
    if len({f["id"] for f in fs}) < len(fs):
        raise Problema("hay códigos repetidos en el registro de decisiones")
    return fs, av


def situa(x, hoy):
    if normal(x["estado"]) in CERRADA:
        return x["estado"].lower()
    if not x.get("plazo"):
        return "sin plazo"
    n = (hoy - x["plazo"]).days
    return f"vencida hace {n} día{'s' if n != 1 else ''}" if n > 0 else "vence hoy" if n == 0 else f"vence en {-n} día{'s' if n != -1 else ''}" if n >= -7 else "en plazo"


def calcular(ruta):
    cfg = lee_config(ruta)
    ind, av = indicadores(cfg)
    reg, a2 = registro(cfg)
    for x in ind:
        print(f"  {x['color'].upper()} {x['indicador']}: {cifra(x['real'], x['unidad'])}, meta {cifra(x['meta'], x['unidad'])}, semana anterior {cifra(x.get('anterior'), x['unidad'])}. {'; '.join(x['notas'])}")
    for x in reg:
        print(f"  {x['id']} {x['decision']} ({x['responsable'] or 'sin responsable'}, plazo {d_m(x['plazo'])}): {situa(x, fecha(cfg['hasta']))}")
    for a in av + a2:
        print("AVISO:", a)


def resumen(trabajo, ruta, salida):
    cfg, F = lee_config(ruta), Fuentes(trabajo)
    hoy = fecha(cfg["hasta"])
    ind, avisos = indicadores(cfg)
    reg, a2 = registro(cfg)
    avisos += a2
    E = F.errores
    puntos = cfg["puntos"]
    if len(puntos) != 3:
        E.append(f"hay {len(puntos)} puntos principales; deben ser tres")
    vals = [v for x in ind for v in (x["real"], x["meta"], x.get("anterior"), x.get("cambio"), (x["real"] / x["meta"] * 100 if x["real"] is not None and x["meta"] else None)) if v is not None]

    def afirma(nombre, h):
        """Un punto puede apoyarse en el cuadro de indicadores o en un documento."""
        if h.get("indicador"):
            x = next((i for i in ind if normal(i["indicador"]) == normal(h["indicador"])), None)
            if not x:
                E.append(f"{nombre}: no existe el indicador «{h['indicador']}»")
                return ""
            propios = [v for v in (x["real"], x["meta"], x.get("anterior"), x.get("cambio"), x["real"] / x["meta"] * 100 if x["meta"] and x["real"] is not None else None) if v is not None]
            base = propios + [D_(n) for r in h.get("fuentes", []) for n in _numeros(r.get("cita", ""))]
            for o in cifras_ajenas(h["texto"], base):
                E.append(f"{nombre}: «{o}» no está en el indicador ni en las fuentes")
            t = normal(h["texto"])
            sube, baja = bool(SUBE.search(t)), bool(BAJA.search(t))
            if x.get("cambio") and sube != baja and (x["cambio"] > 0) != sube and not re.search(r"\b(mejor|empeor)", t):
                E.append(f"{nombre}: el texto dice lo contrario del cuadro. «{x['indicador']}» pasó de {cifra(x['anterior'], x['unidad'])} a {cifra(x['real'], x['unidad'])}")
            if re.search(r"\b(cumpl\w+|super\w+|sobre|alcanz\w+) (?:con )?(?:de )?la meta\b", t) and not re.search(r"\bno (cumpl|super|alcanz)", t) and x["color"] in ("rojo", "amarillo"):
                E.append(f"{nombre}: «{x['indicador']}» no cumple la meta de {cifra(x['meta'], x['unidad'])}")
            if x["color"] == "gris" and x["notas"] and not re.search(r"\bdato del?\b", t):
                E.append(f"{nombre}: el dato de «{x['indicador']}» no es de esta semana. Dilo en el texto («dato del ...») o elige otro punto")
            return "; ".join([f"indicadores, fila {x['_fila']}"] + [F.cita(nombre, r) for r in h.get("fuentes", [])])
        return F.hecho(nombre, h)

    pts = [(p["texto"], afirma(f"punto {i}", p)) for i, p in enumerate(puntos, 1)]
    rie = [(p["texto"], afirma(f"riesgo {i}", p)) for i, p in enumerate(cfg.get("riesgos", []), 1)]
    for k, v in cfg.get("rojos_explicados", {}).items():
        if len(str(v).split()) < 4:
            E.append(f"rojos_explicados «{k}»: explica el motivo; sale en el resumen")
    dicho = normal(" ".join(p["texto"] for p in puntos + cfg.get("riesgos", [])))
    for x in ind:
        if x["color"] == "rojo" and normal(x["indicador"]) not in dicho and normal(x["indicador"]) not in map(normal, cfg.get("rojos_explicados", {})) and not any(normal(p.get("indicador")) == normal(x["indicador"]) for p in puntos + cfg.get("riesgos", [])):
            E.append(f"«{x['indicador']}» está en rojo y no aparece en los puntos ni en los riesgos. Menciónalo o explica en «rojos_explicados» por qué no")
    dec = []
    for d in cfg.get("decisiones", []):
        n = f"decisión «{d['tema']}»"
        f = F.hecho(n, {**d, "texto": d.get("contexto", "")})
        op = d.get("opciones", [])
        if len(op) < 2:
            E.append(f"{n}: necesita al menos dos opciones; «no hacer nada» puede ser una")
        if not d.get("recomendacion") or not any(normal(o["nombre"]) == normal(d["recomendacion"]) for o in op):
            E.append(f"{n}: «recomendacion» debe ser el nombre de una de las opciones")
        for k in ("por_que", "si_no_se_decide", "decide"):
            if not d.get(k):
                E.append(f"{n}: falta «{k}»")
        conocido = [x for x, _ in datos(d.get("cita", "") + " " + " ".join(r.get("cita", "") for r in d.get("fuentes", [])))]
        for r in d.get("fuentes", []):
            lug = F.cita(n, r)
            f += "" if lug in f else "; " + lug
        for o in op + [{"nombre": "por qué", "a_favor": d.get("por_que", "")}, {"nombre": "si no se decide", "a_favor": d.get("si_no_se_decide", "")}]:
            for x, t in datos(f"{o.get('a_favor', '')}. {o.get('en_contra', '')}"):
                if x[0] != "cantidad" and not any(coincide(x, y) for y in conocido) and not (o.get("supuesto") or d.get("supuesto")):
                    E.append(f"{n}, {o['nombre']}: «{t}» no está en las fuentes. Cítala en «fuentes» o márcala con «supuesto»")
        lim = fecha(d.get("antes_de"))
        if lim and lim < hoy:
            E.append(f"{n}: «antes_de» ya pasó")
        if lim and not any(fecha_citada(lim, r.get("cita", ""), d.get("dicho_el") or hoy) for r in [d] + d.get("fuentes", [])) and not d.get("antes_de_segun"):
            E.append(f"{n}: el {d_m(lim)} no sale de las citas. Cítala o explica en «antes_de_segun» por qué ese día")
        dec.append((d, f, lim))
    # registro: nunca se borra una fila; se cierra solo con respaldo
    porid, tocadas = {x["id"]: x for x in reg}, {}
    for x in cfg.get("cambios_registro", []):
        r = porid.get(x["id"])
        if not r:
            E.append(f"el registro no tiene la decisión {x['id']}")
            continue
        n = f"registro {x['id']}"
        tocadas[x["id"]] = f"{F.cita(n, x)}: «{x['cita']}»"
        ctx = normal(F.contexto(x))
        if normal(x.get("estado")) in CERRADA:
            raiz = lambda t: {w[:5] for w in re.findall(r"[a-z]{5,}", normal(t))}
            if not raiz(r["decision"]) & raiz(ctx) and not x.get("confirmada_por"):
                E.append(f"{n}: la cita no habla de «{r['decision']}»")
            if (m := NEGATIVO.search(ctx) or PROPUESTA.search(ctx)) and not x.get("confirmada_por"):
                E.append(f"{n}: el documento dice «{m[0]}»; eso no prueba que esté cerrada. Déjala abierta o di en «confirmada_por» quién lo confirmó")
            F.confirma(f"{x['id']} {r['decision']}: {x['estado']}", x)
            r["estado"] = x["estado"]
        elif x.get("plazo"):
            if not fecha_citada(x["plazo"], x["cita"], x.get("dicho_el") or hoy):
                E.append(f"{n}: el plazo nuevo {x['plazo']} no sale de la cita")
            if PROPUESTA.search(ctx) and not x.get("confirmada_por"):
                E.append(f"{n}: la cita propone un plazo, no lo acuerda. Déjala vencida y pide la decisión, o di en «confirmada_por» quién lo aprobó")
            r["nota"] = f"plazo movido de {d_m(r['plazo'])} a {d_m(fecha(x['plazo']))}" if r["plazo"] else "se fijó el plazo"
            r["plazo"] = fecha(x["plazo"])
        else:
            E.append(f"{n}: indica «estado» (cumplida o anulada) o un «plazo» nuevo")
    nums = [int(m[0]) for x in reg if (m := re.findall(r"\d+", x["id"]))]
    pref = re.sub(r"\d+$", "", reg[-1]["id"]) if reg else "D-"
    sig = max(nums, default=0)
    ancho = max((len(m[0]) for x in reg if (m := re.findall(r"\d+", x["id"]))), default=2)
    for x in cfg.get("decisiones_nuevas", []):
        n = f"nueva «{x['decision']}»"
        f = F.hecho(n, {**x, "texto": x["decision"]})
        F.confirma(f"Se decidió: {x['decision']}", x)
        if (m := PROPUESTA.search(normal(F.contexto(x)))) and not x.get("confirmada_por"):
            E.append(f"{n}: el documento suena a propuesta, no a decisión tomada («{m[0]}»). Si se decidió, di en «confirmada_por» quién lo confirma")
        if x.get("responsable") and normal(x["responsable"]).split()[0] not in normal(x.get("cita")) and len(str(x.get("responsable_segun") or "").split()) < 3:
            E.append(f"{n}: la cita no nombra a {x['responsable']}; déjalo vacío o explica en «responsable_segun» cómo lo sabes")
        if x.get("plazo") and not fecha_citada(x["plazo"], x["cita"], x.get("dicho_el") or x["fecha"]):
            E.append(f"{n}: el plazo {x['plazo']} no sale de la cita; si no se dijo, déjalo vacío")
        if any(normal(r["decision"]) == normal(x["decision"]) for r in reg):
            E.append(f"{n}: ya está en el registro")
            continue
        sig += 1
        ident = pref + str(sig).zfill(ancho)
        reg.append({"id": ident, "decision": x["decision"], "fecha": fecha(x["fecha"]), "responsable": x.get("responsable", ""), "plazo": fecha(x.get("plazo")), "estado": "Abierta", "nota": "nueva esta semana"})
        tocadas[ident] = f"{f}: «{x['cita']}»"
    for a, f in F.sin_cubrir():
        avisos.append(f"suena a compromiso y no está recogido. {a}: «{f[:160]}»")
    for e in E:
        print("ERROR:", e)
    for a in avisos:
        print("AVISO:", a)
    for x in F.a_ojo:
        print("COMPROBAR A OJO:", x)
    F.muestra_lecturas()
    if E:
        print(f"{len(E)} error(es). No guardé el resumen.")
        return 2
    D = Doc(f"Resumen semanal: {cfg['area']}", f"{d_m(fecha(cfg['desde']))} al {d_m(hoy)} · Para {cfg['para']} · Borrador")
    D.h("Lo más importante")
    D.lista(pts, True)
    if dec:
        D.h("Decisiones que se necesitan")
        for d, f, lim in dec:
            D.p(f"Decide {d['decide']}" + (f", antes del {lim:%d-%m}" if lim else "") + f". {d['contexto']}", f, d["tema"] + ".")
            D.lista([f"{o['nombre']}: a favor, {o.get('a_favor') or '—'}; en contra, {o.get('en_contra') or '—'}" + (" (supuesto)" if o.get("supuesto") else "") for o in d["opciones"]])
            D.p(f"{d['recomendacion']}. {d['por_que']} Si no se decide: {d['si_no_se_decide']}", negrita="Recomendación:")
    D.h("Indicadores")
    D.tabla(["Indicador", "Real", "Meta", "Semana anterior", "Nota"], [[x["indicador"], cifra(x["real"], x["unidad"]), cifra(x["meta"], x["unidad"]), cifra(x.get("anterior"), x["unidad"]), "; ".join(x["notas"])] for x in ind], (4.4, 3, 3, 3, 4.2), lambda i, j: ind[i]["color"] if j == 1 else None)
    D.p("Verde: cumple la meta. Amarillo: cerca. Rojo: lejos. Gris: falta el dato o no es de esta semana." + "".join(f" {k}: {v}." for k, v in cfg.get("rojos_explicados", {}).items()))
    if rie:
        D.h("Riesgos")
        D.lista(rie)
    venc = [x for x in reg if situa(x, hoy).startswith("vencida")]
    if venc:
        D.h("Compromisos vencidos")
        D.lista([f"{x['id']} {x['decision']}, {x['responsable'] or 'sin responsable'}: {situa(x, hoy)}" for x in venc])
    if cfg.get("preguntas"):
        D.h("Preguntas para el equipo")
        D.lista(cfg["preguntas"])
    D.fuentes()
    D.guarda(salida)
    sal = Path(salida).with_name(f"registro-decisiones-{hoy:%Y-%m-%d}.xlsx")
    L = Libro(sal)
    h = L.hoja("Decisiones", "Registro de decisiones", f"Al {d_m(hoy)}. Ninguna fila se borra: se cierran como cumplida o anulada.", (10, 54, 13, 22, 13, 13, 24, 36, 60))
    L.fila(h, 3, ["Código", "Decisión", "Fecha", "Responsable", "Plazo", "Estado", "Situación", "Qué cambió", "Fuente del cambio"], "cab")
    for i, x in enumerate(reg):
        s = situa(x, hoy)
        L.fila(h, 4 + i, [x["id"], x["decision"], x["fecha"], x["responsable"] or "Por confirmar", x["plazo"] or "Por confirmar", x["estado"], s, x.get("nota") or ("se cerró esta semana" if x["id"] in tocadas and normal(x["estado"]) in CERRADA else ""), tocadas.get(x["id"], "")],
               ["texto", "texto", "fecha", "texto" if x["responsable"] else "ojo", "fecha" if x["plazo"] else "ojo", "texto", "mal" if s.startswith("vencida") else "ojo" if s == "sin plazo" or s.startswith("vence") else "bien" if s in CERRADA else "texto", "texto", "texto"])
    h.freeze_panes(4, 2)
    h.autofilter(3, 0, 3 + len(reg), 8)
    L.cierra()
    print(f"Registro actualizado: {sal}")
    print(f"{len(reg)} decisiones en el registro; {len(venc)} vencidas.")


def _numeros(t):
    return [str(n) for n in numeros_en(t)]


def principal():
    a = sys.argv[1:]
    if len(a) == 3 and a[0] == "extraer":
        return extraer(a[1], a[2])
    if len(a) == 2 and a[0] == "calcular":
        return calcular(a[1])
    if len(a) == 4 and a[0] == "resumen":
        return resumen(*a[1:])
    print(__doc__)
    return 1


if __name__ == "__main__":
    corre(principal)
