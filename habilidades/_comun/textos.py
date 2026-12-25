"""Encuentra en un texto fechas, horas, montos, porcentajes, plazos y referencias, para compararlos con hechos."""
import datetime as dt
import re

from planillas import normal

MESES = {m: i for i, m in enumerate("enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(), 1)}
MESES["setiembre"] = 9
PALABRAS = {p: str(i) for i, p in enumerate("cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince".split())}
PALABRAS.update({"un": "1", "una": "1", "veinte": "20", "treinta": "30"})
UNIDAD = r"(minutos?|dias?(?: habiles| corridos)?|horas?|semanas?|mes(?:es)?|anos?)"
DIAS = "lunes martes miercoles jueves viernes sabado domingo".split()


def datos(texto):
    """Fechas, montos, porcentajes, plazos y números de referencia, en forma comparable."""
    t = normal(texto)
    hallados, ocupado = [], []

    def toma(patron, clave):
        for m in re.finditer(patron, t):
            if any(a < m.end() and m.start() < b for a, b in ocupado):
                continue
            c = clave(m)
            if c:
                ocupado.append(m.span())
                hallados.append((c, re.sub(r"\bano(s?)\b", r"año\1", m.group(0).strip())))

    ano = lambda a: "" if not a else a if len(a) == 4 else "20" + a
    toma(r"\+\d[\d ]{7,}\d|\b\d(?: ?\d{4}){2}\b", lambda m: ("teléfono", re.sub(r"\D", "", m[0])[-8:]))
    toma(r"\b(\d{1,2}):(\d{2})\b", lambda m: ("hora", int(m[1]), int(m[2])))
    toma(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b", lambda m: ("fecha", int(m[3]), int(m[2]), m[1]))
    toma(r"\b(\d{1,2})[-/.](\d{1,2})[-/.](\d{4}|\d{2})\b", lambda m: ("fecha", int(m[1]), int(m[2]), ano(m[3])) if int(m[2]) <= 12 else None)
    toma(r"\b(\d{1,2})(?:º|°|ro)? de (" + "|".join(MESES) + r")(?: (?:de|del) (\d{4}))?\b", lambda m: ("fecha", int(m[1]), MESES[m[2]], m[3] or ""))
    toma(r"(\d+(?:[.,]\d+)?) ?(?:%|por ciento)", lambda m: ("porcentaje", m[1].replace(",", ".")))
    toma(r"\b(\d+|" + "|".join(PALABRAS) + r") " + UNIDAD + r"\b",
         lambda m: ("plazo", PALABRAS.get(m[1], m[1]), re.sub(r"s\b", "", m[2]).replace("mese", "mes")) if m[1] not in ("un", "una") else None)
    toma(r"(?:\$|usd|us\$|clp|mxn|s/|€) ?\d[\d.,]*\d|\b\d{1,3}(?:[.,]\d{3})+(?:[.,]\d{1,2})?\b", lambda m: ("monto", monto(m[0])))
    toma(r"\b[a-z]{0,4}-?\d{3,}(?:-\w+)?\b", lambda m: ("referencia", re.sub(r"\D", "", m[0])))
    toma(r"\b(\d{1,3}|" + "|".join(p for p in PALABRAS if p not in ("un", "una", "uno", "cero")) + r") ([a-z]{4,})\b", lambda m: ("cantidad", PALABRAS.get(m[1], m[1]), m[2].rstrip("s")))
    return hallados


def dias_de_semana(texto, fechas):
    """«sábado 5 de diciembre»: comprueba que el día de la semana corresponda a la fecha del caso."""
    for m in re.finditer(r"\b(" + "|".join(DIAS) + r") (\d{1,2})(?: de (" + "|".join(MESES) + r"))?\b", normal(texto)):
        posibles = [f for f in fechas if f[1] == int(m[2]) and f[3] and (not m[3] or f[2] == MESES[m[3]])]
        if not posibles:
            yield f"ERROR  {m[0]}  ->  esa fecha no está en los hechos"
        elif all(DIAS[dt.date(int(f[3]), f[2], f[1]).weekday()] != m[1] for f in posibles):
            f = posibles[0]
            yield f"ERROR  {m[0]}  ->  el {f[1]:02d}-{f[2]:02d}-{f[3]} fue {DIAS[dt.date(int(f[3]), f[2], f[1]).weekday()]}"


def monto(s):
    d = re.sub(r"[^\d.,]", "", s)
    m = re.fullmatch(r"(.*?)[.,](\d{1,2})", d)
    entero, dec = (m[1], m[2]) if m else (d, "")
    return re.sub(r"\D", "", entero) + ("." + dec.ljust(2, "0") if dec.strip("0") else "")


def coincide(a, b):
    if a[0] == b[0] == "fecha":
        return a[1:3] == b[1:3] and (not a[3] or not b[3] or a[3] == b[3])
    if {a[0], b[0]} <= {"monto", "referencia"}:
        return a[1] == b[1]
    return a == b
