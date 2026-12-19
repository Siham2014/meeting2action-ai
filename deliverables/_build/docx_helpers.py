"""Aides python-docx : styles académiques, légendes SEQ, renvois REF, TOC, tableaux, encadrés."""
from docx import Document
from docx.shared import Pt, Cm, RGBColor, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn, nsdecls
from docx.oxml import parse_xml, OxmlElement
import copy

NAVY = RGBColor(0x0B, 0x1F, 0x44)
BLUE = RGBColor(0x1D, 0x4E, 0xD8)
GREY = RGBColor(0x47, 0x55, 0x69)
FONT = "Calibri"


def set_cell_bg(cell, hex_):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), hex_)
    tcPr.append(shd)


def set_cell_borders(cell, color="BFD0EA", sz=4):
    tcPr = cell._tc.get_or_add_tcPr()
    b = OxmlElement("w:tcBorders")
    for e in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{e}")
        el.set(qn("w:val"), "single"); el.set(qn("w:sz"), str(sz)); el.set(qn("w:color"), color)
        b.append(el)
    tcPr.append(b)


def cell_margins(table, top=40, bottom=40, left=70, right=70):
    tblPr = table._tbl.tblPr
    m = OxmlElement("w:tblCellMar")
    for k, v in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        el = OxmlElement(f"w:{k}"); el.set(qn("w:w"), str(v)); el.set(qn("w:type"), "dxa"); m.append(el)
    tblPr.append(m)


def add_field(par, instr, cached="", bold=None, size=None, color=None):
    """Insère un champ Word complexe (begin / instr / separate / résultat / end)."""
    def mk(kind):
        r = par.add_run()
        if bold is not None: r.bold = bold
        if size: r.font.size = Pt(size)
        if color: r.font.color.rgb = color
        fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), kind)
        if kind == "begin": fc.set(qn("w:dirty"), "true")
        r._r.append(fc)
        return r
    mk("begin")
    r = par.add_run();
    if size: r.font.size = Pt(size)
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = f" {instr} "; r._r.append(it)
    mk("separate")
    rr = par.add_run(cached)
    if bold is not None: rr.bold = bold
    if size: rr.font.size = Pt(size)
    if color: rr.font.color.rgb = color
    mk("end")


class Report:
    def __init__(self):
        self.doc = Document()
        self.figs = {}     # key -> n
        self.tabs = {}
        self._bm = 100
        self.fig_n = 0
        self.tab_n = 0
        self._styles()
        self._page()

    # ---------- configuration ----------
    def _page(self):
        s = self.doc.sections[0]
        s.page_width, s.page_height = Cm(21.0), Cm(29.7)
        s.left_margin = s.right_margin = Cm(2.3)
        s.top_margin, s.bottom_margin = Cm(2.4), Cm(2.2)
        s.header_distance, s.footer_distance = Cm(1.1), Cm(1.0)

    def _styles(self):
        st = self.doc.styles
        n = st["Normal"]
        n.font.name = FONT; n.font.size = Pt(11)
        n.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        pf = n.paragraph_format
        pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pf.space_after = Pt(6); pf.line_spacing = 1.15
        pf.widow_control = True
        def head(name, size, color, before, after, bold=True, keep=True):
            h = st[name]
            h.font.name = FONT; h.font.size = Pt(size); h.font.bold = bold; h.font.color.rgb = color
            h.element.rPr.rFonts.set(qn("w:eastAsia"), FONT); h.element.rPr.rFonts.set(qn("w:ascii"), FONT); h.element.rPr.rFonts.set(qn("w:hAnsi"), FONT)
            h.paragraph_format.space_before = Pt(before); h.paragraph_format.space_after = Pt(after)
            h.paragraph_format.keep_with_next = keep
            h.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
            return h
        h1 = head("Heading 1", 20, NAVY, 0, 14)
        h1.paragraph_format.page_break_before = True
        head("Heading 2", 14, BLUE, 14, 5)
        head("Heading 3", 11.5, NAVY, 9, 3)
        cap = st["Caption"]
        cap.font.name = FONT; cap.font.size = Pt(9.5); cap.font.bold = True; cap.font.italic = False
        cap.font.color.rgb = NAVY
        cap.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap.paragraph_format.space_before = Pt(3); cap.paragraph_format.space_after = Pt(10)
        cap.paragraph_format.keep_with_next = False
        for name in ("TOC 1", "TOC 2", "TOC 3", "Table of Figures"):
            try:
                t = st[name]
                t.font.name = FONT; t.font.size = Pt(10.5 if name != "TOC 3" else 10)
                t.paragraph_format.space_after = Pt(2); t.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
            except KeyError:
                pass
        from docx.enum.style import WD_STYLE_TYPE
        c = st.add_style("CodeBlock", WD_STYLE_TYPE.PARAGRAPH)
        c.base_style = st["Normal"]
        c.font.name = "Consolas"; c.font.size = Pt(8.3)
        c.element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
        c.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        c.paragraph_format.space_after = Pt(0); c.paragraph_format.line_spacing = 1.0
        c.paragraph_format.left_indent = Cm(0.3)
        q = st.add_style("Encart", WD_STYLE_TYPE.PARAGRAPH)
        q.base_style = st["Normal"]; q.font.size = Pt(10)
        q.paragraph_format.left_indent = Cm(0.4); q.paragraph_format.right_indent = Cm(0.4)
        q.paragraph_format.space_after = Pt(6)
        b = st.add_style("Puce", WD_STYLE_TYPE.PARAGRAPH)
        b.base_style = st["Normal"]
        b.paragraph_format.left_indent = Cm(0.75); b.paragraph_format.first_line_indent = Cm(-0.4)
        b.paragraph_format.space_after = Pt(2.5)

    # ---------- texte ----------
    def h1(self, t, page_break=True):
        p = self.doc.add_heading(t, level=1)
        p.paragraph_format.page_break_before = page_break
        return p

    def h2(self, t): return self.doc.add_heading(t, level=2)
    def h3(self, t): return self.doc.add_heading(t, level=3)

    def p(self, text="", style=None, align=None, bold=False, italic=False, size=None, color=None, after=None, keep=False):
        par = self.doc.add_paragraph(style=style)
        if text: self._rich(par, text, bold, italic, size, color)
        if align is not None: par.alignment = align
        if after is not None: par.paragraph_format.space_after = Pt(after)
        if keep: par.paragraph_format.keep_with_next = True
        return par

    def _rich(self, par, text, bold=False, italic=False, size=None, color=None):
        """Mini-balisage : **gras**, _italique_ (tirets bas encadrés d'espaces), `code`."""
        import re
        for tok in re.split(r"(\*\*[^*]+\*\*|`[^`]+`|\{\{[^}]+\}\})", text):
            if not tok: continue
            if tok.startswith("**"):
                r = par.add_run(tok[2:-2]); r.bold = True
            elif tok.startswith("`"):
                r = par.add_run(tok[1:-1]); r.font.name = "Consolas"; r.font.size = Pt((size or 11) - 1.5)
                r._r.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "Consolas")
                r.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)
            elif tok.startswith("{{"):          # renvoi : {{fig:key}} ou {{tab:key}}
                kind, key = tok[2:-2].split(":")
                self._ref(par, kind, key); continue
            else:
                r = par.add_run(tok)
                if bold: r.bold = True
            if bold: r.bold = True
            if italic: r.italic = True
            if size and not tok.startswith("`"): r.font.size = Pt(size)
            if color: r.font.color.rgb = color

    def bullets(self, items, style="Puce"):
        for it in items:
            par = self.doc.add_paragraph(style=style)
            par.add_run("•  ")
            self._rich(par, it)
            par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    def callout(self, title, text, fill="E8F0FE", edge="1D4ED8"):
        t = self.doc.add_table(rows=1, cols=1)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        c = t.rows[0].cells[0]
        set_cell_bg(c, fill)
        tcPr = c._tc.get_or_add_tcPr()
        b = OxmlElement("w:tcBorders")
        for e, sz in (("left", 24), ("top", 4), ("bottom", 4), ("right", 4)):
            el = OxmlElement(f"w:{e}"); el.set(qn("w:val"), "single"); el.set(qn("w:sz"), str(sz)); el.set(qn("w:color"), edge); b.append(el)
        tcPr.append(b)
        cell_margins(t, 70, 70, 140, 120)
        par = c.paragraphs[0]; par.style = self.doc.styles["Encart"]
        r = par.add_run(title + " — "); r.bold = True; r.font.color.rgb = NAVY; r.font.size = Pt(10)
        self._rich(par, text, size=10)
        par.paragraph_format.space_after = Pt(0)
        self.doc.add_paragraph().paragraph_format.space_after = Pt(2)

    def code(self, text, caption=None):
        t = self.doc.add_table(rows=1, cols=1); t.alignment = WD_TABLE_ALIGNMENT.CENTER
        c = t.rows[0].cells[0]; set_cell_bg(c, "F4F6FA"); set_cell_borders(c, "CBD5E1", 4); cell_margins(t, 60, 60, 120, 100)
        first = True
        for line in text.strip("\n").split("\n"):
            par = c.paragraphs[0] if first else c.add_paragraph()
            first = False
            par.style = self.doc.styles["CodeBlock"]
            par.add_run(line if line else " ")
        if caption:
            self.p(caption, italic=True, size=9, align=WD_ALIGN_PARAGRAPH.CENTER, color=GREY, after=8)
        else:
            self.doc.add_paragraph().paragraph_format.space_after = Pt(2)

    # ---------- figures / tableaux ----------
    def _bookmark(self, par, name, runs_start_idx=None):
        self._bm += 1
        s = OxmlElement("w:bookmarkStart"); s.set(qn("w:id"), str(self._bm)); s.set(qn("w:name"), name)
        e = OxmlElement("w:bookmarkEnd"); e.set(qn("w:id"), str(self._bm))
        return s, e

    def _caption(self, label, key, text, store, n):
        par = self.doc.add_paragraph(style="Caption")
        s, e = self._bookmark(par, f"_Ref_{label}_{key}")
        par._p.append(s)
        par.add_run(f"{label} ")
        add_field(par, f"SEQ {label} \\* ARABIC", str(n), bold=True)
        par._p.append(e)
        par.add_run(" — " + text)
        return par

    def fig(self, path, key, caption, width_cm=16.0, source=None):
        self.fig_n += 1; self.figs[key] = self.fig_n
        par = self.doc.add_paragraph(); par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        par.paragraph_format.keep_with_next = True; par.paragraph_format.space_after = Pt(2)
        par.add_run().add_picture(path, width=Cm(width_cm))
        cp = self._caption("Figure", key, caption + (f" (source : {source})" if source else ""), self.figs, self.fig_n)

    def table(self, key, caption, header, rows, widths=None, size=9, first_col_bold=False, align_center_cols=(), zebra=True, hdr_fill="0B1F44"):
        self.tab_n += 1; self.tabs[key] = self.tab_n
        cp = self._caption("Tableau", key, caption, self.tabs, self.tab_n)
        cp.paragraph_format.keep_with_next = True
        cp.paragraph_format.space_after = Pt(3)
        t = self.doc.add_table(rows=1, cols=len(header)); t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        cell_margins(t)
        for i, h in enumerate(header):
            c = t.rows[0].cells[i]; set_cell_bg(c, hdr_fill); set_cell_borders(c, hdr_fill)
            par = c.paragraphs[0]; par.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = par.add_run(h); r.bold = True; r.font.size = Pt(size); r.font.color.rgb = RGBColor(255, 255, 255)
            par.paragraph_format.space_after = Pt(0)
            c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        trPr = t.rows[0]._tr.get_or_add_trPr(); th = OxmlElement("w:tblHeader"); th.set(qn("w:val"), "true"); trPr.append(th)
        for ri, row in enumerate(rows):
            cells = t.add_row().cells
            cs = OxmlElement("w:cantSplit"); t.rows[-1]._tr.get_or_add_trPr().append(cs)
            for i, v in enumerate(row):
                c = cells[i]; set_cell_borders(c)
                if zebra and ri % 2 == 1: set_cell_bg(c, "F3F7FD")
                par = c.paragraphs[0]; par.paragraph_format.space_after = Pt(0); par.paragraph_format.line_spacing = 1.0
                par.alignment = WD_ALIGN_PARAGRAPH.CENTER if i in align_center_cols else WD_ALIGN_PARAGRAPH.LEFT
                self._rich(par, str(v), bold=(first_col_bold and i == 0), size=size)
                for r in par.runs:
                    if r.font.size is None: r.font.size = Pt(size)
                c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        if widths:
            for row in t.rows:
                for i, w in enumerate(widths):
                    row.cells[i].width = Cm(w)
        sp = self.doc.add_paragraph(); sp.paragraph_format.space_after = Pt(0); sp.paragraph_format.space_before = Pt(0); sp.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY; sp.paragraph_format.line_spacing = Pt(1); sp.add_run(" ").font.size = Pt(1)
        sp.paragraph_format.line_spacing = 0.6
        return t

    def _ref(self, par, kind, key):
        label = "Figure" if kind == "fig" else "Tableau"
        n = (self.figs if kind == "fig" else self.tabs).get(key)
        bm = f"_Ref_{label}_{key}"
        add_field(par, f"REF {bm} \\h", f"{label} {n if n else '?'}")

    # ---------- table des matières ----------
    def toc(self, title="Table des matières"):
        p = self.p(title, bold=True, size=20, color=NAVY, after=10, align=WD_ALIGN_PARAGRAPH.LEFT)
        p.paragraph_format.page_break_before = True
        par = self.doc.add_paragraph()
        add_field(par, 'TOC \\o "1-3" \\h \\z \\u', "(Mettre à jour le champ pour afficher la table des matières)")

    def list_of(self, title, label):
        p = self.p(title, bold=True, size=14, color=NAVY, after=6, align=WD_ALIGN_PARAGRAPH.LEFT)
        par = self.doc.add_paragraph()
        add_field(par, f'TOC \\h \\z \\c "{label}"', "(champ à mettre à jour)")

    def page_break(self):
        self.doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
