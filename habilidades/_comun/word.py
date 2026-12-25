"""Documentos Word breves y ordenados, y la comprobación de que quepan en una página."""
import shutil
import subprocess
import tempfile
from pathlib import Path

import docx
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

COLOR = {"rojo": ("FDE3E1", "A32018"), "amarillo": ("FFF3CF", "7A5200"), "verde": ("E2F6EE", "0F7F57"), "gris": ("EEF1F6", "4A5675")}


def _fondo(celda, hexa):
    s = OxmlElement("w:shd")
    s.set(qn("w:val"), "clear")
    s.set(qn("w:fill"), hexa)
    celda._tc.get_or_add_tcPr().append(s)


class Doc:
    def __init__(self, titulo, nota="", cuerpo=10):
        self.d, self.cuerpo, self.refs = docx.Document(), cuerpo, []
        self.d.core_properties.author, self.d.core_properties.comments = "", ""
        s = self.d.sections[0]
        s.page_width, s.page_height = Cm(21.59), Cm(27.94)
        s.left_margin = s.right_margin = Cm(2)
        s.top_margin = s.bottom_margin = Cm(1.6)
        n = self.d.styles["Normal"]
        n.font.name, n.font.size = "Calibri", Pt(cuerpo)
        n.paragraph_format.space_after, n.paragraph_format.space_before = Pt(3), Pt(0)
        self._linea(titulo, 17, True, "172240", 1)
        if nota:
            self._linea(nota, 9, False, "4A5675", 5)

    def _linea(self, t, tam, negrita, color, despues, antes=0):
        p = self.d.add_paragraph()
        r = p.add_run(t)
        r.bold, r.font.size, r.font.color.rgb = negrita, Pt(tam), RGBColor.from_string(color)
        p.paragraph_format.space_after, p.paragraph_format.space_before = Pt(despues), Pt(antes)
        return p

    def h(self, t):
        self._linea(t, 12, True, "172240", 2, 7).paragraph_format.keep_with_next = True

    def p(self, t, fuente="", negrita=""):
        p = self.d.add_paragraph()
        if negrita:
            p.add_run(negrita + " ").bold = True
        self._con_fuente(p, t, fuente)

    def num(self, f):
        """Número de la fuente en la lista del final: «[1, 3]»."""
        ns = []
        for x in filter(None, f.split("; ")):
            if x not in self.refs:
                self.refs.append(x)
            ns.append(str(self.refs.index(x) + 1))
        return f"[{', '.join(ns)}]" if ns else ""

    def fuentes(self):
        if self.refs:
            self._linea("Fuentes: " + "; ".join(f"[{i}] {x}" for i, x in enumerate(self.refs, 1)), 8, False, "6B7690", 0, 8)

    def lista(self, items, numerada=False):
        """Cada ítem es un texto o (texto, fuente)."""
        for x in items:
            t, f = (x, "") if isinstance(x, str) else x
            p = self.d.add_paragraph(style="List Number" if numerada else "List Bullet")
            p.paragraph_format.space_after = Pt(2)
            self._con_fuente(p, t, f)

    def _con_fuente(self, p, t, f):
        p.add_run(t)
        if f:
            r = p.add_run(" " + self.num(f))
            r.font.size, r.font.color.rgb = Pt(self.cuerpo - 2), RGBColor.from_string("6B7690")

    def tabla(self, cab, filas, anchos, color=None):
        """`color`: función (fila, columna) -> rojo, amarillo, verde, gris o None."""
        t = self.d.add_table(rows=1, cols=len(cab))
        t.style, t.alignment, t.autofit = "Table Grid", WD_TABLE_ALIGNMENT.CENTER, False
        for col, a in zip(t.columns, anchos):
            col.width = Cm(a)
        for i, x in enumerate(cab):
            self._celda(t.rows[0].cells[i], x, anchos[i], True, "FFFFFF")
            _fondo(t.rows[0].cells[i], "172240")
        rep = OxmlElement("w:tblHeader")
        t.rows[0]._tr.get_or_add_trPr().append(rep)
        for n, f in enumerate(filas):
            cs = t.add_row().cells
            for i, x in enumerate(f):
                c = COLOR.get(color(n, i) if color else None)
                self._celda(cs[i], "" if x is None else str(x), anchos[i], False, c[1] if c else "000000")
                if c:
                    _fondo(cs[i], c[0])
        self.d.add_paragraph().paragraph_format.space_after = Pt(1)

    def _celda(self, c, t, ancho, negrita, color):
        c.width = Cm(ancho)
        p = c.paragraphs[0]
        p.paragraph_format.space_after = Pt(1)
        r = p.add_run(t)
        r.bold, r.font.size, r.font.color.rgb = negrita, Pt(self.cuerpo - 1), RGBColor.from_string(color)

    def guarda(self, ruta, paginas=1):
        self.d.save(ruta)
        n = cuenta_paginas(ruta)
        print(f"Documento guardado en {ruta}" + (f" ({n} página{'s' if n != 1 else ''})" if n else ". No pude contar las páginas: ábrelo y comprueba que no se pase"))
        if n and n > paginas:
            print(f"AVISO: ocupa {n} páginas y debería ocupar {paginas}. Acorta: quita lo que no cambia ninguna decisión.")
        return n


def cuenta_paginas(ruta):
    """Páginas reales, si el equipo tiene LibreOffice; si no, None."""
    s = shutil.which("soffice") or shutil.which("libreoffice")
    if not s:
        return None
    try:
        with tempfile.TemporaryDirectory() as d:
            subprocess.run([s, "--headless", f"-env:UserInstallation=file://{d}/perfil", "--convert-to", "pdf", "--outdir", d, str(ruta)], capture_output=True, timeout=90, check=True)
            import pdfplumber
            with pdfplumber.open(Path(d) / (Path(ruta).stem + ".pdf")) as p:
                return len(p.pages)
    except Exception:  # contar páginas es una ayuda: si falla, no detiene el trabajo
        return None
