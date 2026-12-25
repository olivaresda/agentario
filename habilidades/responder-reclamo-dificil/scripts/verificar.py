"""Compara un borrador de respuesta con los hechos comprobados del caso.

  python verificar.py caso.json borrador.md
"""
import re
import sys
from pathlib import Path

from planillas import Problema, corre, lee_config, normal
from textos import coincide, datos, dias_de_semana

# futuro en nosotros («devolveremos», «haremos»), en tercera persona («irá», «recibirá») y verbos de compromiso
PROMESAS = re.compile(
    r"\b(\w{2,}[aei]?remos|recibira[s]?|ira a|se (?:hara|realizara|depositara|abonara|entregara)\w*|garantiz\w+|asegur\w+|comprom[ei]t\w+|"
    r"devoluci\w+|devolver\w*|reembols\w+|compens\w+|descuent\w+|repo(?:ner|ndr|sici)\w*|reemplaz\w+|regal\w+|sin costo|gratis|gratuit\w+|"
    r"no volvera a|nunca mas|a mas tardar|le (?:dare|pagare|enviare|ofrezco|devolvere)|dentro de \w+ dias?)\b")
CULPAS = re.compile(r"\b(nuestra culpa|fue un error nuestro|negligencia|somos responsables|asumimos la responsabilidad|admitimos|reconocemos|reconozco|disculp\w+|perdon|fallamos|le falle|nuestro error|no (?:tengo|tenemos|hay) registro|no le (?:contestamos|avisamos))\b")
# cuando el dato se presenta como versión del cliente, no como hecho
VERSION = re.compile(r"\b(usted (?:nos )?(?:dice|indica|menciona|senala|cuenta|pide|calcula)|segun usted|su (?:correo|mensaje|reclamo) (?:dice|indica|menciona|senala))\b")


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
