"""Construit la présentation 9 diapositives (formes natives, animations et transitions réelles).
Usage : python build_pptx.py <sortie.pptx>"""
import sys, os, copy
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from lxml import etree

HERE = os.path.dirname(os.path.abspath(__file__))
A = lambda *p: os.path.join(HERE, "assets", *p)
OUT = sys.argv[1]

NAVY = RGBColor(0x0A, 0x16, 0x32); NAVY2 = RGBColor(0x12, 0x24, 0x4D); BLUE = RGBColor(0x25, 0x63, 0xEB)
CYAN = RGBColor(0x22, 0xD3, 0xEE); WHITE = RGBColor(255, 255, 255); GREY = RGBColor(0xA9, 0xB8, 0xD6)
GREEN = RGBColor(0x34, 0xD3, 0x99); AMBER = RGBColor(0xFB, 0xBF, 0x24); RED = RGBColor(0xF8, 0x71, 0x71)
FONT = "Calibri"

prs = Presentation()
prs.slide_width = Inches(13.333); prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]
P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"


def bg(slide):
    f = slide.background.fill; f.solid(); f.fore_color.rgb = NAVY


def box(slide, x, y, w, h, fill=NAVY2, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08, lw=1.0):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radius
    if fill is None: s.fill.background()
    else: s.fill.solid(); s.fill.fore_color.rgb = fill
    if line is None: s.line.fill.background()
    else: s.line.color.rgb = line; s.line.width = Pt(lw)
    s.shadow.inherit = False
    return s


def text(shape_or_slide, x=None, y=None, w=None, h=None, t="", size=14, color=WHITE, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, italic=False):
    if x is not None:
        tb = shape_or_slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); sh = tb
    else:
        sh = shape_or_slide
    tf = sh.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.08); tf.margin_top = tf.margin_bottom = Inches(0.04)
    lines = t if isinstance(t, list) else [t]
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        segs = ln if isinstance(ln, list) else [(ln, bold, color)]
        for seg in segs:
            txt, b, c = (seg + (bold, color)[len(seg) - 1:])[:3] if isinstance(seg, tuple) else (seg, bold, color)
            r = p.add_run(); r.text = txt; r.font.size = Pt(size); r.font.bold = b; r.font.color.rgb = c
            r.font.name = FONT; r.font.italic = italic
    return sh


def card(slide, x, y, w, h, title, body, accent=CYAN, tsize=15, bsize=12.5, fill=NAVY2):
    s = box(slide, x, y, w, h, fill=fill, line=accent, lw=1.25)
    text(s, t=[[(title, True, accent)]] + ([[(b, False, WHITE)] for b in body] if isinstance(body, list) else [[(body, False, WHITE)]]), size=bsize)
    s.text_frame.paragraphs[0].runs[0].font.size = Pt(tsize)
    s.text_frame.margin_left = s.text_frame.margin_right = Inches(0.14); s.text_frame.margin_top = Inches(0.08)
    for p in s.text_frame.paragraphs[1:]: p.space_before = Pt(3)
    return s


def header(slide, title, sub=None, n=None):
    bg(slide)
    bar = box(slide, 0.5, 0.45, 0.09, 0.62, fill=CYAN, shape=MSO_SHAPE.RECTANGLE)
    t = text(slide, 0.7, 0.35, 11.2, 0.6, title, size=30, bold=True)
    items = [bar, t]
    if sub:
        items.append(text(slide, 0.7, 0.93, 11.8, 0.4, sub, size=14, color=GREY))
    # pied de page
    text(slide, 0.5, 7.08, 9, 0.3, "MEETING2ACTION AI · ENSAH · Ingénierie de l'innovation et digitalisation · 2026–2027", size=9.5, color=GREY)
    if n: text(slide, 12.0, 7.08, 0.9, 0.3, f"{n} / 9", size=9.5, color=GREY, align=PP_ALIGN.RIGHT)
    return items


def logos(slide, y=0.35):
    ids = []
    for img, x, w in ((A("logos", "logo_uae.png"), 0.5, 2.6), (A("logos", "logo_ensah.png"), 11.15, 1.0)):
        from PIL import Image
        iw, ih = Image.open(img).size; h = w * ih / iw
        pill = box(slide, x - 0.12, y - 0.1, w + 0.24, h + 0.2, fill=WHITE, radius=0.18)
        pic = slide.shapes.add_picture(img, Inches(x), Inches(y), Inches(w), Inches(h))
        ids += [pill, pic]
    return ids


def pic(slide, path, x, y, w=None, h=None, border=BLUE):
    p = slide.shapes.add_picture(path, Inches(x), Inches(y), Inches(w) if w else None, Inches(h) if h else None)
    p.line.color.rgb = border; p.line.width = Pt(1.5)
    return p


def notes(slide, t):
    slide.notes_slide.notes_text_frame.text = t


# ------------------------------------------------------------------ animations
def _cond(d): return f'<p:cond delay="{d}"/>'


def animate(slide, steps, transition="fade"):
    """steps : liste de listes de formes. Chaque étape apparaît après la précédente ; les formes d'une étape apparaissent ensemble.
    Effets : fondu (presetID 10) ou volet (presetID 22). Transition de diapositive : fade | push | wipe."""
    ctr = [2]
    def nid():
        ctr[0] += 1; return ctr[0]
    pars = []
    t_acc = 0
    inner = []
    for k, group in enumerate(steps):
        effs = []
        for j, sh in enumerate(group):
            kind = "afterEffect" if j == 0 else "withEffect"
            wipe = getattr(sh, "_wipe", False)
            sp = sh.shape_id
            if wipe:
                preset, sub, filt = 22, 8, "wipe(left)"
            else:
                preset, sub, filt = 10, 0, "fade"
            effs.append(f'''<p:par><p:cTn id="{nid()}" presetID="{preset}" presetClass="entr" presetSubtype="{sub}" fill="hold" nodeType="{kind}">
<p:stCondLst>{_cond(0)}</p:stCondLst><p:childTnLst>
<p:set><p:cBhvr><p:cTn id="{nid()}" dur="1" fill="hold"><p:stCondLst>{_cond(0)}</p:stCondLst></p:cTn><p:tgtEl><p:spTgt spid="{sp}"/></p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>
<p:animEffect transition="in" filter="{filt}"><p:cBhvr><p:cTn id="{nid()}" dur="500"/><p:tgtEl><p:spTgt spid="{sp}"/></p:tgtEl></p:cBhvr></p:animEffect>
</p:childTnLst></p:cTn></p:par>''')
        inner.append(f'<p:par><p:cTn id="{nid()}" fill="hold"><p:stCondLst>{_cond(t_acc)}</p:stCondLst><p:childTnLst>{"".join(effs)}</p:childTnLst></p:cTn></p:par>')
        t_acc += 650
    outer = f'''<p:par><p:cTn id="{nid()}" fill="hold"><p:stCondLst><p:cond delay="indefinite"/><p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond></p:stCondLst><p:childTnLst>{"".join(inner)}</p:childTnLst></p:cTn></p:par>'''
    xml = f'''<p:timing xmlns:p="{P_NS}"><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>
<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>{outer}</p:childTnLst></p:cTn>
<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>
<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq>
</p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>'''
    tr = {"fade": "<p:fade/>", "push": '<p:push dir="l"/>', "wipe": '<p:wipe dir="r"/>'}[transition]
    trx = f'<p:transition xmlns:p="{P_NS}" spd="med">{tr}</p:transition>'
    sld = slide._element
    # ordre du schéma : cSld, clrMapOvr, transition, timing
    sld.append(etree.fromstring(trx)); sld.append(etree.fromstring(xml))


def wipe(shape):
    shape._wipe = True
    return shape


# ============================================================ 1. COUVERTURE
s = prs.slides.add_slide(BLANK); bg(s)
lg = logos(s, 0.45)
glow = box(s, 8.6, 1.6, 6, 6, fill=BLUE, shape=MSO_SHAPE.OVAL); glow.fill.fore_color.brightness = -0.55
glow2 = box(s, 10.2, 3.9, 4.2, 4.2, fill=CYAN, shape=MSO_SHAPE.OVAL); glow2.fill.fore_color.brightness = -0.7
t1 = text(s, 0.8, 2.0, 11, 0.9, "MEETING2ACTION AI", size=54, bold=True)
t1b = box(s, 0.9, 2.95, 1.6, 0.07, fill=CYAN, shape=MSO_SHAPE.RECTANGLE)
t2 = text(s, 0.8, 3.15, 9.4, 1.2, "De la réunion à l'action : un assistant intelligent qui transforme les décisions en actions traçables, sous validation humaine", size=22, color=CYAN)
t3 = text(s, 0.8, 4.65, 9, 0.9, ["Rapport de projet — Module « Ingénierie de l'innovation et digitalisation »",
                                   "Ingénieur TDIA3 · Semestre 5 · Année universitaire 2026–2027"], size=15, color=GREY)
t4 = box(s, 0.8, 5.75, 6.2, 1.1, fill=NAVY2, line=BLUE)
text(t4, t=[[("Réalisé par : ", True, CYAN), ("Siham AL YASSOUL", False, WHITE)],
            [("[Nom du membre 2]  ·  [Nom du membre 3]", False, GREY)],
            [("Encadrant : ", True, CYAN), ("Prof. I. RAMKADDAM (à confirmer)", False, WHITE)]], size=13)
text(s, 7.3, 6.15, 5.6, 0.7, "École Nationale des Sciences Appliquées d'Al Hoceïma · Université Abdelmalek Essaâdi", size=11, color=GREY, align=PP_ALIGN.RIGHT)
animate(s, [[t1], [t1b], [t2], [t3], [t4]], "fade")
notes(s, "Bonjour. Nous présentons MEETING2ACTION AI, un prototype d'assistant de réunion développé dans le cadre du module « Ingénierie de l'innovation et digitalisation ». L'idée centrale : transformer ce qui est décidé à l'oral en actions écrites, attribuées, suivies et validées, sans jamais laisser l'intelligence artificielle décider à la place de l'humain. Nous suivrons le plan du rapport : le problème, le marché, la solution, l'architecture, les outils, les fonctionnalités, puis la démonstration et les perspectives. [Compléter les noms des membres de l'équipe et confirmer l'encadrant avant la soutenance.]")

# ============================================================ 2. PROBLÈME
s = prs.slides.add_slide(BLANK); hd = header(s, "Le problème : les décisions de réunion se perdent", "Constat issu de notre analyse (hypothèses à valider par entretiens — voir limites)", 2)
chain = [("Décision orale", "« On fait ça avant vendredi »", BLUE), ("Compte rendu", "rédigé à la main, parfois jamais", BLUE),
         ("Tâche floue", "sans responsable ni échéance", AMBER), ("Suivi dispersé", "messagerie, tableur, mémoire", AMBER), ("Décision oubliée", "ni preuve, ni revue", RED)]
cs = []
for i, (a, b, c) in enumerate(chain):
    x = 0.55 + i * 2.52
    sh = box(s, x, 1.75, 2.25, 1.35, fill=NAVY2, line=c, lw=2)
    text(sh, t=[[(a, True, c)], [(b, False, WHITE)]], size=13, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    sh.text_frame.paragraphs[0].runs[0].font.size = Pt(16)
    cs.append(sh)
    if i < 4:
        ar = box(s, x + 2.27, 2.25, 0.23, 0.35, fill=CYAN, shape=MSO_SHAPE.RIGHT_ARROW); cs.append(ar)
pain = [("Décisions non consignées", "Ambiguïté ou « on verra ». L'implicite n'est écrit nulle part.", CYAN),
        ("Actions sans responsable", "Pas de nominatif, pas d'échéance : personne n'est redevable.", CYAN),
        ("Aucune preuve de réalisation", "Impossible de savoir si la tâche est faite, bloquée ou validée.", CYAN),
        ("Charge de rédaction", "Le compte rendu manuel consomme du temps après chaque réunion.", CYAN)]
cards = [card(s, 0.55 + i * 3.12, 3.55, 2.95, 1.75, a, b, c, bsize=12.5) for i, (a, b, c) in enumerate(pain)]
q = box(s, 0.55, 5.6, 12.2, 1.25, fill=BLUE, radius=0.12)
text(q, t=[[("Question de recherche : ", True, CYAN), ("comment transformer automatiquement les échanges oraux en actions structurées, attribuées, suivies et validées, tout en assurant la fiabilité des décisions grâce à une supervision humaine ?", False, WHITE)]], size=15, anchor=MSO_ANCHOR.MIDDLE)
animate(s, [hd, cs[0:2], cs[2:4], cs[4:6], cs[6:9], cards[:2], cards[2:], [q]], "push")
notes(s, "Dans une réunion, la valeur n'est pas dans la parole mais dans ce qui est fait ensuite. Or la chaîne est fragile : la décision est orale, le compte rendu est écrit à la main, la tâche est floue, le suivi est dispersé, et finalement la décision s'oublie. Quatre points de douleur ressortent de notre analyse : décisions non consignées, actions sans responsable, absence de preuve de réalisation, charge de rédaction. Précision méthodologique : ces points proviennent de l'analyse de l'équipe et de la pratique courante ; nous n'avons pas mené d'enquête auprès d'utilisateurs, c'est une limite que nous assumons. D'où notre question de recherche, en bas de la diapositive.")

# ============================================================ 3. ÉTUDE DE MARCHÉ
s = prs.slides.add_slide(BLANK); hd = header(s, "Étude de marché : un marché mûr, un angle différent", "Sources : pages publiques des éditeurs, consultées le 17/12/2026 — « non mentionné » ≠ « absent »", 3)
cols = ["", "Fireflies.ai", "Otter.ai", "Fellow", "Teams Copilot", "MEETING2ACTION AI"]
rows = [("Transcription de réunion", ["Oui, 100+ langues", "Oui, en direct", "Oui", "Oui (réunions Teams)", "Saisie / STT local (opt.)"]),
        ("Actions détectées par IA", ["Oui (+ suivi « Tasks »)", "Oui, assignées", "Oui, dates et responsables", "Propose des actions", "Oui, avec citation"]),
        ("Validation humaine obligatoire", ["Non mentionné"] * 4 + ["Oui, avant toute tâche"]),
        ("Revue finale + historique", ["Non mentionné"] * 4 + ["Oui (statut terminal)"]),
        ("Traitement local du LLM", ["Cloud (SOC 2, RGPD)", "Cloud", "Cloud (SOC 2, RGPD)", "Service Microsoft", "Oui (Ollama local)"]),
        ("Maturité / licence", ["SaaS, offre gratuite", "SaaS, 300 min gratuites", "SaaS", "Premium / licence Copilot", "Prototype étudiant, libre"])]
cw = [2.65, 1.9, 1.9, 1.9, 1.9, 2.2]; x0 = 0.55; y0 = 1.55; rh = 0.74
shapes = []
x = x0
for j, c in enumerate(cols):
    sh = box(s, x, y0, cw[j] - 0.05, 0.5, fill=(BLUE if j < 5 else CYAN), shape=MSO_SHAPE.RECTANGLE)
    text(sh, t=c, size=12.5, bold=True, color=(WHITE if j < 5 else NAVY), align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    shapes.append(sh); x += cw[j]
rowgroups = [shapes]
for i, (lab, vals) in enumerate(rows):
    g = []; x = x0; y = y0 + 0.55 + i * rh
    for j, v in enumerate([lab] + vals):
        mine = (j == 5)
        sh = box(s, x, y, cw[j] - 0.05, rh - 0.05, fill=(RGBColor(0x0F, 0x4C, 0x5C) if mine else NAVY2), shape=MSO_SHAPE.RECTANGLE, line=(CYAN if mine else None))
        text(sh, t=v, size=11, bold=(j == 0 or mine), color=(CYAN if (mine and v.startswith("Oui")) else WHITE), align=(PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER), anchor=MSO_ANCHOR.MIDDLE)
        g.append(sh); x += cw[j]
    rowgroups.append(g)
ins = box(s, 0.55, 6.55, 12.2, 0.5, fill=None, line=None, shape=MSO_SHAPE.RECTANGLE)
text(ins, t=[[("Lecture : ", True, CYAN), ("nous ne sommes pas pionniers sur la détection d'actions ; notre différenciation tient à la combinaison validation humaine + preuve + revue + traitement local. Non prouvée par enquête.", False, WHITE)]], size=12, anchor=MSO_ANCHOR.MIDDLE)
animate(s, [hd] + [[*g] for g in rowgroups] + [[ins]], "fade")
notes(s, "Le marché des assistants de réunion est déjà occupé par des services cloud matures. Nous avons consulté les pages publiques de Fireflies, Otter, Fellow et de Microsoft Teams Copilot le 17 décembre 2026. Tous proposent transcription et détection d'actions. En revanche, la validation humaine obligatoire avant la création d'une tâche, la revue finale avec statut terminal et le traitement local du modèle ne sont pas mentionnés dans les pages consultées. Attention : « non mentionné » ne veut pas dire « absent ». Notre différenciation est donc une hypothèse fondée sur la combinaison de ces quatre éléments ; nous ne prétendons pas être meilleurs en maturité ni en nombre d'intégrations. Références [16] à [19] du rapport.")

# ============================================================ 4. SOLUTION
s = prs.slides.add_slide(BLANK); hd = header(s, "La solution : l'IA propose, l'humain décide", "Chaîne complète décision → proposition → approbation → action → revue → historique", 4)
flow = [("1  Transcription", "importée, saisie ou en direct", BLUE), ("2  Extraction IA", "Qwen local + règles de secours", BLUE), ("3  Proposition", "texte, citation, responsable, échéance, doute", AMBER),
        ("4  Validation humaine", "approuver / corriger / rejeter", GREEN), ("5  Action suivie", "preuve, revue, historique", CYAN)]
fs = []
for i, (a, b, c) in enumerate(flow):
    x = 0.55 + i * 2.52
    sh = box(s, x, 1.65, 2.25, 1.5, fill=NAVY2, line=c, lw=2.25)
    text(sh, t=[[(a, True, c)], [(b, False, WHITE)]], size=12.5, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    sh.text_frame.paragraphs[0].runs[0].font.size = Pt(15)
    fs.append(sh)
    if i < 4: fs.append(box(s, x + 2.27, 2.2, 0.23, 0.35, fill=CYAN, shape=MSO_SHAPE.RIGHT_ARROW))
pr = [("Gouvernance de l'IA", "Aucune tâche n'existe sans approbation explicite. Les décisions finales restent humaines.", GREEN),
      ("Preuve par citation", "Chaque proposition cite la phrase source. Le responsable n'est retenu que s'il est nommé dans la citation.", CYAN),
      ("Confidentialité", "LLM exécuté localement (Ollama). Audio jamais conservé. E-mail réel désactivé par défaut.", CYAN),
      ("Traçabilité", "Statuts To do → En cours → Bloqué → En validation → Validé ; historique par acteur.", CYAN)]
pc = [card(s, 0.55 + (i % 2) * 6.2, 3.55 + (i // 2) * 1.55, 6.0, 1.4, a, b, c, bsize=13) for i, (a, b, c) in enumerate(pr)]
badge = box(s, 0.55, 6.7, 12.2, 0.32, fill=None, shape=MSO_SHAPE.RECTANGLE)
text(badge, t="Innovation adjacente : produit + procédé + organisation, par recombinaison de technologies existantes (typologie du cours, Ch. 1).", size=11.5, color=GREY, italic=True)
animate(s, [hd, fs[0:2], fs[2:4], fs[4:6], fs[6:9], pc[:2], pc[2:], [badge]], "wipe")
notes(s, "Voici la solution. Une transcription entre dans le système, importée, saisie ou, en prototype, captée en direct. Un modèle de langage local, Qwen via Ollama, propose des actions ; chaque proposition est accompagnée de la citation source, du responsable, de l'échéance éventuelle et d'un indicateur de doute. Rien n'est créé tant que l'organisateur n'a pas approuvé : c'est le principe de gouvernance. Une fois approuvée, l'action suit un cycle contraint, avec soumission d'une preuve, revue finale et historique complet. Selon la typologie du cours, il s'agit d'une innovation adjacente de produit, de procédé et d'organisation : nous recombinons des technologies existantes, nous n'inventons pas un nouvel algorithme.")

# ============================================================ 5. ARCHITECTURE
s = prs.slides.add_slide(BLANK); hd = header(s, "Architecture : trois niveaux, contrat d'API testé", "État du dépôt Git au 17/12/2026 — branche feature/realtime-meeting-assistant", 5)
fe = box(s, 3.0, 1.55, 7.3, 1.1, fill=NAVY2, line=BLUE, lw=2)
text(fe, t=[[("Frontend — React 18 · Vite 7 · TypeScript", True, CYAN)], [("9 écrans : tableau de bord, import, détail, propositions, suivi, validation, historique, réunion en direct, revue finale", False, WHITE)]], size=12, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
a1 = box(s, 6.45, 2.7, 0.4, 0.5, fill=CYAN, shape=MSO_SHAPE.DOWN_ARROW)
lab = text(s, 6.9, 2.78, 3, 0.35, "HTTP / JSON · OpenAPI", size=11, color=GREY)
be = box(s, 0.9, 3.25, 11.5, 1.75, fill=NAVY2, line=BLUE, lw=2)
text(be, t=[[("Backend — FastAPI · SQLAlchemy 2 · Python", True, CYAN)]], size=14)
mods = ["Routeurs REST\n14 routes du contrat", "Services & transitions\nrôles, événements", "Extraction\nrègles + LLM", "Réunion en direct\nsession, agent, notifs"]
mshapes = []
for i, m in enumerate(mods):
    mshapes.append(box(s, 1.1 + i * 2.82, 3.75, 2.62, 1.05, fill=BLUE, radius=0.12))
    text(mshapes[-1], t=m.split("\n"), size=12, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    mshapes[-1].text_frame.paragraphs[0].runs[0].font.bold = True
ext = [("SQLite", "11 tables", GREEN, "Implémenté"), ("Ollama · Qwen 2.5 1,5 B", "LLM local", GREEN, "Implémenté"), ("faster-whisper", "STT local, optionnel", AMBER, "Prototype"),
       ("n8n Cloud", "webhooks, simulation", AMBER, "Simulé"), ("E-mail réel", "workflow contrôlé", RED, "Désactivé")]
es = []
for i, (a, b, c, st) in enumerate(ext):
    sh = box(s, 0.55 + i * 2.52, 5.55, 2.35, 1.2, fill=NAVY2, line=c, lw=2, radius=0.1)
    text(sh, t=[[(a, True, WHITE)], [(b, False, GREY)], [(st, True, c)]], size=11.5, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    es.append(sh)
    es.append(box(s, 1.62 + i * 2.52, 5.05, 0.2, 0.46, fill=CYAN, shape=MSO_SHAPE.UP_DOWN_ARROW))
animate(s, [hd, [fe], [a1, lab], [be], mshapes, es[:4], es[4:]], "push")
notes(s, "L'architecture comporte trois niveaux. Le frontend React communique en HTTP et JSON avec un backend FastAPI, qui persiste les données dans SQLite, onze tables, dont sept ajoutées par une migration additive pour la réunion en direct. Le backend appelle un modèle local via Ollama et émet des événements vers n8n. Le code couleur du bas indique l'état réel : vert, implémenté et testé ; orange, prototype ou simulé ; rouge, désactivé par défaut. En particulier, la reconnaissance vocale faster-whisper n'est pas installée sur notre poste et l'envoi réel d'e-mails n'a jamais été activé. Le développement a été guidé par un contrat d'API, vérifié par un test de conformité, ce qui a permis de développer le backend, le frontend et n8n en parallèle.")

# ============================================================ 6. OUTILS
s = prs.slides.add_slide(BLANK); hd = header(s, "Outils et technologies : une pile libre et locale", "Choix guidés par la matrice pondérée (impact, faisabilité, confidentialité, coût, différenciation)", 6)
tech = [("Backend", "Python · FastAPI · SQLAlchemy 2 · SQLite · pytest", BLUE), ("Frontend", "React 18 · Vite 7 · TypeScript · react-router 7 · CSS maison", BLUE),
        ("IA — extraction", "Qwen 2.5 1,5 B instruct via Ollama (local) · validation applicative · règles de secours", CYAN),
        ("IA — voix", "faster-whisper (optionnel) · capture micro navigateur · synthèse vocale du navigateur", CYAN),
        ("Automatisation", "n8n Cloud : 3 workflows de simulation + 1 workflow e-mail contrôlé (12 nœuds)", GREEN),
        ("Qualité & versions", "Git (28 commits) · tests d'acceptation et de contrat · scripts PowerShell de lancement", GREEN)]
tc = [card(s, 0.55 + (i % 2) * 6.2, 1.6 + (i // 2) * 1.35, 6.0, 1.2, a, b, c, bsize=13, tsize=16) for i, (a, b, c) in enumerate(tech)]
kp = [("240 / 240", "tests backend réussis (17/12/2026)", GREEN), ("0 MAD", "coût de licence : pile libre", CYAN), ("5", "alternatives évaluées, 1 retenue", CYAN)]
ks = []
for i, (v, l, c) in enumerate(kp):
    sh = box(s, 0.55 + i * 4.12, 5.8, 3.95, 1.1, fill=NAVY2, line=c, lw=2)
    text(sh, t=[[(v, True, c)], [(l, False, GREY)]], size=12, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    sh.text_frame.paragraphs[0].runs[0].font.size = Pt(28); ks.append(sh)
animate(s, [hd, tc[:2], tc[2:4], tc[4:], ks], "fade")
notes(s, "Nous avons privilégié une pile libre et locale. Côté backend : Python, FastAPI, SQLAlchemy et SQLite. Côté frontend : React, Vite et TypeScript. Pour l'intelligence artificielle : Qwen 2.5 de 1,5 milliard de paramètres exécuté localement par Ollama, ce qui évite d'envoyer les conversations vers un service externe, et faster-whisper pour la reconnaissance vocale, en option. L'automatisation passe par n8n. Ces choix résultent d'une matrice pondérée dans laquelle la confidentialité pèse 20 %. En bas : les 240 tests backend ont tous réussi le 17 décembre 2026 ; le coût de licences est nul ; cinq alternatives ont été évaluées. Les poids de la matrice sont des jugements de l'équipe, non des résultats d'enquête.")

# ============================================================ 7. FONCTIONNALITÉS
s = prs.slides.add_slide(BLANK); hd = header(s, "Fonctionnalités clés et statut réel", "Légende : ● implémenté et testé   ◐ prototype   ○ simulé   — non réalisé", 7)
feats = [("Import & extraction", "Transcription → propositions avec citation, responsable, échéance, doute (règles ou LLM)", "● Implémenté", GREEN),
         ("Validation humaine", "Approuver, corriger ou rejeter (motif) ; création de l'action seulement à l'approbation", "● Implémenté", GREEN),
         ("Suivi & preuve", "Statuts contraints, blocage motivé, soumission avec preuve, revue finale", "● Implémenté", GREEN),
         ("Historique & tableau de bord", "Journal par acteur et horodaté ; indicateurs : en retard, bloquées, en validation", "● Implémenté", GREEN),
         ("Réunion en direct", "Consentement explicite, segments, analyse incrémentale, repli sur règles", "◐ Prototype", AMBER),
         ("Agent de clarification", "Questions bornées (≤ 2 par proposition) ; une réponse n'approuve jamais", "◐ Prototype", AMBER),
         ("Automatisation n8n", "4 événements, webhooks non bloquants, journal simulé (email_sent = false)", "○ Simulé", AMBER),
         ("Authentification production", "Rôles de démonstration par en-tête uniquement", "— Non réalisé", RED)]
fc = [card(s, 0.55 + (i % 2) * 6.2, 1.55 + (i // 2) * 1.33, 6.0, 1.2, a + "   " + st, b, c, bsize=12.5, tsize=14.5) for i, (a, b, st, c) in enumerate(feats)]
animate(s, [hd, fc[:2], fc[2:4], fc[4:6], fc[6:]], "wipe")
notes(s, "Voici les fonctionnalités et surtout leur statut réel, car nous refusons de présenter comme réalisé ce qui ne l'est pas. Quatre blocs sont implémentés et couverts par des tests : extraction, validation humaine, suivi avec preuve et revue, historique et tableau de bord. Deux blocs sont des prototypes : la réunion en direct, avec consentement explicite et analyse incrémentale, et l'agent de clarification, qui pose au plus deux questions par proposition et dont les réponses n'approuvent jamais rien. L'automatisation n8n est simulée : aucun e-mail réel n'a été envoyé. Enfin l'authentification de production n'est pas réalisée : les rôles organisateur, collaborateur et lecteur sont transmis par un en-tête de démonstration.")

# ============================================================ 8. DÉMO & RÉSULTATS
s = prs.slides.add_slide(BLANK); hd = header(s, "Démonstration et résultats mesurés le 17/12/2026", "Captures réelles du prototype (base temporaire) — chiffres issus de nos exécutions, non d'une enquête", 8)
p1 = pic(s, A("shots", "proposals.png"), 0.55, 1.5, h=3.3)
p2 = pic(s, A("shots", "livedemo.png"), 4.95, 1.5, h=3.3)
c1 = text(s, 0.55, 5.08, 4.4, 0.5, "Propositions validées (2 approuvées, 1 rejetée, 2 à traiter)", size=10.5, color=GREY)
c2 = text(s, 4.95, 5.08, 4.0, 0.5, "Réunion en direct : propositions non confirmées avec preuve et confiance", size=10.5, color=GREY)
res = [("240 / 240", "tests backend réussis", GREEN), ("3 / 5", "propositions LLM correctes (1 texte)", AMBER), ("114 s", "extraction LLM sur CPU — cible ≤ 60 s non atteinte", RED), ("0", "tâche créée sans approbation (par construction, testé)", GREEN)]
rs = []
for i, (v, l, c) in enumerate(res):
    sh = box(s, 9.45, 1.5 + i * 0.9, 3.35, 0.82, fill=NAVY2, line=c, lw=2)
    text(sh, t=[[(v + "  ", True, c), (l, False, WHITE)]], size=11.5, anchor=MSO_ANCHOR.MIDDLE)
    sh.text_frame.paragraphs[0].runs[0].font.size = Pt(20); rs.append(sh)
lim = box(s, 0.55, 5.7, 12.25, 1.25, fill=NAVY2, line=AMBER, lw=1.5)
text(lim, t=[[("Limites assumées : ", True, AMBER), ("reconnaissance vocale non installée ni testée · une seule transcription évaluée (illustratif, non statistique) · deux propositions erronées sur cinq (verbe altéré, faux positif) corrigées par l'humain · erreurs 403 / 422 / 502 correctement gérées · repli sur règles observé quand Ollama dépasse 90 s.", False, WHITE)]], size=12.5, anchor=MSO_ANCHOR.MIDDLE)
animate(s, [hd, [p1, c1], [p2, c2], rs[:2], rs[2:], [lim]], "fade")
notes(s, "Voici les résultats réellement obtenus le 17 décembre 2026, avec des captures de notre application sur une base temporaire. À gauche, l'écran de validation : deux propositions approuvées, une rejetée. Au centre, la réunion en direct, où les propositions restent « non confirmées » et montrent leur citation et leur niveau de confiance. À droite, les chiffres : 240 tests sur 240 réussis ; sur une transcription de démonstration, le modèle compact a produit 5 propositions dont 3 correctes, donc 2 sur 5 erronées, ce qui justifie la validation humaine ; l'extraction a pris 114 secondes sur processeur, ce qui n'atteint pas notre cible de 60 secondes ; et aucune tâche n'est créée sans approbation. Ce ne sont pas des statistiques : c'est un essai unique. Les indicateurs d'impact, comme le temps gagné ou la satisfaction, ne sont pas mesurés ; le rapport propose un protocole de mesure.")

# ============================================================ 9. CONCLUSION
s = prs.slides.add_slide(BLANK); hd = header(s, "Forces, perspectives et conclusion", None, 9)
st = card(s, 0.55, 1.4, 4.0, 3.3, "Forces", ["• Validation humaine structurelle", "• Citation littérale comme preuve", "• LLM local, audio non conservé", "• Cycle de vie tracé, statut terminal", "• Contrat d'API et 240 tests"], GREEN, bsize=13.5, tsize=18)
pe = card(s, 4.7, 1.4, 4.0, 3.3, "Perspectives (non réalisées)", ["• Évaluer la voix et un modèle plus performant sur corpus annoté", "• Identification des locuteurs", "• Pilote avec questionnaires Kano / SUS", "• Authentification réelle, CI, tests d'interface", "• E-mail réel après audit"], AMBER, bsize=13.5, tsize=18)
li = card(s, 8.85, 1.4, 3.95, 3.3, "Limites", ["• Latence du LLM sur CPU (≈ 100 s)", "• Qualité du petit modèle (2/5 erronées)", "• Aucune enquête utilisateur", "• Impact non mesuré", "• Rôles de démonstration seulement"], RED, bsize=13.5, tsize=18)
cc = box(s, 0.55, 4.95, 12.25, 1.45, fill=BLUE, radius=0.1)
text(cc, t=[[("Conclusion — ", True, CYAN), ("MEETING2ACTION AI démontre qu'une IA d'assistance peut s'insérer dans un flux de travail sans court-circuiter l'humain : de la décision orale à l'action tracée, approuvée et revue. Reste à prouver, par la mesure et un pilote, la valeur créée pour les utilisateurs.", False, WHITE)]], size=16, anchor=MSO_ANCHOR.MIDDLE)
th = text(s, 0.55, 6.5, 12.2, 0.4, "Merci de votre attention — questions ?", size=14, bold=True, color=CYAN, align=PP_ALIGN.RIGHT)
animate(s, [hd, [st], [pe], [li], [cc], [th]], "push")
notes(s, "Pour conclure. Nos forces : une validation humaine structurelle, la citation littérale comme preuve, un modèle local et un audio jamais conservé, un cycle de vie entièrement tracé, et une base de 240 tests. Nos limites : la latence du modèle sur processeur, la qualité d'un petit modèle, l'absence d'enquête utilisateur et donc d'impact mesuré, et une authentification de démonstration. Nos perspectives : évaluer la reconnaissance vocale et un modèle plus performant sur un corpus annoté, conduire un pilote avec des questionnaires de Kano et d'utilisabilité, remplacer l'authentification et n'activer l'e-mail réel qu'après audit. En résumé, le projet montre qu'on peut insérer l'IA dans le flux de travail sans court-circuiter l'humain ; il reste à démontrer par la mesure la valeur créée. Merci de votre attention, nous sommes prêts pour vos questions.")

prs.core_properties.title = "MEETING2ACTION AI — Présentation"
prs.core_properties.author = "Équipe MEETING2ACTION AI (ENSAH, TDIA3)"
prs.core_properties.language = "fr-FR"
prs.save(OUT)
print("saved", OUT, len(prs.slides))
