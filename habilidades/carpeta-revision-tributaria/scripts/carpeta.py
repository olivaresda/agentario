"""Ordena la carpeta de revisión: qué documento respalda cada línea, qué falta y qué cambió.

  python carpeta.py inventario carpeta_documentos trabajo
  python carpeta.py revisar    trabajo carpeta.json
  python carpeta.py planilla   trabajo carpeta.json salida.xlsx
"""
import hashlib
import json
import sys
from decimal import Decimal
from pathlib import Path

from documentos import SIN_TEXTO, comprime, numeros_en, paginas_de
from planillas import Libro, Problema, corre, fecha, lee_config, pesos, tabla

D = lambda x: Decimal(str(x))
lista = lambda x: [x] if isinstance(x, str) else list(x or [])
CERO = Decimal(0)
IMAGEN = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".tif", ".tiff"}


def inventario(carpeta, trabajo):
    trabajo = Path(trabajo)
    trabajo.mkdir(parents=True, exist_ok=True)
    if not Path(carpeta).is_dir():
        raise Problema(f"no encuentro la carpeta {carpeta}")
    docs, huellas = [], {}
    # el nombre más corto primero: «factura.pdf» es el original y «factura (1).pdf» la copia
    for f in sorted((p for p in Path(carpeta).rglob("*") if p.is_file() and not p.name.startswith((".", "~$"))), key=lambda p: (len(p.name), str(p))):
        nombre = str(f.relative_to(carpeta))
        d = {"archivo": nombre, "igual_a": None, "paginas": [], "nota": ""}
        h = hashlib.sha256(f.read_bytes()).hexdigest()
        d["igual_a"] = huellas.get(h)
        huellas.setdefault(h, nombre)
        if f.suffix.lower() in IMAGEN:
            d["paginas"], d["nota"] = [{"lugar": "imagen", "texto": ""}], "imagen: hay que mirarla"
        else:
            try:
                d["paginas"] = [{"lugar": l, "texto": t} for l, t in paginas_de(f)]
            except Problema as e:
                d["nota"] = f"sin leer: {e}"
            except Exception as e:  # archivo dañado o con clave: se informa y se sigue con los demás
                d["nota"] = f"sin leer: {type(e).__name__} (puede estar dañado o tener clave)"
            vacias = [p["lugar"] for p in d["paginas"] if len(p["texto"].strip()) < SIN_TEXTO]
            if vacias:
                d["nota"] = f"sin texto en {', '.join(vacias)}: hay que mirarlo como imagen"
        docs.append(d)
        print(f"  {nombre}: {len(d['paginas'])} página(s) o tramos" + (f". {d['nota']}" if d["nota"] else "") + (f". Idéntico a {d['igual_a']}" if d["igual_a"] else ""))
    if not docs:
        raise Problema("la carpeta está vacía")
    (trabajo / "documentos.json").write_text(json.dumps(docs, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(docs)} documentos. Lee {trabajo / 'documentos.json'} completo antes de asociar nada.")


def revisa(docs, c):
    paginas = {(d["archivo"], p["lugar"]): p["texto"] for d in docs for p in d["paginas"]}
    repetido = {d["archivo"]: d["igual_a"] for d in docs if d["igual_a"]}
    tol, desde, hasta = D(c.get("tolerancia", 1)), fecha(c["periodo"]["desde"]), fecha(c["periodo"]["hasta"])
    um = c.get("cambio_relevante", {"monto": 0, "porcentaje": 20})
    errores, filas, usados, veces = [], [], set(), {}
    for l in c["lineas"]:
        nombre = f"{l['linea']} {l['concepto']}"
        obs, a_ojo, suma = [], [], CERO
        for s in l.get("respaldos", []):
            lugar, doc = (s["archivo"], s["lugar"]), f"{s['archivo']}, {s['lugar']}"
            usados.add(s["archivo"])
            if lugar not in paginas:
                hay = [l for a, l in paginas if a == s["archivo"]]
                errores.append(f"{nombre}: no existe {doc}" + (f". Ese archivo tiene: {', '.join(hay[:8])}" if hay else ""))
                continue
            if s["archivo"] in repetido:
                obs.append(f"{s['archivo']} es copia idéntica de {repetido[s['archivo']]}")
            m = D(s["monto"])
            texto = paginas[lugar]
            if not s.get("fecha") and not s.get("anual"):
                errores.append(f"{nombre}: {doc} no trae «fecha». Anota la del gasto o ingreso, o «anual»: true si el documento resume todo el período")
            if len(texto.strip()) < SIN_TEXTO:
                a_ojo.append(f"{doc}: {pesos(m)}")
                if not s.get("transcripcion"):
                    errores.append(f"{nombre}: {doc} es una imagen. Míralo sin pensar en el borrador y copia en «transcripcion» la frase exacta donde está la cifra")
                elif abs(m) not in numeros_en(s["transcripcion"]):
                    errores.append(f"{nombre}: {pesos(m)} no es la cifra que transcribiste de {doc}: «{s['transcripcion']}»")
            else:
                if abs(m) not in numeros_en(texto) and not s.get("calculo"):
                    errores.append(f"{nombre}: {pesos(m, 2 if m % 1 else 0)} no aparece en {doc}. Si es una suma de varias cifras, explica cuáles en «calculo»")
                if s.get("cita") and comprime(s["cita"]) not in comprime(texto):
                    errores.append(f"{nombre}: la cita no aparece tal cual en {doc}")
            if s.get("calculo"):
                obs.append(f"cifra calculada, comprobar: {s['calculo']}")
            f = fecha(s.get("fecha"))
            if f and not desde <= f <= hasta:
                obs.append(f"{doc} tiene fecha {f:%d-%m-%Y}, fuera del período")
            veces.setdefault((*lugar, m), []).append(nombre)
            suma += m * int(s.get("signo", 1))
        monto = D(l["monto"])
        dif = monto - suma
        if not l.get("respaldos"):
            estado = "sin respaldo" if monto else "en cero"
        elif abs(dif) > tol:
            estado = "no calza"
            obs.insert(0, f"los documentos suman {pesos(suma)} y la línea dice {pesos(monto)}")
        else:
            estado = "con observaciones" if obs or a_ojo else "respaldada"
        ant = None if l.get("anterior") is None else D(l["anterior"])
        cambio = None
        if ant is not None:
            pct = (monto - ant) / abs(ant) * 100 if ant else None
            if abs(monto - ant) >= D(um["monto"]) and (pct is None and monto or pct is not None and abs(pct) >= D(um["porcentaje"])):
                cambio = f"{pesos(monto - ant)}" + (f" ({pesos(pct, 0)}%)" if pct is not None else " (el año anterior estaba en cero)")
        if estado in ("sin respaldo", "no calza") and not l.get("pedir") and not l.get("aclarar"):
            errores.append(f"{nombre}: está «{estado}»; indica en «pedir» qué debe enviar el cliente o en «aclarar» qué debe resolver quien revisa")
        filas.append({"l": l, "monto": monto, "suma": suma, "estado": estado, "obs": obs, "a_ojo": a_ojo, "ant": ant, "cambio": cambio})
    for (a, lu, m), ls in veces.items():
        if len(set(ls)) > 1:
            for f in filas:
                if f"{f['l']['linea']} {f['l']['concepto']}" in ls:
                    f["obs"].append(f"{a}, {lu}: {pesos(m)} respalda más de una línea ({', '.join(sorted(set(ls)))}); puede estar contado dos veces")
                    f["estado"] = "con observaciones" if f["estado"] == "respaldada" else f["estado"]
    # una cifra que respalda una línea y también figura en el documento de otra puede estar sumada en las dos
    for f in filas:
        for s in f["l"].get("respaldos", []):
            for g in filas:
                for t in g["l"].get("respaldos", []) if g is not f else []:
                    if (s["archivo"], s["lugar"]) != (t["archivo"], t["lugar"]) and D(s["monto"]) >= 1000 and D(s["monto"]) != D(t["monto"]) and abs(D(s["monto"])) in numeros_en(paginas.get((t["archivo"], t["lugar"]), "")):
                        f["obs"].append(f"{pesos(D(s['monto']))} también figura en {t['archivo']}, {t['lugar']}, que respalda {g['l']['linea']} {g['l']['concepto']}: revisa si se contó dos veces")
                        g["obs"].append(f"{t['archivo']}, {t['lugar']} incluye {pesos(D(s['monto']))}, que ya respalda {f['l']['linea']} {f['l']['concepto']}: revisa si se contó dos veces")
                        for x in (f, g):
                            x["estado"] = "con observaciones" if x["estado"] == "respaldada" else x["estado"]
    nombres = {d["archivo"] for d in docs}
    for l in c["lineas"]:
        for a in l.get("contexto", {}):
            usados.add(a)
            if a not in nombres:
                errores.append(f"{l['linea']} {l['concepto']}: no existe {a}")
    usados.update(repetido)
    b = c.get("borrador")
    if b:
        fs, _ = tabla(b["archivo"], {k: b.get(k) for k in ("linea", "monto", "anterior")}, b.get("hoja"), numericas=("monto", "anterior"))
        papel = {str(x["linea"]).strip(): x for x in fs if x["linea"] not in (None, "")}
        for l in c["lineas"]:
            x = papel.pop(str(l["linea"]), None)
            if x is None:
                errores.append(f"la línea {l['linea']} no está en {b['archivo']}")
                continue
            for k in ("monto", "anterior"):
                if x.get(k) is not None and l.get(k) is not None and x[k] != D(l[k]):
                    errores.append(f"{l['linea']} {l['concepto']}: «{k}» dice {pesos(D(l[k]))} y {b['archivo']} dice {pesos(x[k])}")
        for k in papel:
            errores.append(f"falta la línea {k} de {b['archivo']}")
    apartados = c.get("documentos_apartados", {})
    sueltos = [d["archivo"] for d in docs if d["archivo"] not in usados and d["archivo"] not in apartados]
    return errores, filas, sueltos


def abre(trabajo, ruta):
    c = lee_config(ruta)
    return json.loads((Path(trabajo) / "documentos.json").read_text(encoding="utf-8")), c


def muestra(filas, sueltos):
    n = {}
    for f in filas:
        n[f["estado"]] = n.get(f["estado"], 0) + 1
        if f["estado"] not in ("respaldada", "en cero"):
            print(f"  {f['estado'].upper()}: {f['l']['linea']} {f['l']['concepto']}, {pesos(f['monto'])}. " + "; ".join(f["obs"] + [f"comprobar a ojo {x}" for x in f["a_ojo"]] + [f"pedir: {x}" for x in lista(f["l"].get("pedir"))] + [f"aclarar: {x}" for x in lista(f["l"].get("aclarar"))]))
    for f in filas:
        if f["cambio"]:
            print(f"  CAMBIÓ: {f['l']['linea']} {f['l']['concepto']}, {f['cambio']} contra el año anterior. " + (f["l"].get("explicacion_cambio") or "Sin explicación."))
    for s in sueltos:
        print(f"  SIN USAR: {s}. Asócialo a una línea o anótalo en «documentos_apartados» con el motivo.")
    print("Líneas: " + ", ".join(f"{v} {k}" for k, v in n.items()))


def revisar(trabajo, ruta):
    docs, c = abre(trabajo, ruta)
    errores, filas, sueltos = revisa(docs, c)
    for e in errores:
        print("ERROR:", e)
    muestra(filas, sueltos)
    if errores or sueltos:
        return 2
    print("SIN ERRORES DE ARMADO. Que una cifra esté respaldada no significa que esté bien declarada: eso lo decide quien revisa.")


def planilla(trabajo, ruta, salida):
    docs, c = abre(trabajo, ruta)
    errores, filas, sueltos = revisa(docs, c)
    if errores:
        raise Problema("la carpeta tiene errores; corre «revisar» y corrígelos primero")
    L = Libro(salida)
    color = {"respaldada": "bien", "con observaciones": "ojo", "no calza": "mal", "sin respaldo": "mal", "en cero": "texto"}
    h = L.hoja("Líneas", f"Carpeta de revisión: {c['cliente']}, {c['periodo']['nombre']}", "Ordena y verifica respaldos. No es asesoría tributaria ni reemplaza a quien revisa.", (9, 34, 16, 16, 14, 18, 44, 50, 16, 34))
    L.fila(h, 3, ["Línea", "Concepto", "Borrador", "Respaldado", "Diferencia", "Estado", "Documentos", "Observaciones", "Año anterior", "Explicación del cambio"], "cab")
    for i, f in enumerate(filas):
        l, q = f["l"], 5 + i
        L.fila(h, 4 + i, [l["linea"], l["concepto"], f["monto"], f["suma"], (f"=C{q}-D{q}", f["monto"] - f["suma"]), f["estado"], "\n".join(f"{s['archivo']}, {s['lugar']}: {pesos(D(s['monto']))}" for s in l.get("respaldos", [])),
                          "\n".join(f["obs"] + [f"Comprobar a ojo: {x}" for x in f["a_ojo"]]), f["ant"], (f"{f['cambio']}. {l.get('explicacion_cambio') or 'Sin explicación'}") if f["cambio"] else ""],
               ["texto", "texto", "num", "num", "num", color[f["estado"]], "texto", "texto", "num", "ojo" if f["cambio"] and not l.get("explicacion_cambio") else "texto"])
    h.freeze_panes(4, 2)
    h = L.hoja("Faltantes", "Qué pedir al cliente", "", (6, 60, 34, 16, 14))
    L.fila(h, 3, ["N.º", "Documento o aclaración", "Para la línea", "Monto en duda", "Recibido"], "cab")
    ped = [(x, f"{f['l']['linea']} {f['l']['concepto']}", abs(f["monto"] - f["suma"]) or None) for f in filas for x in lista(f["l"].get("pedir"))] + [(x, "General", None) for x in lista(c.get("pedir_general"))]
    for i, p in enumerate(ped):
        L.fila(h, 4 + i, [i + 1, p[0], p[1], p[2], ""], ["num", "texto", "texto", "num", "texto"])
    h = L.hoja("Decide quien revisa", "Temas de criterio", "La habilidad los señala; no los resuelve.", (80, 34))
    L.fila(h, 3, ["Tema", "Línea"], "cab")
    for i, x in enumerate([{"tema": x, "linea": f"{l['linea']} {l['concepto']}"} for l in c["lineas"] for x in lista(l.get("aclarar"))] + c.get("criterio", []) or [{"tema": "Ninguno anotado"}]):
        L.fila(h, 4 + i, [x["tema"], x.get("linea", "")])
    h = L.hoja("Documentos", "Todo lo que hay en la carpeta", "", (48, 12, 50, 50))
    L.fila(h, 3, ["Archivo", "Páginas", "Respalda", "Nota"], "cab")
    for i, d in enumerate(docs):
        r = [f"{f['l']['linea']} {f['l']['concepto']}" for f in filas if any(s["archivo"] == d["archivo"] for s in f["l"].get("respaldos", []))]
        r += [f"{l['linea']} {l['concepto']} (contexto: {l['contexto'][d['archivo']]})" for l in c["lineas"] if d["archivo"] in l.get("contexto", {})]
        leida = [s["transcripcion"] for l in c["lineas"] for s in l.get("respaldos", []) if s["archivo"] == d["archivo"] and s.get("transcripcion")]
        nota = "; ".join(x for x in (f"imagen, se leyó: «{leida[0]}»" if leida else d["nota"], f"copia idéntica de {d['igual_a']}" if d["igual_a"] else "", c.get("documentos_apartados", {}).get(d["archivo"], ""), "sin usar" if d["archivo"] in sueltos else "") if x)
        L.fila(h, 4 + i, [d["archivo"], len(d["paginas"]), ", ".join(dict.fromkeys(r)), nota], ["texto", "num", "texto", "ojo" if nota else "texto"])
    L.cierra()
    muestra(filas, sueltos)
    print(f"Planilla guardada en {salida}")


def principal():
    a = sys.argv[1:]
    if len(a) == 3 and a[0] == "inventario":
        return inventario(a[1], a[2])
    if len(a) == 3 and a[0] == "revisar":
        return revisar(a[1], a[2])
    if len(a) == 4 and a[0] == "planilla":
        return planilla(*a[1:])
    print(__doc__)
    return 1


if __name__ == "__main__":
    corre(principal)
