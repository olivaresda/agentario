"""Compara un borrador de respuesta con los hechos comprobados del caso.

  python verificar.py caso.json borrador.md
"""
import datetime as dt
import re
import sys
from pathlib import Path

from planillas import Problema, corre, lee_config, normal

MESES = {m: i for i, m in enumerate("enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(), 1)}
MESES["setiembre"] = 9
PALABRAS = {p: str(i) for i, p in enumerate("cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince".split())}
PALABRAS.update({"un": "1", "una": "1", "veinte": "20", "treinta": "30"})
UNIDAD = r"(minutos?|dias?(?: habiles| corridos)?|horas?|semanas?|mes(?:es)?|anos?)"
DIAS = "lunes martes miercoles jueves viernes sabado domingo".split()
# futuro en nosotros («devolveremos», «haremos»), en tercera persona («irá», «recibirá») y verbos de compromiso
PROMESAS = re.compile(
    r"\b(\w{2,}[aei]?remos|recibira[s]?|ira a|se (?:hara|realizara|depositara|abonara|entregara)\w*|garantiz\w+|asegur\w+|comprom[ei]t\w+|"
    r"devoluci\w+|devolver\w*|reembols\w+|compens\w+|descuent\w+|repo(?:ner|ndr|sici)\w*|reemplaz\w+|regal\w+|sin costo|gratis|gratuit\w+|"
    r"no volvera a|nunca mas|a mas tardar|le (?:dare|pagare|enviare|ofrezco|devolvere)|dentro de \w+ dias?)\b")
CULPAS = re.compile(r"\b(nuestra culpa|fue un error nuestro|negligencia|somos responsables|asumimos la responsabilidad|admitimos|reconocemos|reconozco|disculp\w+|perdon|fallamos|le falle|nuestro error|no (?:tengo|tenemos|hay) registro|no le (?:contestamos|avisamos))\b")
# cuando el dato se presenta como versión del cliente, no como hecho
VERSION = re.compile(r"\b(usted (?:nos )?(?:dice|indica|menciona|senala|cuenta|pide|calcula)|segun usted|su (?:correo|mensaje|reclamo) (?:dice|indica|menciona|senala))\b")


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
                hallados.append((c, m.group(0).strip()))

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


def verificar(ruta, borrador):
    caso = lee_config(ruta)
    texto = Path(borrador).read_text(encoding="utf-8")
    problemas, revisar = 0, 0
    respaldo = []
    for h in caso["hechos"]:
        if not h.get("fuente"):
            raise Problema(f"el hecho {h['id']} no cita su fuente")
        respaldo += [(c, h["id"], h["fuente"], h.get("estado", "comprobado")) for c, _ in datos(h["texto"])]
    dec = caso["decision"]
    decidido = [c for c, _ in datos(dec["texto"] + ". " + ". ".join(dec.get("autorizado", [])))]
    respaldo += [(c, "decisión", dec.get("aprobada_por", "decisión"), "comprobado") for c in decidido]
    respaldo += [(c, "contacto", "datos de quien firma", "comprobado") for c, _ in datos(caso.get("contacto", ""))]

    print("DATOS DEL BORRADOR")
    vistos = set()
    frases = [f.strip() for f in re.split(r"(?<=[.!?])\s+|\n+", texto) if f.strip()]
    for f in frases:
        t = normal(f)
        for c, original in datos(f):
            if (c, original, bool(VERSION.search(t))) in vistos:
                continue
            vistos.add((c, original, bool(VERSION.search(t))))
            r = [x for x in respaldo if coincide(c, x[0])]
            firmes = [x for x in r if x[3] == "comprobado"]
            if firmes:
                if c[0] == "monto" and PROMESAS.search(t) and not any(coincide(c, x) for x in decidido):
                    revisar += 1
                    print(f"  REVISA {original}  ->  es un hecho ({firmes[0][1]}), pero está en una frase que promete y la decisión no lo menciona")
                else:
                    print(f"  bien   {original}  ->  {firmes[0][1]} ({firmes[0][2]})")
            elif r and VERSION.search(t):
                print(f"  bien   {original}  ->  presentado como versión del cliente ({r[0][1]})")
            elif r:
                problemas += 1
                print(f"  OJO    {original}  ->  solo aparece en {r[0][1]}, que está «{r[0][3]}»: no lo afirmes como hecho")
            elif c[0] == "cantidad":
                revisar += 1
                print(f"  REVISA {original}  ->  no encuentro esa cantidad en los hechos; confírmala")
            else:
                problemas += 1
                print(f"  ERROR  {original}  ->  no está en los hechos ni en la decisión")
    for x in dias_de_semana(texto, [x[0] for x in respaldo if x[0][0] == "fecha"]):
        problemas += 1
        print("  " + x)

    print("\nFRASES QUE PARECEN PROMETER O RECONOCER ALGO (compáralas una por una con lo autorizado; puede haber otras)")
    n = 0
    for f in frases:
        t = normal(f)
        if PROMESAS.search(t) or CULPAS.search(t):
            n += 1
            print(f"  {'PROMETE ' if PROMESAS.search(t) else 'RECONOCE'}  {f}")
    print("  ninguna detectada" if not n else "  Autorizado: " + ("; ".join(dec.get("autorizado", [])) or "nada más que la decisión"))

    print("\nPUNTOS DEL RECLAMO")
    plano = normal(texto)
    for p in caso["puntos"]:
        r = p.get("respuesta_en_borrador", "")
        if not r:
            problemas += 1
            print(f"  ERROR  {p['id']} «{p['texto']}» no tiene respuesta")
        elif normal(r) not in plano:
            problemas += 1
            print(f"  ERROR  {p['id']}: la frase indicada no está en el borrador")
        else:
            print(f"  bien   {p['id']} {p['texto']}")
    if problemas:
        print(f"\n{problemas} PROBLEMA(S) POR CORREGIR")
    else:
        print("\nLISTO PARA QUE LO APRUEBE UNA PERSONA" + (f", después de mirar los {revisar} datos marcados REVISA" if revisar else ""))
    return 2 if problemas else 0


def principal():
    if len(sys.argv) != 3:
        print(__doc__)
        return 1
    return verificar(sys.argv[1], sys.argv[2])


if __name__ == "__main__":
    corre(principal)
