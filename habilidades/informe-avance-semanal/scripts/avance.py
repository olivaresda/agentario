"""Calcula el semáforo de cada hito con reglas fijas y lo contrasta con lo que dicen correos y notas.

  python avance.py extraer carpeta_documentos trabajo
  python avance.py calcular config.json
  python avance.py informe trabajo config.json informe.docx
"""
import re
import sys
from pathlib import Path

from fuentes import Fuentes, cifras_ajenas, extraer, fecha_citada
from planillas import Libro, Problema, corre, fecha, lee_config, normal, tabla
from textos import coincide, datos
from word import Doc

ORDEN = {"rojo": 0, "amarillo": 1, "verde": 2, "terminado": 3}
COLUMNAS = ("id", "hito", "responsable", "inicio", "base", "actual", "avance", "estado", "depende", "actualizado")
d_m = lambda f: f"{f:%d-%m-%y}" if f else "—"
CALMA = re.compile(r"\b(sin problemas|bajo control|controlad[oa]s?|vamos bien|va bien|sin riesgos?|segun lo planificado|al dia|sin novedad|todo en orden|cero hitos en rojo|ningun hito en rojo)\b")


def lee_plan(c):
    fs, av = tabla(c["archivo"], {k: c.get(k) for k in COLUMNAS}, c.get("hoja"), numericas=("avance",), fechas=("inicio", "base", "actual", "actualizado"))
    plan = {}
    for f in fs:
        if not f["id"]:
            raise Problema(f"{f['_archivo']}, fila {f['_fila']}: falta el código del hito")
        if f["id"] in plan:
            raise Problema(f"{f['_archivo']}: el hito {f['id']} está repetido")
        if not f["base"]:
            raise Problema(f"{f['_archivo']}, fila {f['_fila']}: falta la fecha comprometida original")
        f["actual"] = f.get("actual") or f["base"]
        a = f.get("avance")
        f["avance"] = None if a is None else a * 100 if 0 < a <= 1 and c.get("avance_en") == "fraccion" else a
        plan[f["id"]] = f
    return plan, av


def calcula(cfg):
    hoy, R = fecha(cfg["hoy"]), {"dias_rojo": 5, "dias_sin_noticia": 7, "puntos_atraso": 20, **cfg.get("reglas", {})}
    plan, avisos = lee_plan(cfg["plan"])
    antes = lee_plan(cfg["plan_anterior"])[0] if cfg.get("plan_anterior") else {}
    if not antes:
        avisos.append("no hay plan de la semana anterior: no puedo decir qué fechas se movieron.")
    dichos = {}
    for h in cfg.get("hechos", []):
        dichos.setdefault(h["hito"], []).append(h)
        if h["hito"] not in plan and h["hito"] not in antes:
            raise Problema(f"un hecho habla del hito {h['hito']}, que no está en el plan")
    aprobada = cfg.get("base_aprobada", {})
    for x in plan.values():
        rojo, ama, nota = [], [], []
        v = antes.get(x["id"])
        listo = (x["avance"] or 0) >= 100
        if v and v["base"] != x["base"]:
            nota.append(f"la planilla cambió la fecha original, de {d_m(v['base'])} a {d_m(x['base'])}. " + (f"Lo aprobó: {aprobada[x['id']]}" if aprobada.get(x["id"]) else "Nadie consta aprobándolo: se mide contra la anterior"))
            if not aprobada.get(x["id"]):
                x["base"] = v["base"]
        atraso = (x["actual"] - x["base"]).days
        contra = [h for h in dichos.get(x["id"], []) if h.get("tipo") == "contradice"]
        if listo and contra:
            rojo.append("figura terminado, pero " + contra[0]["texto"][0].lower() + contra[0]["texto"][1:])
        elif not listo:
            if x["actual"] < hoy:
                rojo.append(f"debía estar el {d_m(x['actual'])} y sigue abierto")
            if atraso > R["dias_rojo"]:
                rojo.append(f"termina {atraso} días después de lo comprometido")
            elif atraso > 0:
                ama.append(f"termina {atraso} día{'s' if atraso > 1 else ''} después de lo comprometido")
            for h in dichos.get(x["id"], []):
                f = fecha(h.get("dice_fecha"))
                if f and f != x["actual"]:
                    (rojo if (f - x["base"]).days > R["dias_rojo"] else ama).append(f"el plan dice {d_m(x['actual'])}, pero la información de la semana dice {d_m(f)}: {h['texto']}")
                    x["dicha"] = f
            if contra and not any(h.get("dice_fecha") for h in contra):
                ama.append(contra[0]["texto"])
            for h in dichos.get(x["id"], []):
                if h.get("tipo") == "bloqueo":
                    rojo.append("bloqueado: " + h["texto"])
            if x.get("actualizado") and (hoy - x["actualizado"]).days > R["dias_sin_noticia"]:
                ama.append(f"sin noticias desde el {d_m(x['actualizado'])}")
            if x.get("inicio") and x["avance"] is not None and x["inicio"] < hoy < x["actual"]:
                esp = (hoy - x["inicio"]).days * 100 / max((x["actual"] - x["inicio"]).days, 1)
                if esp - float(x["avance"]) > R["puntos_atraso"]:
                    ama.append(f"lleva {x['avance']:.0f}% y por tiempo debería ir cerca de {esp:.0f}%")
        if v:
            if v["actual"] != x["actual"]:
                nota.append(f"la fecha se movió de {d_m(v['actual'])} a {d_m(x['actual'])} esta semana")
            if x["avance"] is not None and v["avance"] is not None and x["avance"] < v["avance"]:
                nota.append(f"el avance bajó de {v['avance']:.0f}% a {x['avance']:.0f}%")
        elif antes:
            nota.append("es nuevo esta semana")
        x.update(rojo=rojo, ama=ama, nota=nota, listo=listo, color="rojo" if rojo else "terminado" if listo else "amarillo" if ama else "verde")
    # lo que depende de algo atrasado también está en riesgo
    for _ in plan:
        for x in plan.values():
            for d in [p.strip() for p in str(x.get("depende") or "").replace(";", ",").split(",") if p.strip()]:
                if d not in plan:
                    raise Problema(f"{x['id']} depende de {d}, que no está en el plan")
                p = plan[d]
                ini = x.get("inicio") or x["actual"]
                m = f"depende de {d}, que " + (f"termina el {d_m(p['actual'])}, después de que este empieza" if p["actual"] > ini else "está en rojo")
                if not x["listo"] and x["color"] != "rojo" and not p["listo"] and (p["actual"] > ini or p["color"] == "rojo") and not any(f"depende de {d}," in a for a in x["ama"]):
                    x["ama"].append(m)
                    x["color"] = "amarillo"
    for x in plan.values():
        rep = normal(x.get("estado"))
        rep = next((k for k in ORDEN if k in rep), "")
        x["reportado"] = rep
        if rep and rep != "terminado" and ORDEN[rep] > ORDEN[x["color"]]:
            x["nota"].insert(0, f"se reportó {rep} y por las reglas está {x['color']}")
    for k in antes:
        if k not in plan:
            avisos.append(f"el hito {k} ({antes[k]['hito']}) estaba la semana pasada y ya no aparece. Pregunta por qué.")
    return hoy, R, plan, avisos


def muestra(plan, avisos):
    for x in sorted(plan.values(), key=lambda x: (ORDEN[x["color"]], x["actual"])):
        print(f"  {x['color'].upper()} {x['id']} {x['hito']} ({x['responsable'] or 'SIN RESPONSABLE'}), {d_m(x['actual'])}, {'—' if x['avance'] is None else format(x['avance'], '.0f') + '%'}. " + "; ".join(x["rojo"] + x["ama"]))
        for n in x["nota"]:
            print("      ·", n)
    n = {k: sum(x["color"] == k for x in plan.values()) for k in ORDEN}
    print("Resumen: " + ", ".join(f"{v} {k}" for k, v in n.items()))
    for a in avisos:
        print("AVISO:", a)


def calcular(ruta):
    _, _, plan, avisos = calcula(lee_config(ruta))
    muestra(plan, avisos)


def informe(trabajo, ruta, salida):
    cfg, F = lee_config(ruta), Fuentes(trabajo)
    hoy, R, plan, avisos = calcula(cfg)
    lug = {}
    for h in cfg.get("hechos", []):
        lug.setdefault(h["hito"], []).append(F.hecho(f"{h['hito']}: «{h['texto']}»", h))
        if h.get("dice_fecha") and not fecha_citada(h["dice_fecha"], h.get("cita", ""), h.get("dicho_el") or hoy):
            F.errores.append(f"{h['hito']}: la fecha {h['dice_fecha']} no sale de la cita; si es relativa, indica «dicho_el»")
    esc, sin = {e["hito"]: e for e in cfg.get("escalar", [])}, cfg.get("sin_escalar", {})
    for x in plan.values():
        if x["color"] == "rojo" and x["id"] not in esc and x["id"] not in sin:
            F.errores.append(f"{x['id']} está en rojo: ponlo en «escalar» o explica en «sin_escalar» por qué no")
    for k, m in sin.items():
        if len(str(m).split()) < 4:
            F.errores.append(f"sin_escalar {k}: explica el motivo; el informe lo muestra")
    for k, e in esc.items():
        if k not in plan:
            F.errores.append(f"escalas {k}, que no está en el plan")
        for campo in ("a_quien", "que_se_pide", "antes_de"):
            if not e.get(campo):
                F.errores.append(f"escalar {k}: falta «{campo}»")
        if e.get("antes_de") and fecha(e["antes_de"]) < hoy:
            F.errores.append(f"escalar {k}: «antes_de» ya pasó")
    for i, d in enumerate(cfg.get("decisiones", []), 1):
        F.hecho(f"decisión pendiente {i}", d)
    preg = cfg.get("preguntas", [])
    for x in plan.values():
        if x["nota"] and x["nota"][0].startswith("se reportó") and not any(p["hito"] == x["id"] for p in preg) and x["id"] not in esc:
            avisos.append(f"{x['id']} se reportó mejor de lo que está y no hay pregunta para {x['responsable'] or 'el equipo'}.")
    # el resumen solo puede usar cifras y fechas del plan o de los hechos
    vals = [len(plan)] + [sum(x["color"] == k for x in plan.values()) for k in ORDEN] + [v for x in plan.values() for v in (x["avance"], abs((x["actual"] - x["base"]).days), abs((hoy - x["actual"]).days))]
    fechas = [("fecha", f.day, f.month, str(f.year)) for x in plan.values() for f in (x["base"], x["actual"], x.get("inicio"), x.get("actualizado")) if f] + [("fecha", hoy.day, hoy.month, str(hoy.year))]
    base = fechas + [y for h in cfg.get("hechos", []) + cfg.get("decisiones", []) for y, _ in datos(h["texto"])] + [("fecha", (f := fecha(e["antes_de"])).day, f.month, str(f.year)) for e in esc.values() if e.get("antes_de")]
    t = cfg["resumen"]
    for y, o in datos(t):
        if y[0] in ("fecha", "monto") and not any(coincide(y, z) for z in base):
            F.errores.append(f"resumen: «{o}» no está en el plan ni en los hechos")
    for y, o in datos(t):
        if y[0] == "porcentaje" and cifras_ajenas(o.replace(".", ","), vals) and not any(coincide(y, z) for z in base):
            F.errores.append(f"resumen: «{o}» no está en el plan ni en los hechos")
    rojos = [x for x in plan.values() if x["color"] == "rojo"]
    if rojos and not any(x["id"].lower() in t.lower() or normal(x["hito"]) in normal(t) for x in rojos):
        F.errores.append("el resumen no menciona ningún hito en rojo")
    if rojos and (m := CALMA.search(normal(t))):
        F.errores.append(f"el resumen dice «{m[0]}» y hay {len(rojos)} hito(s) en rojo")
    if len(t.split()) > 70:
        F.errores.append(f"el resumen tiene {len(t.split())} palabras; máximo 70")
    sueltas = [f"{a}: «{f[:160]}»" for a, f in F.sin_cubrir()]
    if sueltas:
        avisos.append("frases que suenan a compromiso y no están en el informe:\n    " + "\n    ".join(sueltas))
    fs = [f"{a}: «{f[:160]}»" for a, f in F.fechas_sin_cubrir() if not any(f[:160] in s for s in sueltas)]
    if fs:
        avisos.append("frases con fechas que ningún hecho recoge. ¿Cambian algún hito?\n    " + "\n    ".join(fs))
    for e in F.errores:
        print("ERROR:", e)
    muestra(plan, avisos)
    for x in F.a_ojo:
        print("COMPROBAR A OJO:", x)
    if F.errores:
        print(f"{len(F.errores)} error(es). No guardé el informe.")
        return 2
    D = Doc(f"Avance semanal: {cfg['proyecto']}", f"Al {hoy:%d-%m-%Y}. Semáforo: rojo, vencido, bloqueado o más de {R['dias_rojo']} días tarde; amarillo, en riesgo; verde, según plan.")
    D.p(t)
    xs = sorted(plan.values(), key=lambda x: (ORDEN[x["color"]], x["actual"]))
    D.h("Hitos")
    D.tabla(["Estado", "Hito", "Responsable", "Avance", "Fecha", "Original", "Por qué"],
            [[x["color"].capitalize(), f"{x['id']} {x['hito']}", x["responsable"] or "Sin responsable", "—" if x["avance"] is None else f"{x['avance']:.0f}%", d_m(x["actual"]) + (f" (dicen {d_m(x['dicha'])})" if x.get("dicha") else ""), d_m(x["base"]), "; ".join((x["rojo"] + x["ama"])[:3]) or ("Terminado" if x["listo"] else "Según plan")] for x in xs],
            (1.8, 3.6, 2.2, 1.5, 1.9, 1.7, 5.3), lambda i, j: {"terminado": "gris"}.get(xs[i]["color"], xs[i]["color"]) if j == 0 else None)
    mov = [f"{x['id']} {x['hito']}: {n}" for x in xs for n in x["nota"] if not n.startswith("se reportó")] + [a for a in avisos if a.startswith(("el hito ", "no hay plan"))] + [f"{h['hito']}: {h['texto']}" for h in cfg.get("hechos", []) if h["hito"] not in plan]
    if mov:
        D.h("Qué cambió en el plan")
        D.lista(mov)
    if esc:
        D.h("Escalar ahora")
        D.lista([f"{k} {plan[k]['hito']}: {e['que_se_pide']}. A {e['a_quien']}, antes del {fecha(e['antes_de']):%d-%m}." for k, e in esc.items()])
    if sin:
        D.h("En rojo, sin escalar")
        D.lista([f"{k} {plan[k]['hito']}: {m}" for k, m in sin.items() if k in plan])
    if cfg.get("decisiones"):
        D.h("Decisiones pendientes")
        D.lista([d["texto"] for d in cfg["decisiones"]])
    if preg:
        D.h("Preguntas al equipo")
        D.lista([f"{p['a']}, {p['hito']}: {p['texto']}" for p in preg])
    D.guarda(salida)
    L = Libro(Path(salida).with_suffix(".xlsx"))
    h = L.hoja("Hitos", f"Avance: {cfg['proyecto']}", f"Al {hoy:%d-%m-%Y}. El semáforo sale de las reglas, no de lo reportado.", (9, 30, 20, 12, 12, 13, 13, 10, 50, 50, 40))
    L.fila(h, 3, ["Código", "Hito", "Responsable", "Calculado", "Reportado", "Fecha original", "Fecha actual", "Avance %", "Por qué", "Qué cambió o no calza", "Fuentes"], "cab")
    for i, x in enumerate(xs):
        L.fila(h, 4 + i, [x["id"], x["hito"], x["responsable"], x["color"], x["reportado"], x["base"], x["actual"], x["avance"], "; ".join(x["rojo"] + x["ama"]), "; ".join(x["nota"]), "; ".join(dict.fromkeys([f"{x['_archivo']}, fila {x['_fila']}"] + lug.get(x["id"], [])))],
               ["texto", "texto", "texto", {"rojo": "mal", "amarillo": "ojo", "verde": "bien"}.get(x["color"], "texto"), "texto", "fecha", "fecha", "num", "texto", "ojo" if x["nota"] else "texto", "texto"])
    h.freeze_panes(4, 2)
    h.autofilter(3, 0, 3 + len(xs), 10)
    h = L.hoja("Hechos y citas", "De dónde sale cada afirmación", "", (10, 50, 70, 45))
    L.fila(h, 3, ["Código", "Hecho", "Cita textual", "Fuente"], "cab")
    hs = [(x["hito"], x) for x in cfg.get("hechos", [])] + [("Decisión", x) for x in cfg.get("decisiones", [])]
    for i, (k, x) in enumerate(hs):
        L.fila(h, 4 + i, [k, x["texto"], x["cita"], F.cita(k, x)])
    h = L.hoja("Acciones", "Qué escalar y qué preguntar", "", (14, 10, 60, 24, 14))
    L.fila(h, 3, ["Tipo", "Código", "Qué", "A quién", "Antes de"], "cab")
    ac = [["Escalar", k, e["que_se_pide"], e["a_quien"], fecha(e["antes_de"])] for k, e in esc.items()] + [["Pregunta", p["hito"], p["texto"], p["a"], None] for p in preg]
    for i, f in enumerate(ac):
        L.fila(h, 4 + i, f, ["texto", "texto", "texto", "texto", "fecha"])
    L.cierra()
    print(f"Detalle con fuentes: {Path(salida).with_suffix('.xlsx')}")


def principal():
    a = sys.argv[1:]
    if len(a) == 3 and a[0] == "extraer":
        return extraer(a[1], a[2])
    if len(a) == 2 and a[0] == "calcular":
        return calcular(a[1])
    if len(a) == 4 and a[0] == "informe":
        return informe(*a[1:])
    print(__doc__)
    return 1


if __name__ == "__main__":
    corre(principal)
