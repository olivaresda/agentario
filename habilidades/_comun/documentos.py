"""Lee documentos por página o tramo, para poder citar el lugar exacto y comprobar que la cita existe."""
import re
from pathlib import Path

from planillas import Problema, _filas as leer_filas, normal, numero

SIN_TEXTO = 40  # con menos letras que esto, la página probablemente es una imagen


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
    if ext in (".csv", ".tsv", ".xlsx", ".xlsm"):
        # se cita por hoja y tramo de 40 filas
        if ext in (".csv", ".tsv"):
            hojas = [("", leer_filas(ruta))]
        else:
            import openpyxl
            hojas = [(f"hoja {n}, ", leer_filas(ruta, n)) for n in openpyxl.load_workbook(ruta, read_only=True).sheetnames]
        return [(f"{h}filas {i+1}-{min(i+40, len(fs))}", "\n".join(" | ".join(str(c) for c in f if c not in (None, "")) for f in fs[i:i + 40]))
                for h, fs in hojas for i in range(0, len(fs), 40)]
    if ext == ".eml":
        import email
        from email import policy
        m = email.message_from_bytes(ruta.read_bytes(), policy=policy.default)
        cuerpo = m.get_body(("plain", "html"))
        t = cuerpo.get_content() if cuerpo else ""
        if cuerpo and cuerpo.get_content_type() == "text/html":
            t = re.sub(r"<[^>]+>", " ", re.sub(r"(?is)<(script|style).*?</\1>", " ", t))
        return [("texto", "\n".join(f"{n}: {m[k]}" for n, k in (("De", "from"), ("Para", "to"), ("Fecha", "date"), ("Asunto", "subject")) if m[k]) + "\n\n" + t)]
    raise Problema(f"no sé leer {ruta.name}; usa PDF, Word (.docx), Excel, CSV, correo (.eml) o texto")


def frases(texto):
    t = re.sub(r"-\n(?=[a-záéíóúñ])", "", texto)
    t = re.sub(r"(?<![.:;\n])\n(?!\n|\d+[.)] |[-•])", " ", t)  # une líneas cortadas a mitad de frase
    for linea in t.split("\n"):
        for f in re.split(r"(?<=[.;])\s+(?=[A-ZÁÉÍÓÚÑ¿0-9])", linea):
            f = f.strip()
            if len(f) > 15:
                yield f


def comprime(t):
    return re.sub(r"[^a-z0-9]", "", normal(t))


def numeros_en(texto):
    """Todos los números del texto, leídos con coma y con punto decimal."""
    vistos = set()
    for t in re.findall(r"\d[\d.,]*\d|\d", texto):
        for sep in ",.":
            try:
                vistos.add(abs(numero(t, sep)))
            except Problema:
                pass
    return vistos
