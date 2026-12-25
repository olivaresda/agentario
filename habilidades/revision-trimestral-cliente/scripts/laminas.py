"""Dibuja las láminas de la revisión trimestral, con gráficos que se pueden editar en PowerPoint."""
import datetime as dt

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR
from pptx.util import Inches, Pt

C = lambda h: RGBColor.from_string(h)
TINTA, SUAVE, AZUL, GRIS, FONDO, LINEA, AMBAR = "172240", "4A5675", "2A62C9", "A9B4C8", "F4F7FC", "DCE4F5", "FFC233"


class Laminas:
    def __init__(self, pie):
        self.p, self.pie, self.n, self.s, self.textos = Presentation(), pie, 0, None, []
        self.p.slide_width, self.p.slide_height = Inches(13.333), Inches(7.5)

    def _nueva(self):
        # el diseño «solo título» conserva el título en el esquema de PowerPoint y para lectores de pantalla
        self.s = self.p.slides.add_slide(self.p.slide_layouts[5])
        self.n += 1

    def _texto(self, x, y, w, h, ps, tam=16, color=TINTA, negrita=False, forma=None, ancla=None):
        f = (forma or self.s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))).text_frame
        f.word_wrap = True
        if ancla:
            f.vertical_anchor = ancla
        ps = [ps] if isinstance(ps, str) else ps
        self.textos += [str(t) for t in ps]
        for i, t in enumerate(ps):
            p = f.paragraphs[0] if i == 0 else f.add_paragraph()
            r = p.add_run()
            r.text, r.font.size, r.font.bold, r.font.name, r.font.color.rgb = str(t), Pt(tam), negrita, "Calibri", C(color)
            p.space_after = Pt(tam * .45)

    def _caja(self, x, y, w, h, fondo=FONDO, linea=LINEA):
        c = self.s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        c.fill.solid()
        c.fill.fore_color.rgb = C(fondo)
        c.line.color.rgb = C(linea)
        c.shadow.inherit = False
        return c

    def _tit(self, t, x, y, w, h, tam, color):
        self.textos.append(t)
        s = self.s.shapes.title
        s.left, s.top, s.width, s.height = Inches(x), Inches(y), Inches(w), Inches(h)
        s.text_frame.word_wrap = True
        s.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        s.text_frame.text = t
        p = s.text_frame.paragraphs[0]
        p.alignment = 1
        r = p.runs[0].font
        r.size, r.bold, r.name, r.color.rgb = Pt(tam), True, "Calibri", C(color)

    def portada(self, titulo, cliente, proveedor):
        self._nueva()
        self.s.background.fill.solid()
        self.s.background.fill.fore_color.rgb = C(TINTA)
        self._tit(titulo, .9, 2.3, 11.5, 1.3, 44, "FFFFFF")
        self._texto(.9, 3.7, 11.5, .8, cliente, 28, AMBAR, True)
        self._texto(.9, 4.5, 11.5, .6, proveedor, 18, "DCE4F5")

    def titulo(self, t):
        self._nueva()
        self._tit(t, .6, .35, 12.1, 1.05, 28 if len(t) < 75 else 24, TINTA)
        self._texto(.6, 6.95, 10, .35, self.pie, 11, SUAVE)
        self._texto(12.1, 6.95, .7, .35, str(self.n), 11, SUAVE)

    def cifras(self, xs):
        w = (12.1 - .3 * (len(xs) - 1)) / len(xs)
        for i, (v, n, d) in enumerate(xs):
            x = .6 + i * (w + .3)
            self._caja(x, 1.7, w, 2.4)
            self._texto(x + .2, 1.85, w - .4, .4, n, 16, SUAVE)
            self._texto(x + .2, 2.3, w - .4, .9, v, 36 if len(v) < 14 else 28, TINTA, True)
            self._texto(x + .2, 3.35, w - .4, .5, d, 15, SUAVE)

    def parrafos(self, xs, y=1.7):
        self._texto(.6, y, 12.1, 6.7 - y, xs, 19)

    def nota(self, t):
        self._texto(.6, 6.2, 12.1, .7, t, 15 if len(t) < 190 else 13, SUAVE)

    def _graf(self, tipo, cats, series, titulo, formato):
        d = CategoryChartData(number_format=formato)
        d.categories = cats
        for n, v in series:
            d.add_series(n, v)
        self._texto(.6, 1.45, 12.1, .4, titulo, 14, SUAVE)
        g = self.s.shapes.add_chart(tipo, Inches(.6), Inches(1.85), Inches(12.1), Inches(4.3), d).chart
        g.font.size, g.font.name, g.font.color.rgb = Pt(14), "Calibri", C(SUAVE)
        g.has_title = False
        g.value_axis.visible = False
        g.value_axis.has_major_gridlines = False
        g.category_axis.format.line.color.rgb = C(GRIS)
        g.category_axis.has_major_gridlines = False
        pl = g.plots[0]
        pl.has_data_labels = True
        pl.data_labels.number_format, pl.data_labels.number_format_is_linked = formato, False
        pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
        pl.data_labels.font.size, pl.data_labels.font.color.rgb = Pt(13), C(TINTA)
        return g, pl

    def columnas(self, cats, vals, titulo, formato, tope=None):
        """Una serie: el trimestre actual en azul, los anteriores en gris."""
        g, pl = self._graf(XL_CHART_TYPE.COLUMN_CLUSTERED, cats, [(titulo, vals)], titulo, formato)
        g.has_legend = False
        pl.gap_width = 90
        g.value_axis.minimum_scale = 0 if min(vals) >= 0 else None
        g.value_axis.maximum_scale = tope * 1.12 if tope else None
        for i in range(len(vals)):
            f = pl.series[0].points[i].format.fill
            f.solid()
            f.fore_color.rgb = C(AZUL if i == len(vals) - 1 else GRIS)

    def barras(self, cats, series, titulo):
        # las barras horizontales se dibujan de abajo arriba: se invierte para leer de mayor a menor
        g, pl = self._graf(XL_CHART_TYPE.BAR_CLUSTERED, cats, series[::-1], titulo, "#,##0")
        g.category_axis.reverse_order = True
        g.has_legend = True
        g.legend.position, g.legend.include_in_layout = XL_LEGEND_POSITION.TOP, False
        g.legend.font.size = Pt(13)
        pl.gap_width, pl.overlap = 60, -5
        for s, col in zip(pl.series, (AZUL, GRIS)):
            s.format.fill.solid()
            s.format.fill.fore_color.rgb = C(col)
            s.invert_if_negative = False

    def tabla(self, cab, filas, anchos):
        t = self.s.shapes.add_table(len(filas) + 1, len(cab), Inches(.6), Inches(1.7), Inches(sum(anchos)), Inches(.5 * (len(filas) + 1))).table
        for i, a in enumerate(anchos):
            t.columns[i].width = Inches(a)
        for n, f in enumerate([cab] + filas):
            for i, x in enumerate(f):
                c = t.cell(n, i)
                c.text = str(x)
                self.textos.append(str(x))
                c.fill.solid()
                c.fill.fore_color.rgb = C(TINTA if n == 0 else "FFFFFF" if n % 2 else FONDO)
                for p in c.text_frame.paragraphs:
                    for r in p.runs:
                        r.font.size, r.font.name, r.font.bold, r.font.color.rgb = Pt(15), "Calibri", n == 0, C("FFFFFF" if n == 0 else TINTA)

    def dos(self, a, xs, b, ys):
        alto = min(4.9, 1.3 + .8 * max(len(xs), len(ys)))
        for x, t, zs in ((.6, a, xs), (6.8, b, ys)):
            self._caja(x, 1.7, 5.9, alto)
            self._texto(x + .25, 1.85, 5.4, .5, t, 22, TINTA, True)
            self._texto(x + .25, 2.5, 5.4, 4, ["• " + z for z in zs], 17)

    def propuestas(self, xs):
        for i, (t, d, imp, sup, nec) in enumerate(xs):
            x = .6 + i * 4.1
            self._caja(x, 1.55, 3.9, 4.55)
            self._texto(x + .15, 1.62, 3.6, .8, f"{i + 1}. {t}", 18, TINTA, True)
            self._texto(x + .15, 2.45, 3.6, 1.3, d, 14)
            self._texto(x + .15, 3.75, 3.6, .4, imp, 15, AZUL, True)
            self._texto(x + .15, 4.1, 3.6, .9, sup, 13, SUAVE)
            self._texto(x + .15, 5.05, 3.6, .95, "De ustedes: " + nec, 14)

    def guarda(self, ruta, titulo, autor):
        k, hoy = self.p.core_properties, dt.datetime.now()
        k.title, k.author, k.last_modified_by, k.comments, k.created, k.modified = titulo, autor, autor, "", hoy, hoy
        self.p.save(ruta)
