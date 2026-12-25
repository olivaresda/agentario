"""Prepara una reunión con un cliente y su seguimiento, sin afirmar nada que no esté en los documentos.

  python reunion.py extraer carpeta_documentos trabajo
  python reunion.py antes   trabajo ficha.json minuta.docx
  python reunion.py despues trabajo seguimiento.json acta.docx
"""
import re
import sys
from pathlib import Path

from documentos import numeros_en
from fuentes import PROPUESTA, Fuentes, extraer, fecha_citada
from planillas import Problema, corre, fecha, lee_config, normal
from textos import DIAS, coincide, datos, dias_de_semana
from word import Doc

d_m = lambda f: f"{f:%d-%m-%Y}"


def cierra(F, avisos):
    for e in F.errores:
        print("ERROR:", e)
    for a in avisos:
        print("AVISO:", a)
    for x in F.a_ojo:
        print("COMPROBAR A OJO:", x)
    F.muestra_lecturas()
    if F.errores:
        print(f"{len(F.errores)} error(es). No guardé el documento.")
    return bool(F.errores)


def antes(trabajo, ruta, salida):
    c, F, avisos = lee_config(ruta), Fuentes(trabajo), []
    hoy, vieja = fecha(c["hoy"]), int(c.get("dias_dato_viejo", 90))
    r = c["reunion"]

    def hechos(clave):
        for i, h in enumerate(c.get(clave, []), 1):
            f = F.hecho(f"{clave} {i}", h)
            fh = fecha(h.get("fecha"))
            if not fh:
                F.errores.append(f"{clave} {i}: falta «fecha», la del documento")
            elif fh > hoy:
                F.errores.append(f"{clave} {i}: la fecha {d_m(fh)} es posterior a hoy")
            viejo = fh and (hoy - fh).days > vieja
            if viejo:
                avisos.append(f"dato antiguo, de {d_m(fh)}: «{h['texto']}». Confírmalo en la reunión.")
            yield h["texto"] + (f" (dato de {fh:%m-%Y}, confirmar)" if viejo else "") + (" [SOLO INTERNO]" if h.get("interno") else ""), f

    situacion, pidio, oport = (list(hechos(k)) for k in ("situacion", "pidio", "oportunidades"))
    temas = []
    for t in c.get("temas", []):
        n = f"tema «{t['texto']}»"
        lugar = F.cita(n, t)
        if t.get("de") not in ("nosotros", "cliente"):
            F.errores.append(f"{n}: indica en «de» quién lo debe, nosotros o cliente")
        if t.get("cerrado"):
            F.cita(n + ", cierre", t["cerrado"])
            F.confirma(f"Está resuelto: {t['texto']}", t["cerrado"])
            continue
        lim = fecha(t.get("fecha_limite"))
        if lim and not fecha_citada(lim, t.get("cita", ""), t.get("dicho_el") or hoy):
            F.errores.append(f"{n}: la fecha {d_m(lim)} no sale de la cita. Si dice «el viernes», indica en «dicho_el» la fecha del documento; si no dice fecha, déjala vacía")
        dias = (hoy - lim).days if lim else None
        temas.append((t, lugar, lim, dias))
    temas.sort(key=lambda x: (x[0]["de"] != "nosotros", -(x[3] if x[3] is not None else -999)))
    contra = []
    for x in c.get("contradicciones", []):
        contra.append((x["texto"], f"{F.cita(x['texto'], x['a'])}; {F.cita(x['texto'], x['b'])}"))
        if not x.get("preguntar"):
            F.errores.append(f"contradicción «{x['texto']}»: indica en «preguntar» cómo resolverla")
    preg = c.get("preguntas", [])
    if not 3 <= len(preg) <= 5:
        F.errores.append(f"hay {len(preg)} preguntas; deben ser entre 3 y 5")
    if not r.get("objetivo"):
        F.errores.append("falta «objetivo»: qué debería quedar resuelto al terminar la reunión")
    sueltas = [f"{a}: «{f[:160]}»" for a, f in F.sin_cubrir()]
    sin_usar = [a for a in F.docs if a not in F.usadas and a not in c.get("no_usadas", {})]
    if sin_usar:
        avisos.append(f"no citaste {', '.join(sin_usar)}. Si no aporta, anótalo en «no_usadas» con el motivo.")
    if sueltas:
        avisos.append("frases que suenan a compromiso y no están en la ficha:\n    " + "\n    ".join(sueltas))
    if cierra(F, avisos):
        return 2
    D = Doc(f"Reunión con {c['cliente']}", f"{r['fecha']} {r.get('hora', '')} · Uso interno: no reenviar al cliente")
    D.p(f"Objetivo: {r['objetivo']}")
    if r.get("asistentes"):
        D.p("Asisten: " + "; ".join(f"{a['nombre']} ({a.get('rol') or 'cargo por confirmar'})" for a in r["asistentes"]))
    for tit, xs in (("Situación actual", situacion), ("Lo que pidió la última vez", pidio)):
        if xs:
            D.h(tit)
            D.lista(xs)
    if temas:
        D.h("Temas abiertos")
        est = lambda dias: "sin fecha" if dias is None else f"vencido hace {dias} día{'s' if dias != 1 else ''}" if dias > 0 else "vence hoy" if dias == 0 else f"faltan {-dias} día{'s' if dias != -1 else ''}"
        D.tabla(["Tema", "Lo debe", "Fecha", "Estado", "Fuente"], [[t["texto"], "Nosotros" if t["de"] == "nosotros" else "El cliente", d_m(l) if l else "—", est(n), D.num(f)] for t, f, l, n in temas], (8, 2.2, 2.4, 3.5, 1.5),
                lambda i, j: ("rojo" if (temas[i][3] or 0) > 0 else "gris" if temas[i][3] is None else None) if j == 3 else None)
    if contra:
        D.h("No calza: aclarar")
        D.lista([(f"{t}. Preguntar: {x['preguntar']}", f) for (t, f), x in zip(contra, c["contradicciones"])])
    if oport:
        D.h("Oportunidades")
        D.lista(oport)
    D.h("Preguntas para la reunión")
    D.lista([p["texto"] + (f" ({p['porque']})" if p.get("porque") else "") for p in preg], True)
    if c.get("no_sabemos"):
        D.h("Lo que no sabemos")
        D.lista(c["no_sabemos"])
    D.fuentes()
    D.guarda(salida)
    venc = [t for t in temas if (t[3] or 0) > 0]
    print(f"{len(temas)} temas abiertos; vencidos: {len(venc)} (de nosotros: {sum(t[0]['de'] == 'nosotros' for t in venc)}).")


def despues(trabajo, ruta, salida):
    c, F, avisos = lee_config(ruta), Fuentes(trabajo), []
    dia, notas = c["fecha"], c["notas"]
    if notas not in F.docs:
        raise Problema(f"no encuentro las notas «{notas}» en fuentes.json; corre «extraer» de nuevo con las notas en la carpeta")
    asistentes = [normal(a) for a in c["asistentes"]]
    acuerdos, confirmar = [], c.get("por_confirmar", [])
    for a in c["acuerdos"]:
        n = f"acuerdo «{a['que']}»"
        a.setdefault("archivo", notas)
        lugar = F.hecho(n, {**a, "texto": a["que"]})
        if a.get("lado") not in ("nosotros", "cliente"):
            F.errores.append(f"{n}: indica en «lado» quién lo hará, nosotros o cliente")
        if a.get("quien"):
            nombre = normal(a["quien"]).split()[0]
            if nombre not in normal(a.get("cita")) and not (a.get("quien_segun") and nombre in " ".join(asistentes)):
                F.errores.append(f"{n}: la cita no nombra a {a['quien']}. Si las notas no dicen quién, deja «quien» vacío; si lo sabes por otra vía, anótala en «quien_segun»")
        if a.get("fecha"):
            if not fecha_citada(a["fecha"], a.get("cita", ""), dia):
                F.errores.append(f"{n}: la fecha {a['fecha']} no sale de la cita. Si no se dijo, déjala vacía")
        acuerdos.append((a, lugar))
    dec = [(h["texto"], F.hecho(f"decisión «{h['texto']}»", {"archivo": notas, **h})) for h in c.get("decisiones", [])]
    for h in c.get("decisiones", []):
        r = {"archivo": notas, **h}
        if (m := PROPUESTA.search(normal(F.contexto(r)))) and not h.get("confirmada_por"):
            F.errores.append(f"decisión «{h['texto']}»: las notas suenan a propuesta o pregunta («{m[0]}»). Pásala a «propuestas», o di en «confirmada_por» quién la confirmó")
        F.confirma(h["texto"], r)
    props = [(h["texto"], F.hecho(f"propuesta «{h['texto']}»", {"archivo": notas, **h})) for h in c.get("propuestas", [])]
    internos = c.get("internos", [])
    for h in internos:
        F.cita(f"interno «{h['texto']}»", {"archivo": notas, **h})
    desc = {normal(k) for k in c.get("descartadas", {})}
    for a, f in F.sin_cubrir({notas}):
        if normal(f) not in desc:
            F.errores.append(f"las notas dicen «{f}» y no está en ninguna parte. Agrégalo o ponlo en «descartadas» con el motivo")

    # el correo: solo lo acordado, con sus fechas, y nada interno
    m = c["correo"]
    t = m["texto"]
    base = [("fecha", (x := fecha(dia)).day, x.month, str(x.year))]
    for a, _ in acuerdos:
        base += [x for x, _ in datos(a["que"] + ". " + a["cita"])]
        if a.get("fecha"):
            f = fecha(a["fecha"])
            base.append(("fecha", f.day, f.month, str(f.year)))
    respaldo = c.get("decisiones", []) + c.get("propuestas", [])
    for h in m.get("fuentes", []):
        F.cita("correo", h)
    citas = " ".join([f"{a['que']}. {a['cita']}" for a, _ in acuerdos] + [f"{h['texto']}. {h['cita']}" for h in respaldo] + [h["cita"] for h in m.get("fuentes", [])])
    base += [x for x, _ in datos(citas)] + [x for x, _ in datos(str(m.get("firma", "")))]
    for x, o in datos(t):
        if x[0] != "cantidad" and not any(coincide(x, y) for y in base):
            F.errores.append(f"correo: «{o}» no está en los acuerdos, decisiones ni propuestas. Si viene de otro documento, cítalo en «fuentes» del correo")
        elif x[0] == "cantidad" and x[1].isdigit() and not any(int(x[1]) == n for n in numeros_en(citas)) and not any(y[0] in ("cantidad", "plazo") and y[1] == x[1] for y in base):
            F.errores.append(f"correo: la cantidad «{o}» no está en los acuerdos, decisiones ni propuestas")
    for s in re.findall(r"\b(?:proxima semana|semana que viene|fin de ano|fin de mes|proximos dias|manana|(?:" + "|".join(DIAS) + r")(?! \d))\b", normal(t)):
        if s in DIAS and any(DIAS[fecha(a["fecha"]).weekday()] == s for a, _ in acuerdos if a.get("fecha")):
            continue
        F.errores.append(f"correo: «{s.replace('manana', 'mañana').replace(' ano', ' año')}» es un plazo sin fecha. Escribe la fecha acordada o di que falta definirla")
    F.errores += [f"correo: {e.split('  ', 1)[1]}" for e in dias_de_semana(t, [x for x in base if x[0] == "fecha"])]
    acta = ". ".join([a["que"] for a, _ in acuerdos] + [x for x, _ in dec + props] + list(confirmar))
    for donde, txt in (("correo", f"{m['asunto']}. {t}"), ("acta", acta)):
        for h in internos:
            for p in h.get("palabras", []):
                if normal(p) in normal(txt):
                    F.errores.append(f"{donde}: menciona «{p}», que es interno ({h['texto']})")
            for x, o in datos(h["cita"]):
                n = numeros_en(o) if x[0] in ("monto", "porcentaje") else set()
                if n & numeros_en(txt):
                    F.errores.append(f"{donde}: menciona «{o}», que es interno ({h['texto']})")
    for a, _ in acuerdos:
        if a.get("fecha"):
            f = fecha(a["fecha"])
            if not any(x[0] == "fecha" and x[1:3] == (f.day, f.month) for x, _ in datos(t)):
                avisos.append(f"el correo no menciona el {d_m(f)} de «{a['que']}».")
    if cierra(F, avisos):
        return 2
    D = Doc(f"Acta: reunión con {c['cliente']}", f"{dia} · Asistieron: {', '.join(c['asistentes'])}")
    if dec:
        D.h("Decisiones")
        D.lista([x for x, _ in dec])
    D.h("Próximos pasos")
    orden = sorted(acuerdos, key=lambda x: fecha(x[0].get("fecha")) or fecha("31-12-2999"))
    D.tabla(["Qué", "Quién", "De parte de", "Para cuándo"], [[a["que"], a.get("quien") or "Por confirmar", c.get("empresa", "Nosotros") if a["lado"] == "nosotros" else c["cliente"], d_m(fecha(a["fecha"])) if a.get("fecha") else "Por confirmar"] for a, _ in orden], (7.6, 3.4, 4, 2.6),
            lambda i, j: "amarillo" if j in (1, 3) and not orden[i][0].get("quien" if j == 1 else "fecha") else None)
    if props:
        D.h("Propuesto, sin acuerdo todavía")
        D.lista([x for x, _ in props])
    if confirmar:
        D.h("Falta confirmar")
        D.lista(confirmar)
    if internos:
        print("RELEE el correo y el acta: el programa reconoce las palabras y cifras internas, no la misma idea dicha de otra forma.")
        print("Quedó fuera del acta y del correo, por ser interno: " + "; ".join(h["texto"] for h in internos))
    D.guarda(salida)
    sal = Path(salida).with_name(Path(salida).stem + "-correo.txt")
    sal.write_text(f"Para: {m.get('para', '')}\nAsunto: {m['asunto']}\n\n{t}\n\n{m.get('firma', '')}\n", encoding="utf-8")
    print(f"Correo en borrador: {sal}")
    print(f"{len(acuerdos)} acuerdos; {sum(not a.get('quien') for a, _ in acuerdos)} sin responsable y {sum(not a.get('fecha') for a, _ in acuerdos)} sin fecha.")


def principal():
    a = sys.argv[1:]
    if len(a) == 3 and a[0] == "extraer":
        return extraer(a[1], a[2])
    if len(a) == 4 and a[0] in ("antes", "despues"):
        return (antes if a[0] == "antes" else despues)(*a[1:])
    print(__doc__)
    return 1


if __name__ == "__main__":
    corre(principal)
