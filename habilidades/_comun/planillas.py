"""Lectura y escritura de planillas para las habilidades del Agentario.

Lee CSV y Excel con los formatos que se usan en Latinoamérica (1.234,56 o 1,234.56, fechas
día-mes-año) y escribe Excel con fórmulas que ya traen su valor calculado, para que también
se vean en la vista previa del teléfono.
"""
import csv
import datetime as dt
import io
import json
import re
import sys
import unicodedata
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path


class Problema(Exception):
    """Algo de los archivos o de la configuración que la persona debe resolver."""


def corre(funcion):
    """Ejecuta el programa y muestra los problemas en una línea, sin volcado técnico."""
    try:
        sys.exit(funcion() or 0)
    except Problema as e:
        print(f"PROBLEMA: {e}")
    except FileNotFoundError as e:
        print(f"PROBLEMA: no encuentro el archivo {e.filename}")
    except json.JSONDecodeError as e:
        print(f"PROBLEMA: el archivo .json está mal escrito en la línea {e.lineno}, columna {e.colno}: {e.msg}")
    except KeyError as e:
        print(f"PROBLEMA: falta el campo {e} en la configuración; revisa references/configuracion.md")
    sys.exit(2)


_carpeta = Path(".")


def ubica(ruta):
    """Busca un archivo desde donde se corre el programa y, si no está, desde la carpeta de la configuración."""
    ruta = Path(ruta)
    return _carpeta / ruta if not ruta.exists() and (_carpeta / ruta).exists() else ruta


def lee_config(ruta):
    """Lee la configuración. Las rutas que nombra se buscan desde la carpeta donde ella está."""
    global _carpeta
    _carpeta = Path(ruta).resolve().parent
    return json.loads(Path(ruta).read_text(encoding="utf-8"))


def normal(texto):
    t = unicodedata.normalize("NFD", str(texto if texto is not None else ""))
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", t).strip().lower()


# ---------- números y fechas ----------

def _limpia(v):
    t = str(v).strip().replace("\u00a0", "").replace(" ", "").replace("−", "-")
    negativo = t.startswith("(") and t.endswith(")")
    t = re.sub(r"[^\d.,\-]", "", t)
    if t.endswith("-"):
        t = "-" + t[:-1]
    if negativo and not t.startswith("-"):
        t = "-" + t
    return t


def separador_decimal(valores):
    """Deduce el separador decimal mirando todos los textos numéricos juntos.

    Devuelve (separador, seguro). «1.234» solo es ambiguo: puede ser mil doscientos o uno coma dos.
    """
    votos, dudas = set(), 0
    for v in valores:
        if not isinstance(v, str):
            continue
        t = _limpia(v).lstrip("-")
        if not re.search(r"\d", t):
            continue
        puntos, comas = t.count("."), t.count(",")
        if puntos and comas:
            votos.add("." if t.rfind(".") > t.rfind(",") else ",")
        elif puntos > 1:
            votos.add(",")
        elif comas > 1:
            votos.add(".")
        elif puntos or comas:
            s = "." if puntos else ","
            entero, _, resto = t.partition(s)
            if len(resto) == 3 and 1 <= len(entero) <= 3 and entero != "0":
                dudas += 1
                dudoso = s
            else:
                votos.add(s)
    if len(votos) > 1:
        raise Problema("el archivo mezcla números con coma decimal y con punto decimal; hay que uniformarlo antes de calcular")
    if votos:
        return votos.pop(), True
    if dudas:
        return ("," if dudoso == "." else "."), False
    return ",", True


def numero(v, decimal=","):
    """Convierte a Decimal. Vacío o guion devuelve None; un texto que no es número es un problema."""
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float, Decimal)):
        return Decimal(str(v))
    if str(v).strip() in ("", "-", "–", "—"):
        return None
    t = _limpia(v)
    t = t.replace("." if decimal == "," else ",", "").replace(decimal, ".")
    if not re.fullmatch(r"-?\d+(\.\d+)?|-?\.\d+", t):
        raise Problema(f"no pude leer «{v}» como número")
    return Decimal(t)


def fecha(v):
    if v is None or str(v).strip() == "":
        return None
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    t = str(v).strip().split("T")[0].split(" ")[0]
    m = re.fullmatch(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", t)
    if m:
        a, mes, d = map(int, m.groups())
    else:
        m = re.fullmatch(r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{2}|\d{4})", t)
        if not m:
            raise Problema(f"no pude leer «{v}» como fecha (uso día-mes-año)")
        d, mes, a = map(int, m.groups())
        a += 2000 if a < 100 else 0
    try:
        return dt.date(a, mes, d)
    except ValueError:
        raise Problema(f"la fecha «{v}» no existe si se lee como día-mes-año")


def redondea(x, decimales=0):
    return x.quantize(Decimal(1).scaleb(-decimales), rounding=ROUND_HALF_UP)


def pesos(x, decimales=0):
    """1234567.5 -> 1.234.568 (formato para mostrar en pantalla)."""
    if x is None:
        return "—"
    t = f"{redondea(Decimal(x), decimales):,.{decimales}f}"
    return t.replace(",", "·").replace(".", ",").replace("·", ".")


# ---------- lectura ----------

def _filas(ruta, hoja=None):
    ruta = ubica(ruta)
    if not ruta.exists():
        raise Problema(f"no encuentro el archivo {ruta}")
    ext = ruta.suffix.lower()
    if ext in (".csv", ".txt", ".tsv"):
        crudo = ruta.read_bytes()
        try:
            texto = crudo.decode("utf-8-sig")
        except UnicodeDecodeError:
            texto = crudo.decode("latin-1")
        primera = next((l for l in texto.splitlines() if l.strip()), "")
        sep = max(";\t,|", key=primera.count)
        return [f for f in csv.reader(io.StringIO(texto), delimiter=sep)]
    if ext in (".xlsx", ".xlsm"):
        import openpyxl
        valores = openpyxl.load_workbook(ruta, data_only=True)
        if hoja and hoja not in valores.sheetnames:
            raise Problema(f"{ruta.name} no tiene la hoja «{hoja}»; tiene: {', '.join(valores.sheetnames)}")
        h = valores[hoja] if hoja else valores.worksheets[0]
        filas = [list(f) for f in h.iter_rows(values_only=True)]
        formulas = openpyxl.load_workbook(ruta)[h.title]
        for i, fila in enumerate(formulas.iter_rows(values_only=True)):
            for j, c in enumerate(fila):
                if isinstance(c, str) and c.startswith("=") and filas[i][j] is None:
                    raise Problema(f"{ruta.name}, hoja «{h.title}»: hay fórmulas sin valor guardado (fila {i+1}). "
                                   "Ábrelo en Excel, guárdalo y vuelve a subirlo")
        return filas
    raise Problema(f"no sé leer {ruta.name}; usa .xlsx o .csv")


def tabla(ruta, columnas, hoja=None, numericas=(), fechas=()):
    """Lee las columnas pedidas. `columnas` es {nombre interno: encabezado en el archivo}.

    Busca la fila de encabezados en las primeras 30. Devuelve (filas, avisos); cada fila trae
    «_fila», su número en el archivo, para poder citarla.
    """
    columnas = {k: v for k, v in columnas.items() if v}
    filas = _filas(ruta, hoja)
    buscados = {k: normal(v) for k, v in columnas.items()}
    ubic = None
    for i, f in enumerate(filas[:30]):
        encabezados = [normal(c) for c in f]
        if all(b in encabezados for b in buscados.values()):
            ubic = (i, {k: encabezados.index(b) for k, b in buscados.items()})
            break
    if not ubic:
        vistos = next((f for f in filas if sum(c not in (None, "") for c in f) >= 2), [])
        raise Problema(f"en {Path(ruta).name} no encuentro juntas las columnas {', '.join(columnas.values())}. "
                       f"Veo: {', '.join(str(c) for c in vistos if c not in (None, ''))}")
    ini, pos = ubic
    datos = [(n + 1, f) for n, f in enumerate(filas) if n > ini and any(c not in (None, "") for c in f)]
    celda = lambda f, k: f[pos[k]] if pos[k] < len(f) else None
    numericas = [k for k in numericas if k in pos]
    dec, seguro = separador_decimal([celda(f, k) for _, f in datos for k in numericas])
    avisos = []
    if not seguro:
        ej = next(str(celda(f, k)).strip() for _, f in datos for k in numericas if re.search(r"\d[.,]\d{3}$", str(celda(f, k) or "")))
        avisos.append(f"{Path(ruta).name}: leí «{ej}» como {pesos(numero(ej, dec))}, con separador de miles. Confírmalo si no es evidente.")
    salida = []
    for n, f in datos:
        fila = {"_fila": n, "_archivo": Path(ruta).name}
        for k in pos:
            v = celda(f, k)
            try:
                fila[k] = numero(v, dec) if k in numericas else fecha(v) if k in fechas else (str(v).strip() if v is not None else "")
            except Problema as e:
                raise Problema(f"{Path(ruta).name}, fila {n}, columna «{columnas[k]}»: {e}")
        salida.append(fila)
    return salida, avisos


# ---------- escritura ----------

class Libro:
    """Excel con estilo del Agentario. Las fórmulas se guardan con su valor ya calculado."""

    def __init__(self, ruta, moneda="$"):
        import xlsxwriter
        self.wb = xlsxwriter.Workbook(str(ruta))
        base = {"font_name": "Calibri", "font_size": 11, "valign": "top"}
        f = lambda **k: self.wb.add_format({**base, **k})
        self.f = {
            "titulo": f(bold=True, font_size=16, font_color="#172240"),
            "nota": f(italic=True, font_color="#4A5675", text_wrap=True),
            "cab": f(bold=True, bg_color="#172240", font_color="#FFFFFF", text_wrap=True, border=1, border_color="#DCE4F5"),
            "texto": f(text_wrap=True, border=1, border_color="#DCE4F5"),
            "num": f(num_format="#,##0;[Red]-#,##0", border=1, border_color="#DCE4F5"),
            "dec": f(num_format="#,##0.00;[Red]-#,##0.00", border=1, border_color="#DCE4F5"),
            "pct": f(num_format="0.0%;[Red]-0.0%", border=1, border_color="#DCE4F5"),
            "fecha": f(num_format="dd-mm-yyyy", border=1, border_color="#DCE4F5"),
            "total": f(bold=True, num_format="#,##0;[Red]-#,##0", bg_color="#FFE9A8", border=1, border_color="#DCE4F5"),
            "totalt": f(bold=True, bg_color="#FFE9A8", border=1, border_color="#DCE4F5"),
            "totald": f(bold=True, num_format="#,##0.0;[Red]-#,##0.0", bg_color="#FFE9A8", border=1, border_color="#DCE4F5"),
            "totalp": f(bold=True, num_format="0.0%;[Red]-0.0%", bg_color="#FFE9A8", border=1, border_color="#DCE4F5"),
            "bien": f(bg_color="#E2F6EE", font_color="#0F7F57", text_wrap=True, border=1, border_color="#DCE4F5"),
            "ojo": f(bg_color="#FFF3CF", font_color="#7A5200", text_wrap=True, border=1, border_color="#DCE4F5"),
            "ojon": f(bg_color="#FFF3CF", font_color="#7A5200", num_format="#,##0.00", border=1, border_color="#DCE4F5"),
            "mal": f(bg_color="#FBE3E1", font_color="#B3261E", text_wrap=True, border=1, border_color="#DCE4F5"),
        }

    def hoja(self, nombre, titulo, nota="", anchos=()):
        h = self.wb.add_worksheet(nombre[:31])
        h.hide_gridlines(2)
        h.set_landscape()
        h.set_paper(9)
        h.fit_to_pages(1, 0)
        h.write(0, 0, titulo, self.f["titulo"])
        if nota:
            h.merge_range(1, 0, 1, max(len(anchos) - 1, 3), nota, self.f["nota"])
            h.set_row(1, 32)
        for i, a in enumerate(anchos):
            h.set_column(i, i, a)
        return h

    def pon(self, h, fila, col, valor, estilo="texto"):
        """valor puede ser un dato o una tupla («=fórmula», valor calculado)."""
        fmt = self.f[estilo]
        if isinstance(valor, tuple):
            v = valor[1]
            h.write_formula(fila, col, valor[0], fmt, float(v) if isinstance(v, Decimal) else v)
        elif valor is None:
            h.write_blank(fila, col, None, fmt)
        elif isinstance(valor, (dt.date, dt.datetime)):
            h.write_datetime(fila, col, dt.datetime(valor.year, valor.month, valor.day), fmt)
        elif isinstance(valor, (int, float, Decimal)):
            h.write_number(fila, col, float(valor), fmt)
        else:
            h.write_string(fila, col, str(valor), fmt)

    def fila(self, h, fila, valores, estilos="texto"):
        for c, v in enumerate(valores):
            self.pon(h, fila, c, v, estilos if isinstance(estilos, str) else estilos[c])

    def cierra(self):
        self.wb.close()
