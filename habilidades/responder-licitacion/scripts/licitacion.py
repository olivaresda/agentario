"""Lee las bases de una licitación y revisa que la matriz de requisitos esté completa y bien citada.

  python licitacion.py extraer  carpeta_trabajo bases.pdf [anexo.docx ...]
  python licitacion.py revisar  carpeta_trabajo matriz.json
  python licitacion.py planilla carpeta_trabajo matriz.json salida.xlsx
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

from planillas import Libro, Problema, corre, fecha, normal

EXIGE = re.compile(
    r"\b(debera[n]?|debe[n]?|debiendo|obligatori[oa]s?|excluyente[s]?|exig\w+|requisitos?|requerid[oa]s?|se requiere[n]?|"
    r"tendra[n]? que|presentar|adjuntar|acreditar|acompanar|garantia[s]?|boleta de garantia|multa[s]?|inadmisible[s]?|"
    r"causal\w*|no podra[n]?|plazo[s]?|vigencia|a mas tardar|hasta el|puntaje|puntos|ponderacion|sera[n]?|podra[n]?|se \w+ra[n]?)\b|\d{1,2}:\d{2}|\$ ?\d|\d ?%")
ESTADOS = ("cumple", "parcial", "no cumple", "por definir")
TIPOS = ("obligatorio", "puntuable", "administrativo", "informativo")
VACIAS = set("para como este esta estos estas sobre entre desde hasta cada todo toda todos todas sera seran sean deben debera deberan".split())


def paginas_de(ruta):
    ruta = Path(ruta)
    if not ruta.exists():
        raise Problema(f"no encuentro {ruta}")
    ext = ruta.suffix.lower()
    if ext == ".pdf":
        import pdfplumber
        with pdfplumber.open(ruta) as pdf:
            return [(f"p. {i}", p.extract_text() or "") for i, p in enumerate(pdf.pages, 1)]
    if ext == ".docx":
        import docx
        from docx.table import Table
        d = docx.Document(ruta)
        bloques = []
        for b in d.iter_inner_content():
            if isinstance(b, Table):
                for f in b.rows:
                    celdas = list(dict.fromkeys(c.text.strip() for c in f.cells))
                    bloques.append(" | ".join(c for c in celdas if c))
            elif b.text.strip():
                bloques.append(b.text.strip())
        # Word no guarda números de página: se cita por bloque de 25 párrafos
        return [(f"párrafos {i+1}-{min(i+25, len(bloques))}", "\n".join(bloques[i:i + 25])) for i in range(0, len(bloques), 25)]
    if ext in (".txt", ".md"):
        return [("texto", ruta.read_text(encoding="utf-8"))]
    raise Problema(f"no sé leer {ruta.name}; usa PDF, Word (.docx) o texto")


def frases(texto):
    t = re.sub(r"-\n(?=[a-záéíóúñ])", "", texto)
    t = re.sub(r"(?<![.:;\n])\n(?!\n|\d+[.)] |[-•])", " ", t)  # une líneas cortadas a mitad de frase
    for linea in t.split("\n"):
        for f in re.split(r"(?<=[.;])\s+(?=[A-ZÁÉÍÓÚÑ¿0-9])", linea):
            f = f.strip()
            if len(f) > 15:
                yield f


def extraer(trabajo, *archivos):
    trabajo = Path(trabajo)
    trabajo.mkdir(parents=True, exist_ok=True)
    pags, cands, sin_texto = [], [], []
    for a in archivos:
        for lugar, texto in paginas_de(a):
            nombre = Path(a).name
            pags.append({"archivo": nombre, "lugar": lugar, "texto": texto})
            if len(texto.strip()) < 40:
                sin_texto.append(f"{nombre}, {lugar}")
            for f in frases(texto):
                if EXIGE.search(normal(f)):
                    cands.append({"n": len(cands) + 1, "archivo": nombre, "lugar": lugar, "frase": f})
    (trabajo / "paginas.json").write_text(json.dumps(pags, ensure_ascii=False, indent=1), encoding="utf-8")
    (trabajo / "candidatos.json").write_text(json.dumps(cands, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(archivos)} archivo(s), {len(pags)} página(s) o bloques, {len(cands)} frases que podrían ser requisitos.")
    if sin_texto:
        print(f"OJO: {len(sin_texto)} página(s) casi sin texto, probablemente escaneadas. Míralas como imagen: {'; '.join(sin_texto)}")
    print(f"Lee {trabajo/'paginas.json'} completo; {trabajo/'candidatos.json'} es una red de seguridad, no un resumen.")


def palabras(t):
    return {p for p in re.findall(r"[a-z0-9]{4,}", normal(t))} - VACIAS


def comprime(t):
    return re.sub(r"[^a-z0-9]", "", normal(t))


def carga(trabajo, matriz):
    t = Path(trabajo)
    pags = json.loads((t / "paginas.json").read_text(encoding="utf-8"))
    cands = json.loads((t / "candidatos.json").read_text(encoding="utf-8"))
    m = json.loads(Path(matriz).read_text(encoding="utf-8"))
    return pags, cands, m


def controles(pags, cands, m):
    """Devuelve (errores, frases sin cubrir, citas que solo una persona puede comprobar)."""
    errores, faltan, a_ojo = [], [], []
    texto = {(p["archivo"], p["lugar"]): comprime(p["texto"]) for p in pags}
    escaneadas = {k for k, v in texto.items() if len(v) < 40}
    descartes = m.get("descartados", {})
    reqs = m["requisitos"]
    cierre = fecha(m.get("cierre"))
    if not cierre:
        errores.append("falta «cierre», la fecha en que cierran las ofertas; sin ella no se puede revisar la vigencia de los documentos")
    rep = [k for k, n in Counter(r["id"] for r in reqs).items() if n > 1]
    if rep:
        errores.append(f"números repetidos: {', '.join(rep)}")
    citado = {}
    for r in reqs:
        lugar = (r["archivo"], r["lugar"])
        if lugar not in texto:
            errores.append(f"{r['id']}: no existe {r['archivo']}, {r['lugar']}")
        elif lugar in escaneadas:
            a_ojo.append(r)
        elif comprime(r["cita"]) not in texto[lugar]:
            errores.append(f"{r['id']}: la cita no aparece tal cual en {r['archivo']}, {r['lugar']}")
        citado.setdefault(lugar, set()).update(palabras(r["cita"]))
        if r.get("tipo") not in TIPOS:
            errores.append(f"{r['id']}: tipo «{r.get('tipo')}»; usa {', '.join(TIPOS)}")
        if r.get("tipo") == "informativo":
            continue
        if r.get("estado") not in ESTADOS:
            errores.append(f"{r['id']}: estado «{r.get('estado')}»; usa {', '.join(ESTADOS)}")
        if r.get("estado") in ("cumple", "parcial") and not r.get("fuente"):
            errores.append(f"{r['id']}: dice «{r['estado']}» pero no cita qué documento nuestro lo respalda")
        if r.get("estado") != "cumple" and not r.get("responsable"):
            errores.append(f"{r['id']}: está «{r.get('estado')}» y no tiene responsable")
        d = r.get("vigencia") or {}
        if cierre and r.get("estado") == "cumple":
            if d.get("vence") and fecha(d["vence"]) < cierre:
                errores.append(f"{r['id']}: dice «cumple», pero el documento vence el {d['vence']}, antes del cierre")
            if d.get("emitido") and d.get("max_dias") and (cierre - fecha(d["emitido"])).days > int(d["max_dias"]):
                errores.append(f"{r['id']}: dice «cumple», pero al cierre el documento tendrá {(cierre - fecha(d['emitido'])).days} días y aceptan {d['max_dias']}")
    for lugar in sorted(escaneadas):
        if lugar not in citado and f"{lugar[0]}, {lugar[1]}" not in descartes:
            errores.append(f"{lugar[0]}, {lugar[1]} no tiene texto y no hay ninguna fila de esa página: mírala como imagen, o anótala en «descartados» si está vacía")
    for c in cands:
        if str(c["n"]) in descartes:
            continue
        w = palabras(c["frase"])
        resto = w - citado.get((c["archivo"], c["lugar"]), set())
        # basta que quede sin citar una parte con contenido propio (por ejemplo, el segundo de tres requisitos)
        if w and (len(resto) == len(w) or len(resto) >= 2):
            orden = [p for p in dict.fromkeys(re.findall(r"[a-z0-9]{4,}", normal(c["frase"]))) if p in resto]
            faltan.append(dict(c, resto=" ".join(orden) if len(resto) < len(w) else ""))
    return errores, faltan, a_ojo


def revisar(trabajo, matriz):
    pags, cands, m = carga(trabajo, matriz)
    errores, faltan, a_ojo = controles(pags, cands, m)
    for e in errores:
        print("ERROR:", e)
    if faltan:
        print(f"SIN CUBRIR: {len(faltan)} frase(s) con lenguaje de exigencia que no están en la matriz. "
              "Agrégalas como requisito o anótalas en «descartados» con el motivo:")
        for c in faltan:
            print(f"  [{c['n']}] {c['archivo']}, {c['lugar']}: {c['frase'][:220]}" + (f"  << falta citar: {c['resto']}" if c["resto"] else ""))
    if a_ojo:
        print("COMPROBAR A OJO: son citas de páginas escaneadas, que este programa no puede verificar. Compáralas con la imagen y avísale a la persona:")
        for r in a_ojo:
            print(f"  {r['id']} ({r['archivo']}, {r['lugar']}): {r['cita']}")
    largas = [r["id"] for r in m["requisitos"] if len(r["cita"].split()) > 30 and r.get("tipo") != "informativo"]
    if largas:
        print(f"REVISAR: citas largas que quizá exigen más de una cosa y conviene separar: {', '.join(largas)}")
    cuenta = Counter(r.get("estado") for r in m["requisitos"] if r.get("tipo") != "informativo")
    print("Resumen:", ", ".join(f"{k} {v}" for k, v in cuenta.items()))
    if errores or faltan:
        return 2
    print("SIN ERRORES: " + (f"citas verificadas, salvo {len(a_ojo)} de páginas escaneadas" if a_ojo else "todas las citas verificadas")
          + ". Esto no reemplaza la lectura: el programa solo reconoce frases con lenguaje de exigencia.")


def planilla(trabajo, matriz, salida):
    pags, cands, m = carga(trabajo, matriz)
    errores, faltan, a_ojo = controles(pags, cands, m)
    if errores:
        raise Problema("la matriz tiene errores; corre «revisar» y corrígelos primero")
    L = Libro(salida)
    reqs = m["requisitos"]
    color = {"cumple": "bien", "parcial": "ojo", "no cumple": "mal", "por definir": "ojo"}
    h = L.hoja("Matriz", m.get("titulo", "Matriz de requisitos"), "Cada requisito cita el lugar exacto de las bases y el documento propio que lo respalda.",
               (8, 48, 24, 15, 14, 44, 30, 22, 14))
    L.fila(h, 3, ["N.º", "Requisito (cita de las bases)", "Dónde", "Tipo", "Estado", "Nuestra respuesta", "Documento que lo respalda", "Responsable", "Plazo"], "cab")
    for k, r in enumerate(reqs):
        e = r.get("estado", "")
        L.fila(h, 4 + k, [r["id"], r["cita"], f"{r['archivo']}, {r['lugar']}", r["tipo"], e, r.get("respuesta", ""), r.get("fuente", ""),
                          r.get("responsable", ""), r.get("plazo", "")], ["texto"] * 4 + [color.get(e, "texto")] + ["texto"] * 4)
    h.freeze_panes(4, 2)
    h.autofilter(3, 0, 3 + len(reqs), 8)
    h = L.hoja("Pendientes", "Lo que falta para poder presentar", "Primero lo que las bases castigan dejando la oferta fuera; después, los demás obligatorios.", (8, 50, 15, 14, 14, 24, 14, 44))
    pend = sorted((r for r in reqs if r.get("tipo") != "informativo" and r.get("estado") != "cumple"), key=lambda r: (not r.get("deja_fuera"), TIPOS.index(r["tipo"])))
    L.fila(h, 3, ["N.º", "Requisito", "¿Deja fuera?", "Tipo", "Estado", "Responsable", "Plazo", "Qué falta"], "cab")
    for k, r in enumerate(pend):
        L.fila(h, 4 + k, [r["id"], r["cita"], "Sí" if r.get("deja_fuera") else "", r["tipo"], r["estado"], r.get("responsable", ""), r.get("plazo", ""), r.get("falta", r.get("respuesta", ""))],
               ["texto", "texto", "mal" if r.get("deja_fuera") else "texto", "texto", color[r["estado"]], "texto", "texto", "texto"])
    h = L.hoja("Documentos por juntar", "Copias que deben ir en la oferta", "", (50, 24, 20, 14))
    L.fila(h, 3, ["Documento", "Para los requisitos", "¿Lo tenemos?", "Listo"], "cab")
    docs = {}
    for r in reqs:
        for d in r.get("adjuntar", []):
            docs.setdefault(d, []).append(r)
    for k, (d, rs) in enumerate(docs.items()):
        tiene = all(r.get("estado") == "cumple" for r in rs)
        L.fila(h, 4 + k, [d, ", ".join(r["id"] for r in rs), "Sí, adjuntar copia" if tiene else "Por conseguir", ""], ["texto", "texto", "bien" if tiene else "ojo", "texto"])
    h = L.hoja("Preguntas al foro", "Consultas para hacer antes de que cierre el foro", "Borradores: no se ha enviado nada.", (90, 24))
    L.fila(h, 3, ["Pregunta", "Requisitos"], "cab")
    for k, q in enumerate(m.get("preguntas", [])):
        L.fila(h, 4 + k, [q["pregunta"], q.get("requisitos", "")])
    h = L.hoja("Fechas y garantías", "Fechas, garantías, multas y causales de exclusión", "", (24, 60, 30))
    L.fila(h, 3, ["Tema", "Detalle", "Dónde"], "cab")
    for k, x in enumerate(m.get("claves", [])):
        L.fila(h, 4 + k, [x["tema"], x["detalle"], x["lugar"]])
    h = L.hoja("Control", "Control de cobertura", "", (90, 40))
    filas = [(f"Requisitos en la matriz: {len(reqs)}", ""), (f"Frases con lenguaje de exigencia en las bases: {len(cands)}", "")]
    filas += [(f"COMPROBAR A OJO, página escaneada: {r['id']}. {r['cita']}", f"{r['archivo']}, {r['lugar']}") for r in a_ojo]
    filas += [(f"SIN CUBRIR [{c['n']}] {c['frase']}", f"{c['archivo']}, {c['lugar']}") for c in faltan]
    por_n = {str(c["n"]): c for c in cands}
    filas += [(f"Descartada [{n}] {por_n[n]['frase'] if n in por_n else ''}", motivo) for n, motivo in m.get("descartados", {}).items()]
    for k, f in enumerate(filas):
        L.fila(h, 3 + k, f, ["mal" if f[0].startswith("SIN") else "ojo" if f[0].startswith("COMPROBAR") else "texto", "texto"])
    L.cierra()
    print(f"Planilla guardada en {salida}: {len(reqs)} requisitos, {len(pend)} pendientes, {len(faltan)} frases sin cubrir.")


def principal():
    a = sys.argv[1:]
    if len(a) >= 3 and a[0] == "extraer":
        return extraer(a[1], *a[2:])
    if len(a) == 3 and a[0] == "revisar":
        return revisar(*a[1:])
    if len(a) == 4 and a[0] == "planilla":
        return planilla(*a[1:])
    print(__doc__)
    return 1


if __name__ == "__main__":
    corre(principal)
