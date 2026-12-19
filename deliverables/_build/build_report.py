"""Construit le rapport DOCX. Usage : python build_report.py <sortie.docx>
Prérequis : assets/ (logos, captures, schémas). Les champs (TOC, légendes) sont mis à jour ensuite par Word (update_word.ps1)."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from docx_helpers import *
import content_a, content_b, content_c

OUT = sys.argv[1]
F = os.path.join(HERE, "assets", "figs")
S = os.path.join(HERE, "assets", "shots")
LOGOS = {"uae": os.path.join(HERE, "assets", "logos", "logo_uae.png"), "ensah": os.path.join(HERE, "assets", "logos", "logo_ensah.png")}

R = Report()
sec = R.doc.sections[0]
sec.different_first_page_header_footer = True

# en-tête / pied de page (hors page de garde)
hp = sec.header.paragraphs[0]
hp.alignment = WD_ALIGN_PARAGRAPH.LEFT
r = hp.add_run("MEETING2ACTION AI — Rapport de projet d'innovation · ENSAH · 2026–2027")
r.font.size = Pt(8.5); r.font.color.rgb = GREY
pPr = hp._p.get_or_add_pPr(); bd = OxmlElement("w:pBdr"); b = OxmlElement("w:bottom")
b.set(qn("w:val"), "single"); b.set(qn("w:sz"), "6"); b.set(qn("w:space"), "1"); b.set(qn("w:color"), "1D4ED8"); bd.append(b); pPr.append(bd)
fp = sec.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
rr = fp.add_run("Page "); rr.font.size = Pt(9); rr.font.color.rgb = GREY
add_field(fp, "PAGE", "1", size=9, color=GREY)

content_a.cover(R, LOGOS)
content_a.front(R)
R.toc()
R.p("", after=2)
R.list_of("Liste des figures", "Figure")
R.list_of("Liste des tableaux", "Tableau")
# les pages liminaires utilisent des titres de niveau 1 : la TOC les inclut ; abréviations en fin de liminaire
content_a.abbreviations(R)
content_a.ch1(R)
content_a.ch2(R, F)
content_b.ch3(R, F)
content_b.ch4(R, F)
content_c.ch5(R, S)
content_c.ch6(R, F)
content_c.conclusion(R)
content_c.references(R)
content_c.annexes(R)

# propriétés du document
cp = R.doc.core_properties
cp.title = "MEETING2ACTION AI : Conception et développement d'un assistant intelligent de réunion pour la transformation des décisions en actions traçables"
cp.author = "Équipe MEETING2ACTION AI (ENSAH, TDIA3)"
cp.subject = "Ingénierie de l'innovation et digitalisation — 2026–2027"
cp.language = "fr-FR"
# langue française pour la vérification orthographique
rpr = R.doc.styles["Normal"].element.get_or_add_rPr()
lang = OxmlElement("w:lang"); lang.set(qn("w:val"), "fr-FR"); rpr.append(lang)
# demande à Word de mettre à jour les champs à l'ouverture
settings = R.doc.settings.element
uf = OxmlElement("w:updateFields"); uf.set(qn("w:val"), "true"); settings.append(uf)
R.doc.save(OUT)
print("saved", OUT, "figures", R.fig_n, "tableaux", R.tab_n)
