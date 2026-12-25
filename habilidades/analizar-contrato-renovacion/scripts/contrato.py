"""Revisa la ficha de un contrato antes de renovarlo: citas, temas ausentes, plazos y números.

  python contrato.py extraer  carpeta_trabajo contrato.pdf [anexo.docx ...]
  python contrato.py revisar  carpeta_trabajo ficha.json
  python contrato.py planilla carpeta_trabajo ficha.json salida.xlsx
"""
import calendar
import datetime as dt
import json
import re
import sys
from decimal import Decimal
from pathlib import Path

from documentos import SIN_TEXTO, comprime, numeros_en, paginas_de
from planillas import Libro, Problema, corre, fecha, lee_config, normal, pesos, redondea, tabla

D = lambda x: Decimal(str(x))
CERO = Decimal(0)
# tema: palabras que delatan que el contrato sí lo trata
TEMAS = {
    "alcance": r"objeto|servicio[s]? inclu|alcance", "precio": r"precio|tarifa|valor mensual|honorario", "reajuste": r"reajust|ipc|inflacion|indexa",
    "pago": r"factura|dias para pagar|forma de pago|plazo de pago|pagara", "duración": r"vigencia|duracion|plazo del contrato",
    "renovación": r"renov|prorrog", "término anticipado": r"termino anticipado|poner termino|terminar|rescindir|resciliar|desahucio",
    "niveles de servicio": r"nivel(?:es)? de servicio|sla|tiempo de respuesta|disponibilidad", "multas": r"multa|penalidad|penalizacion|clausula penal",
    "adicionales": r"adicional(?:es)?|excedente|sobre las incluid", "exclusividad": r"exclusiv|no competencia", "responsabilidad": r"responsabilidad|indemniz|perjuicio", "datos y confidencialidad": r"confidencial|datos personales|reserva de",
    "propiedad intelectual": r"propiedad intelectual|derechos de autor|licencia de uso", "cesión": r"ceder|cesion|subcontrat", "disputas": r"arbitra|tribunal|jurisdiccion|controversia",
}
DIA = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")
RIESGOS = {"alto": "mal", "medio": "ojo", "bajo": "texto"}
ACCIONES = ("aplicar", "renegociar", "aclarar", "abogado", "mantener")  # aplicar: ya está pactado y no se cumple


def extraer(trabajo, *archivos):
    trabajo = Path(trabajo)
    trabajo.mkdir(parents=True, exist_ok=True)
    pags = [{"archivo": Path(a).name, "lugar": l, "texto": t} for a in archivos for l, t in paginas_de(a)]
    (trabajo / "paginas.json").write_text(json.dumps(pags, ensure_ascii=False, indent=1), encoding="utf-8")
    vacias = [f"{p['archivo']}, {p['lugar']}" for p in pags if len(p["texto"].strip()) < SIN_TEXTO]
    print(f"{len(archivos)} archivo(s), {len(pags)} página(s) o tramos. Lee {trabajo / 'paginas.json'} completo.")
    if vacias:
        print("OJO: sin texto, míralas como imagen: " + "; ".join(vacias))


def suma_meses(d, n):
    k = d.year * 12 + d.month - 1 + n
    a, m = k // 12, k % 12 + 1
    return dt.date(a, m, min(d.day, calendar.monthrange(a, m)[1]))


def revisa(trabajo, ruta):
    f = lee_config(ruta)
    pags = {(p["archivo"], p["lugar"]): p["texto"] for p in json.loads((Path(trabajo) / "paginas.json").read_text(encoding="utf-8"))}
    if f.get("somos") not in ("proveedor", "cliente"):
        raise Problema("indica en «somos» si la persona es proveedor o cliente en este contrato")
    errores, a_ojo = [], []
    ids = [c["id"] for c in f["clausulas"]]
    if len(set(ids)) < len(ids):
        errores.append("hay cláusulas con el mismo id")

    def cita(nombre, c):
        lugar = (c.get("archivo"), c.get("lugar"))
        if lugar not in pags:
            errores.append(f"{nombre}: no existe {c.get('archivo')}, {c.get('lugar')}")
        elif len(pags[lugar].strip()) < SIN_TEXTO:
            a_ojo.append(f"{nombre}: {lugar[0]}, {lugar[1]}: «{c['cita']}»")
        elif not c.get("cita") or comprime(c["cita"]) not in comprime(pags[lugar]):
            otra = [f"{a}, {l}" for (a, l), t in pags.items() if c.get("cita") and comprime(c["cita"]) in comprime(t)]
            errores.append(f"{nombre}: la cita no aparece tal cual en {lugar[0]}, {lugar[1]}" + (f"; está en {'; '.join(otra)}" if otra else ""))

    for c in f["clausulas"]:
        n = f"{c['id']} ({c['tema']})"
        cita(n, c)
        if normal(c["tema"]) not in map(normal, TEMAS) and normal(c["tema"]) != "otro":
            errores.append(f"{n}: tema desconocido; usa {', '.join(TEMAS)} u otro")
        if c.get("reemplazada_por"):
            if c["reemplazada_por"] not in ids:
                errores.append(f"{n}: dice que la reemplaza {c['reemplazada_por']}, que no existe")
            continue
        if c.get("riesgo") not in RIESGOS:
            errores.append(f"{n}: el riesgo debe ser alto, medio o bajo")
        if c.get("accion") not in ACCIONES:
            errores.append(f"{n}: la acción debe ser {', '.join(ACCIONES)}")
        if c.get("accion") == "renegociar" and not (c.get("pedir") and c.get("argumento")):
            errores.append(f"{n}: si se renegocia, anota qué «pedir» y con qué «argumento»")
    vig = [c for c in f["clausulas"] if not c.get("reemplazada_por")]
    for t in {normal(c["tema"]) for c in vig} - {"otro"}:
        cs = [c for c in vig if normal(c["tema"]) == t]
        if len({c["archivo"] for c in cs}) > 1 and not any(c.get("conviven") for c in cs):
            errores.append(f"«{cs[0]['tema']}» rige en dos documentos a la vez ({', '.join(c['id'] + ' en ' + c['archivo'] for c in cs)}). Si uno cambia al otro, usa «reemplazada_por»; si rigen los dos, pon «conviven»: true")
    if sum(c.get("prioridad") is not None for c in vig + list(f.get("ausentes", {}).values())) > 5:
        errores.append("hay más de cinco prioridades; elige las que de verdad se van a pelear")
    cubiertos = {normal(c["tema"]) for c in f["clausulas"]}
    ausentes = {normal(k): v for k, v in f.get("ausentes", {}).items()}
    sin_texto = any(len(t.strip()) < SIN_TEXTO for t in pags.values())
    for t, pat in TEMAS.items():
        if normal(t) in cubiertos:
            continue
        donde = [f"{a}, {l}" for (a, l), x in pags.items() if re.search(rf"\b(?:{pat})", normal(x))]
        if normal(t) not in ausentes:
            errores.append(f"falta el tema «{t}»: agrégalo o anótalo en «ausentes»" + (f". Mira {'; '.join(donde[:4])}" if donde else ""))
        elif donde and not ausentes[normal(t)].get("revisado"):
            errores.append(f"dices que «{t}» no está, pero hay palabras de ese tema en {'; '.join(donde[:4])}. Léelo; si de verdad no lo trata, pon «revisado»: true")
    por = {c["id"]: c for c in f["clausulas"]}
    P, hoy, termino = [], fecha(f["hoy"]), fecha(f.get("termino"))
    if termino:
        P.append((termino, "Termina el contrato", f.get("termino_clausula")))
    else:
        errores.append("falta «termino». Si el contrato es indefinido, usa la próxima fecha en que se pueda negociar y dilo en «notas»")
    auto = f.get("renovacion_automatica")
    if termino and termino < hoy:
        if auto:
            t = termino
            while t < hoy:
                t = suma_meses(t, int(auto["meses"]))
            errores.append(f"el término {termino:%d-%m-%Y} ya pasó y el contrato se renueva solo: el período actual terminaría el {t:%d-%m-%Y}. Compruébalo y corrige «termino»")
        else:
            errores.append(f"el término {termino:%d-%m-%Y} ya pasó y no hay renovación automática. Pregunta si siguen trabajando sin contrato y consúltalo con un abogado; usa en «termino» la fecha en que se negocia")
    av = f.get("aviso_no_renovar")
    limite = None
    if av and termino:
        limite = suma_meses(termino, -int(av["meses"])) if av.get("meses") else termino - dt.timedelta(int(av["dias"]))
        P.append((limite, "Último día para avisar que no se renueva o que se quieren cambios", av.get("clausula")))
    if auto and termino:
        P.append((suma_meses(termino, int(auto["meses"])), "Nuevo término si se renueva sola", auto.get("clausula")))
    for x in f.get("otras_fechas", []):
        P.append((fecha(x["fecha"]), x["que"], x.get("clausula")))
    for _, que, c in P:
        if c not in por:
            errores.append(f"«{que}» no indica de qué cláusula sale")
        elif por[c].get("reemplazada_por"):
            errores.append(f"«{que}» usa la cláusula {c}, que fue reemplazada por {por[c]['reemplazada_por']}")
    if av and av.get("clausula") in por:
        n, u = (av["meses"], "meses") if av.get("meses") else (av["dias"], "días")
        ns = numeros_en(por[av["clausula"]]["cita"])
        if ns and D(n) not in ns:
            errores.append(f"el aviso es de {n} {u}, pero la cita de la cláusula {av['clausula']} dice otra cosa: «{por[av['clausula']]['cita']}»")
    return f, errores, a_ojo, sorted(P, key=lambda x: x[0]), hoy, limite, auto, sin_texto


def numeros(f):
    """Lo cobrado contra lo pactado, lo entregado de más y los escenarios de renovación."""
    avisos, N = [], f.get("numeros") or {}
    ids = {c["id"] for c in f["clausulas"] if not c.get("reemplazada_por")}
    con = []
    for x in N.get("conceptos", []):
        if x.get("clausula") not in ids:
            raise Problema(f"«{x['concepto']}» no indica una cláusula vigente que respalde el precio pactado")
        cita = next(c["cita"] for c in f["clausulas"] if c["id"] == x["clausula"])
        if D(x["precio_pactado"]) not in numeros_en(cita):
            avisos.append(f"{x['concepto']}: el precio pactado {pesos(D(x['precio_pactado']), 2 if D(x['precio_pactado']) % 1 else 0)} no aparece en la cita de la cláusula {x['clausula']}; explica en «notas» cómo se calculó.")
        if N.get("facturas"):
            e = N["facturas"]
            fs, av = tabla(e["archivo"], {k: e.get(k) for k in ("fecha", "concepto", "neto")}, e.get("hoja"), numericas=("neto",), fechas=("fecha",))
            nombres = {normal(n) for n in x.get("en_facturas", [x["concepto"]])}
            fs = sorted((r for r in fs if normal(r["concepto"]) in nombres and r["neto"] is not None and r["fecha"]), key=lambda r: r["fecha"])
            if not fs:
                raise Problema(f"no hay facturas de «{x['concepto']}» en {e['archivo']}; indica en «en_facturas» cómo se llama ahí")
            tot = sum(r["neto"] for r in fs)
            avisos.append(f"{x['concepto']}: {len(fs)} facturas entre {fs[0]['fecha']:%d-%m-%Y} y {fs[-1]['fecha']:%d-%m-%Y}, por {pesos(tot)} en total.")
            if len({r["neto"] for r in fs}) > 1:
                avisos.append(f"{x['concepto']}: el monto facturado cambió en el período. El precio actual solo refleja lo último; revisa mes a mes antes de hablar de lo ya cobrado.")
            if fs[-1]["neto"] != D(x["precio_actual"]) and not x.get("nota_precio"):
                raise Problema(f"«{x['concepto']}»: dices que el precio actual es {pesos(D(x['precio_actual']))}, pero la última factura es por {pesos(fs[-1]['neto'])}. Corrígelo o explica en «nota_precio»")
        a, p, q = D(x["precio_actual"]), D(x["precio_pactado"]), D(x["cantidad_anual"])
        con.append({**x, "a": a, "p": p, "q": q, "hoy": a * q, "debe": p * q, "c": D(x["costo_unitario"]) * q if x.get("costo_unitario") is not None else None})
    extra = []
    if N.get("entregado"):
        e = N["entregado"]
        filas, av = tabla(e["archivo"], {k: e.get(k) for k in ("mes", "concepto", "cantidad")}, e.get("hoja"), numericas=("cantidad",))
        avisos += av
        for c, r in e["incluido"].items():
            if r.get("clausula") not in ids:
                raise Problema(f"«{c}» (incluido) no indica una cláusula vigente")
            fs = [x for x in filas if normal(x["concepto"]) == normal(c)]
            if not fs:
                raise Problema(f"no hay registros de «{c}» en {e['archivo']}")
            exc = sum((max((x["cantidad"] or CERO) - D(r["por_mes"]), CERO) for x in fs), CERO)
            extra.append({"c": c, "meses": len(fs), "inc": D(r["por_mes"]), "tot": sum((x["cantidad"] or CERO for x in fs), CERO), "exc": exc, "sobre": sum((x["cantidad"] or CERO) > D(r["por_mes"]) for x in fs),
                          "valor": D(r["valor_adicional"]) if r.get("valor_adicional") is not None else None, "origen": r.get("origen_valor", "") + (f". Condición: {r['condicion']}" if r.get("condicion") else ""), "condicion": r.get("condicion")})
            if not r.get("condicion"):
                raise Problema(f"«{c}»: anota en «condicion» si el exceso se puede cobrar y qué exige el contrato (por ejemplo, «falta la autorización escrita que pide la cláusula tercera»)")
            if r.get("valor_adicional") is not None and not r.get("origen_valor"):
                raise Problema(f"«{c}»: di de dónde sale el valor adicional en «origen_valor» (cláusula, tarifa o estimación)")
    distinto = sum(x["hoy"] for x in con) != sum(x["debe"] for x in con)
    esc = [{"n": "Seguir como hoy" + (", sin aplicar lo pactado" if distinto else ""), "b": "E"}] + ([{"n": "Aplicar lo ya pactado", "b": "F"}] if distinto else [])
    for e in N.get("escenarios", []):
        if e.get("sobre", "pactado") not in ("pactado", "actual"):
            raise Problema(f"escenario «{e['nombre']}»: «sobre» debe ser pactado o actual")
        esc.append({"n": e["nombre"] + (" (sobre lo pactado)" if distinto and e.get("sobre", "pactado") == "pactado" else " (sobre lo que se cobra hoy)" if distinto else ""), "b": "E" if e.get("sobre") == "actual" else "F",
                    "pp": e.get("precio_pct", 0), "pv": e.get("volumen_pct", 0), "x": e.get("costo_extra_anual", 0), "i": e.get("ingreso_extra_anual", 0)})
    esc = [{"n": e["n"], "b": e["b"], **{k: D(e.get(k, 0)) for k in ("pp", "pv", "x", "i")}} for e in esc]
    return con, extra, esc if con else [], avisos


def informe(f, errores, a_ojo, P, hoy, limite, auto, sin_texto, con, extra, avisos):
    for e in errores:
        print("ERROR:", e)
    for d, que, c in P:
        k = (d - hoy).days
        print(f"  {d:%d-%m-%Y}{', ' + DIA[d.weekday()] if d.weekday() > 4 else ''}: {que} (cláusula {c}). " + (f"Faltan {k} días." if k > 0 else "Es hoy." if k == 0 else f"Pasó hace {-k} días."))
    if limite and limite < hoy:
        print("  OJO: ya pasó el plazo de aviso." + (" El contrato se renueva solo si no se acuerda otra cosa: revisa con un abogado qué opciones quedan." if auto else ""))
    for t, v in f.get("ausentes", {}).items():
        print(f"  AUSENTE: {t}. {v.get('importa', '')}")
    if a_ojo:
        print("COMPROBAR A OJO, páginas escaneadas:")
        for x in a_ojo:
            print("  ", x)
    v = "cobramos" if f["somos"] == "proveedor" else "pagamos"
    if con:
        a, b = sum(x["hoy"] for x in con), sum(x["debe"] for x in con)
        print(f"Al año hoy {v} {pesos(a)} y lo pactado daría {pesos(b)}: " + ("coinciden." if a == b else f"{v} {pesos(abs(a - b))} {'más' if a > b else 'menos'} de lo pactado."))
    for x in extra:
        print(f"{x['c']}: {pesos(x['exc'], 1 if x['exc'] % 1 else 0)} sobre lo incluido en {x['sobre']} de {x['meses']} meses" + (f", valen {pesos(x['exc'] * x['valor'])}" if x["valor"] is not None else "") + f". Condición: {x['condicion']}.")
    for a in avisos:
        print("AVISO:", a)


def revisar(trabajo, ruta):
    r = revisa(trabajo, ruta)
    con, extra, esc, avisos = numeros(r[0])
    informe(*r, con, extra, avisos)
    if r[1]:
        return 2
    print("SIN ERRORES DE ARMADO: las citas existen y los temas están tratados o anotados como ausentes. La interpretación la revisa una persona" + (", y las páginas escaneadas, a ojo." if r[-1] else "."))


def planilla(trabajo, ruta, salida):
    r = revisa(trabajo, ruta)
    f, errores, a_ojo, P, hoy, limite, auto, _ = r
    con, extra, esc, avisos = numeros(f)
    if errores:
        raise Problema("la ficha tiene errores; corre «revisar» y corrígelos primero")
    prov = f["somos"] == "proveedor"
    L = Libro(salida)
    h = L.hoja("Plazos", f"Contrato con {f['contraparte']}", f"Al {hoy:%d-%m-%Y}. Somos el {f['somos']}. No reemplaza la revisión de un abogado.", (16, 60, 12, 20))
    L.fila(h, 3, ["Fecha", "Qué", "Cláusula", "Días"], "cab")
    for i, (d, que, c) in enumerate(P):
        k = (d - hoy).days
        L.fila(h, 4 + i, [d, que + (f" (cae {DIA[d.weekday()]}: mejor antes)" if d.weekday() > 4 else ""), c, f"faltan {k}" if k > 0 else "hoy" if k == 0 else f"pasó hace {-k}"], ["fecha", "texto", "texto", "mal" if k < 0 else "ojo" if k <= 45 else "bien"])
    n = 5 + len(P)
    for x in f.get("notas", []) + avisos + [f"Comprobar a ojo, página escaneada: {x}" for x in a_ojo]:
        h.write(n, 0, x)
        n += 1
    vig = [c for c in f["clausulas"] if not c.get("reemplazada_por")]
    h = L.hoja("Para negociar", "Qué pedir y con qué argumentos", "Primero las prioridades; después, por riesgo.", (10, 14, 20, 42, 42, 42, 36, 12, 14))
    L.fila(h, 3, ["Prioridad", "Cláusula", "Tema", "Hoy", "Pedir", "Argumento", "Se puede ceder", "Riesgo", "Qué hacer"], "cab")
    puntos = [c for c in vig if c["accion"] != "mantener"] + [{"id": "—", "tema": t, "resumen": "El contrato no lo trata", "accion": "agregar", "argumento": v.get("importa", ""), "riesgo": "bajo", **v} for t, v in f.get("ausentes", {}).items()]
    puntos.sort(key=lambda c: (c.get("prioridad") or 99, list(RIESGOS).index(c["riesgo"])))
    for i, c in enumerate(puntos):
        L.fila(h, 4 + i, [c.get("prioridad"), c["id"], c["tema"], c["resumen"], c.get("pedir") or {"abogado": "Revisar con abogado", "aclarar": "Aclarar por escrito", "aplicar": "Aplicar lo pactado"}.get(c["accion"], ""), c.get("argumento", ""), c.get("ceder", ""), c["riesgo"], c["accion"]], ["num"] + ["texto"] * 6 + [RIESGOS[c["riesgo"]], "texto"])
    if con:
        v = "cobramos" if prov else "pagamos"
        costo = all(x["c"] is not None for x in con)
        h = L.hoja("Números", "Lo pactado, lo actual y los escenarios", f"Cifras anuales en {f.get('moneda', '$')}.", (38, 16, 16, 16, 16, 18, 18, 30, 12))
        L.fila(h, 3, ["Concepto", f"Precio que {v}", "Precio pactado", "Cantidad al año", "Al año hoy", "Al año según contrato", "Diferencia", "Cláusula"], "cab")
        for i, x in enumerate(con):
            q = 5 + i
            L.fila(h, 4 + i, [x["concepto"], x["a"], x["p"], x["q"], (f"=B{q}*D{q}", x["hoy"]), (f"=C{q}*D{q}", x["debe"]), (f"=E{q}-F{q}", x["hoy"] - x["debe"]), x["clausula"]], ["texto", "dec", "dec", "num", "num", "num", "num", "texto"])
        t = 4 + len(con)
        A, B = sum(x["hoy"] for x in con), sum(x["debe"] for x in con)
        L.fila(h, t, ["Total", None, None, None] + [(f"=SUM({c}5:{c}{t})", y) for c, y in zip("EFG", (A, B, A - B))] + [""], ["totalt"] + ["total"] * 6 + ["totalt"])
        n = t + 3
        if extra:
            L.fila(h, n, ["Incluido contra entregado", "Incluido al mes", "Total del período", "Meses sobre lo incluido", "Exceso", "Valor unitario", "Valor del exceso", "De dónde sale y si se puede cobrar"], "cab")
            for x in extra:
                n += 1
                L.fila(h, n, [x["c"], x["inc"], x["tot"], f"{x['sobre']} de {x['meses']}", x["exc"], x["valor"], None if x["valor"] is None else (f"=E{n+1}*F{n+1}", x["exc"] * x["valor"]), x["origen"]], ["texto", "dec", "dec", "texto", "dec", "dec", "num", "texto"])
            n += 3
        L.fila(h, n, ["Escenario de renovación", "Cambio de precio", "Cambio de cantidad", "Otros ingresos", "Costos extra", "Total anual", "Contra hoy"] + (["Margen anual", "Margen %"] if costo and prov else []), "cab")
        C = sum(x["c"] for x in con) if costo else None
        for e in esc:
            n += 1
            tot = (A if e["b"] == "E" else B) * (1 + e["pp"] / 100) * (1 + e["pv"] / 100) + e["i"]
            q = n + 1
            fila = [e["n"], e["pp"] / 100, e["pv"] / 100, e["i"], e["x"], (f"=${e['b']}${t+1}*(1+B{q})*(1+C{q})+D{q}", tot), (f"=F{q}-$E${t+1}", tot - A)]
            est = ["texto", "pct", "pct", "num", "num", "num", "num"]
            if costo and prov:
                mar = tot - C * (1 + e["pv"] / 100) - e["x"]
                fila += [(f"=F{q}-{redondea(C, 2)}*(1+C{q})-E{q}", mar), (f"=IF(F{q}=0,0,H{q}/F{q})", mar / tot if tot else 0)]
                est += ["num", "pct"]
            L.fila(h, n, fila, est)
            print(f"  Escenario «{e['n']}»: {pesos(tot)} al año ({pesos(tot - A)} contra hoy)" + (f", margen {pesos(mar)}, {pesos(mar / tot * 100, 1) if tot else 0}%, {pesos(mar / 12)} al mes" if costo and prov else ""))
    h = L.hoja("Ficha", "Todas las cláusulas revisadas, con su cita", "", (10, 20, 46, 60, 28, 12, 16))
    L.fila(h, 3, ["Cláusula", "Tema", "En simple", "Cita textual", "Dónde", "Riesgo", "Qué hacer"], "cab")
    for i, c in enumerate(f["clausulas"]):
        re_ = c.get("reemplazada_por")
        L.fila(h, 4 + i, [c["id"], c["tema"], c["resumen"], c["cita"], f"{c['archivo']}, {c['lugar']}", "—" if re_ else c["riesgo"], f"Ya no rige: la reemplaza {re_}" if re_ else c["accion"]], ["texto"] * 5 + ["texto" if re_ else RIESGOS[c["riesgo"]], "texto"])
    L.cierra()
    informe(*r, con, extra, avisos)
    print(f"Planilla guardada en {salida}")


def principal():
    a = sys.argv[1:]
    if len(a) >= 3 and a[0] == "extraer":
        return extraer(a[1], *a[2:])
    if len(a) == 3 and a[0] == "revisar":
        return revisar(a[1], a[2])
    if len(a) == 4 and a[0] == "planilla":
        return planilla(*a[1:])
    print(__doc__)
    return 1


if __name__ == "__main__":
    corre(principal)
