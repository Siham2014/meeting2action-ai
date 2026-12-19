"""Génère les schémas du rapport (matplotlib). Usage: python figures.py <outdir>"""
import sys, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle, Circle, Polygon
import numpy as np
import analysis as A

OUT = sys.argv[1] if len(sys.argv) > 1 else "figs"
os.makedirs(OUT, exist_ok=True)
NAVY, BLUE, CYAN, LIGHT, GREY = "#0B1F44", "#1D4ED8", "#06B6D4", "#E8F0FE", "#64748B"
GREEN, AMBER, RED = "#16A34A", "#D97706", "#DC2626"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})


def canvas(W, H):
    fig, ax = plt.subplots(figsize=(W / 10, H / 10))
    ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")
    fig.subplots_adjust(0, 0, 1, 1)
    return fig, ax


def box(ax, x, y, w, h, text, fc=LIGHT, ec=BLUE, tc=NAVY, fs=8.5, bold=False, lw=1.3, ls="-"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.6",
                                fc=fc, ec=ec, lw=lw, ls=ls))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color=tc,
            fontweight="bold" if bold else "normal", linespacing=1.25)


def arrow(ax, p, q, color=BLUE, style="-|>", lw=1.4, ls="-", rad=0.0):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=11, color=color, lw=lw,
                                 ls=ls, connectionstyle=f"arc3,rad={rad}"))


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# 1 --- architecture ---------------------------------------------------------
def f_arch():
    fig, ax = canvas(76, 52)
    ax.text(38, 49.2, "Architecture logique de MEETING2ACTION AI", ha="center", fontsize=10, fontweight="bold", color=NAVY)
    box(ax, 2, 38, 72, 8, "Navigateur — React 18 + Vite + TypeScript + react-router\n"
        "Tableau de bord · Import · Propositions · Suivi · Validation · Historique · Réunion en direct", fc="#DBEAFE", fs=7.6)
    ax.add_patch(FancyBboxPatch((2, 19), 72, 15.5, boxstyle="round,pad=0.4,rounding_size=1.6", fc="#EFF6FF", ec=BLUE, lw=1.3))
    ax.text(38, 32.2, "Backend FastAPI (Python) — API REST /api · documentation OpenAPI /docs", ha="center", fontsize=8, fontweight="bold", color=NAVY)
    subs = ["routers/\nmeetings · proposals\nactions · dashboard\nlive · team", "services.py · events.py\ntransitions.py\nroles.py (X-Demo-Role)",
            "extraction.py (règles)\nllm_extraction.py\n(Ollama)", "live.py · agent.py\nstt.py\nnotifications.py"]
    for i, t in enumerate(subs):
        box(ax, 4 + i * 17.6, 20.5, 16.2, 9.4, t, fc="white", fs=6.3)
    arrow(ax, (30, 38), (30, 34.8)); arrow(ax, (34, 34.8), (34, 38))
    ax.text(37, 36.3, "HTTP / JSON", fontsize=6.6, color=GREY)
    targets = [("SQLite\n(SQLAlchemy 2)\n11 tables", 2, "#F1F5F9", GREY, "-", 1), ("Ollama local\nQwen 2.5 1.5B\ninstruct", 17, "#ECFEFF", CYAN, "-", 2),
               ("faster-whisper\nSTT local\n(optionnel)", 32, "#ECFEFF", CYAN, "--", 3), ("n8n Cloud\nWebhooks (simul.)\nACTION_EVENT\nACTION_REMINDER", 47, "#FEF3C7", AMBER, "-", 1),
               ("E-mail réel\nM2A_MEETING_NOTIFY\nnon activé par défaut", 62, "#FEF2F2", RED, "--", 3)]
    for t, x, fc, ec, ls, src in targets:
        box(ax, x, 2, 12, 11.5, t, fc=fc, ec=ec, ls=ls, fs=6.2)
        sx = 4 + (src if False else 0)
    src_x = {0: 12, 1: 29.5, 2: 47.5, 3: 22, 4: 64.5}   # abscisses de départ sous les sous-modules
    # flèches depuis les sous-modules
    arrow(ax, (14, 20.4), (8, 14.0))                                # services -> SQLite
    arrow(ax, (45, 20.4), (23, 14.0), color=CYAN)                 # extraction -> Ollama
    arrow(ax, (62, 20.4), (38, 14.0), color=CYAN, ls="--")          # live -> whisper
    arrow(ax, (31, 20.4), (53, 14.0), color=AMBER)                # events -> n8n
    arrow(ax, (68, 20.4), (68, 14.0), color=RED, ls="--")           # notifications -> email
    ax.text(2, 0.5, "trait plein : implémenté — pointillé : optionnel / non activé par défaut", fontsize=6.3, color=GREY)
    save(fig, "f_arch.png")


# 2 --- machine à états -------------------------------------------------------
def f_state():
    fig, ax = canvas(76, 38)
    ax.text(2, 35.6, "Statuts d'une action — transitions autorisées (backend/app/transitions.py)", fontsize=9, fontweight="bold", color=NAVY)
    X = {"TODO": 1.5, "IN_PROGRESS": 21.5, "IN_REVIEW": 41.5, "APPROVED": 61.5}
    col = {"TODO": ("#F1F5F9", GREY), "IN_PROGRESS": ("#DBEAFE", BLUE), "IN_REVIEW": ("#FEF3C7", AMBER),
           "APPROVED": ("#DCFCE7", GREEN), "BLOCKED": ("#FEE2E2", RED)}
    for k, x in X.items():
        box(ax, x, 18, 13, 7, k, fc=col[k][0], ec=col[k][1], bold=True, fs=7.2)
    box(ax, 21.5, 4.5, 13, 7, "BLOCKED", fc=col["BLOCKED"][0], ec=col["BLOCKED"][1], bold=True, fs=7.2)
    arrow(ax, (15, 21.5), (20.8, 21.5)); ax.text(17.9, 23.5, "PATCH\nstatus", fontsize=5.8, color=GREY, ha="center")
    arrow(ax, (35, 21.5), (40.8, 21.5)); ax.text(37.9, 23.5, "POST\n/submit", fontsize=5.8, color=GREY, ha="center")
    arrow(ax, (55, 21.5), (60.8, 21.5), color=GREEN); ax.text(57.9, 23.5, "review:\napprove", fontsize=5.8, color=GREEN, ha="center")
    arrow(ax, (46, 25.4), (30, 25.4), color=AMBER, rad=0.45); ax.text(38, 31.6, "review: request_changes", fontsize=6, color=AMBER, ha="center")
    arrow(ax, (10, 18), (22.5, 11.3), color=RED); ax.text(6.5, 12.6, "TODO → BLOCKED", fontsize=5.8, color=RED)
    arrow(ax, (25.5, 11.5), (25.5, 17.8), color=BLUE); arrow(ax, (30.5, 17.8), (30.5, 11.5), color=RED)
    ax.text(36.5, 8, "IN_PROGRESS ⇄ BLOCKED", fontsize=5.8, color=GREY)
    ax.text(68, 14.5, "état terminal :\nAPPROVED ne peut\nplus être rouvert", fontsize=6, color=GREEN, ha="center")
    ax.text(2, 1.2, "Toute transition hors graphe est refusée (HTTP 409). Proposition : PROPOSED → APPROVED | REJECTED.", fontsize=6.4, color=GREY)
    save(fig, "f_state.png")


# 3 --- pipeline d'extraction ---------------------------------------------------
def f_pipeline():
    fig, ax = canvas(76, 34)
    ax.text(38, 31.2, "Pipeline d'extraction et garde-fous (mode llm)", ha="center", fontsize=9.6, fontweight="bold", color=NAVY)
    steps = [("Transcription\n+ participants", "#F1F5F9", GREY), ("Qwen 2.5 1.5B\nvia Ollama\n(JSON strict)", "#ECFEFF", CYAN),
             ("Validation\napplicative", "#DBEAFE", BLUE), ("Filet de sécurité\nrègles + fusion", "#DBEAFE", BLUE),
             ("Propositions\nPROPOSED", "#FEF3C7", AMBER), ("Approbation\nhumaine", "#DCFCE7", GREEN)]
    x = 1.2
    for i, (t, fc, ec) in enumerate(steps):
        box(ax, x, 15, 10.6, 11, t, fc=fc, ec=ec, fs=6.5)
        if i < len(steps) - 1: arrow(ax, (x + 11.2, 20.5), (x + 12.4, 20.5))
        x += 12.4
    ax.text(38, 10.2, "Contrôles : citation source littérale · responsable déduit de la citation · rejet des passages sans décision ·\n"
            "marqueurs d'ambiguïté → needs_clarification · proposition « règles seules » → clarification obligatoire", ha="center", fontsize=6.5, color=GREY, linespacing=1.5)
    ax.text(38, 3.2, "Erreur Ollama (timeout, connexion, JSON invalide) → HTTP 502 explicite, aucune proposition créée (mode API).\n"
            "En réunion en direct : repli automatique sur le moteur de règles (« rules-fallback »).", ha="center", fontsize=6.5, color=RED, linespacing=1.5)
    save(fig, "f_pipeline.png")


# 4 --- flux temps réel -----------------------------------------------------------
def f_live():
    fig, ax = canvas(76, 38)
    ax.text(38, 35.4, "Flux de la réunion en direct (consentement → proposition → validation)", ha="center", fontsize=9, fontweight="bold", color=NAVY)
    r1 = [("Consentement\nexplicite micro", "#FEF3C7", AMBER), ("Capture micro\nWAV 16 kHz mono", "#DBEAFE", BLUE),
          ("STT local\nfaster-whisper", "#ECFEFF", CYAN), ("Segments\n(dédoublonnés)", "#F1F5F9", GREY)]
    r2 = [("Analyse incrémentale\n(anti-rebond 8 s)", "#DBEAFE", BLUE), ("Propositions +\npreuve + confiance", "#DBEAFE", BLUE),
          ("Question de\nl'agent (≤ 1)", "#FEF3C7", AMBER), ("Validation\nhumaine", "#DCFCE7", GREEN)]
    for row, y in ((r1, 23), (r2, 7)):
        x = 2
        for i, (t, fc, ec) in enumerate(row):
            box(ax, x, y, 15.5, 8, t, fc=fc, ec=ec, fs=6.7)
            if i < 3: arrow(ax, (x + 16.2, y + 4), (x + 17.4, y + 4))
            x += 18.5
    arrow(ax, (63, 22.6), (10, 15.8), rad=-0.1, color=GREY)
    ax.text(38, 20.2, "nouveaux segments", fontsize=6.4, color=GREY, ha="center")
    ax.text(2, 1.8, "Saisie manuelle : même flux, sans micro ni STT (cas de la démonstration sur ce poste).", fontsize=6.4, color=GREY)
    save(fig, "f_live.png")


# 5 --- base de données ----------------------------------------------------------------
def f_er():
    fig, ax = canvas(76, 62)
    ax.text(38, 59.6, "Modèle de données (SQLite) — tables d'origine et tables « direct »", ha="center", fontsize=9.2, fontweight="bold", color=NAVY)

    def table(x, ytop, name, lines, c):
        w, lh = 23, 2.9
        h = 4.2 + lh * len(lines) + 1.2
        y = ytop - h
        ax.add_patch(Rectangle((x, y), w, h, fc="white", ec=c, lw=1.4))
        ax.add_patch(Rectangle((x, ytop - 4.2), w, 4.2, fc=c, ec=c))
        ax.text(x + 1, ytop - 2.1, name, color="white", fontsize=7, fontweight="bold", va="center")
        for i, l in enumerate(lines):
            ax.text(x + 1, ytop - 4.2 - 1.9 - i * lh, l, fontsize=5.8, va="center", color=NAVY)
        return y, h
    table(2, 55, "meetings", ["id PK", "title", "transcript", "participants (JSON)", "created_at"], BLUE)
    table(27, 55, "proposals", ["id PK · meeting_id FK", "text · source_quote", "assignee · due_date", "needs_clarification", "status", "position"], BLUE)
    table(52, 55, "actions", ["id PK · meeting_id FK", "proposal_id FK", "title · assignee · due_date", "status · proof_link"], BLUE)
    table(2, 30, "live_sessions", ["meeting_id FK (unique)", "mic_consent", "audio_persisted = false", "agent_mode · fréquence", "analysis_status"], CYAN)
    table(27, 30, "transcript_segments", ["meeting_id FK · seq", "client_id (unique)", "speaker · text", "source · edited"], CYAN)
    table(52, 30, "history_events", ["seq PK · id (UUID)", "action_id · proposal_id", "meeting_id · actor", "event_type", "old/new_status · comment", "timestamp"], BLUE)
    ax.text(2, 7.5, "Autres tables « direct » : live_proposal_meta · live_insights · agent_questions\n· meeting_participants · notification_log", fontsize=6.4, color=CYAN, va="center", linespacing=1.5)
    for (x1, x2) in ((25, 27), (50, 52)):
        ax.plot([x1, x2], [50, 50], color=GREY, lw=1.2)
    ax.text(26, 51.2, "1—N", fontsize=5.8, color=GREY, ha="center"); ax.text(51, 51.2, "1—0..1", fontsize=5.8, color=GREY, ha="center")
    arrow(ax, (63.5, 39), (63.5, 30.2), color=GREY, style="-")
    ax.text(64.5, 34.6, "1—N", fontsize=5.8, color=GREY)
    ax.text(2, 2.6, "■ bleu : schéma initial (MVP)    ■ cyan : ajout additif « direct »\ncreate_all : aucune table existante n'est modifiée", fontsize=6.2, color=GREY, va="center", linespacing=1.5)
    save(fig, "f_er.png")


# 6 --- n8n --------------------------------------------------------------------------------
def f_n8n():
    fig, ax = canvas(76, 32)
    ax.text(38, 29.2, "Intégration n8n : événements métier et rappels (mode simulation)", ha="center", fontsize=9.2, fontweight="bold", color=NAVY)
    box(ax, 1.5, 15, 14, 9, "Backend\nemit_event()\nthread daemon", fc="#EFF6FF", fs=6.6)
    box(ax, 19.5, 15, 16, 9, "Webhook n8n\nHeader Auth\nX-M2A-Webhook-Token", fc="#FEF3C7", ec=AMBER, fs=6.2)
    box(ax, 39.5, 15, 15, 9, "Validate →\nRoute Event Type\n(4 événements)", fc="#FEF3C7", ec=AMBER, fs=6.2)
    box(ax, 58.5, 15, 16, 9, "Simulated Audit Log\nemail_sent = false\nHTTP 200 / 400", fc="#FEF3C7", ec=AMBER, fs=6.2)
    for a, b in ((16, 19), (36, 39), (55, 58)): arrow(ax, (a, 19.5), (b, 19.5), color=AMBER)
    box(ax, 19.5, 2.5, 18, 8.5, "M2A_ACTION_REMINDER\nlot d'actions → BLOCKED /\nIN_REVIEW / en retard", fc="#FEF3C7", ec=AMBER, fs=5.9)
    box(ax, 41, 2.5, 33.5, 8.5, "M2A_MEETING_NOTIFY (workflows-real-email/)\ne-mail réel : non activé par défaut, liste blanche", fc="#FEF2F2", ec=RED, fs=6.2, ls="--")
    ax.text(1.5, 6.6, "Un échec n8n n'interrompt\njamais l'action métier\n(timeout 2 s, jeton masqué)", fontsize=5.9, color=GREY, va="center", linespacing=1.4)
    save(fig, "f_n8n.png")


# 7 --- processus d'innovation --------------------------------------------------------------
def f_process():
    fig, ax = canvas(76, 36)
    ax.text(38, 33.4, "Processus d'innovation du cours appliqué à MEETING2ACTION AI", ha="center", fontsize=9, fontweight="bold", color=NAVY)
    st = [("1 Exploration", "Besoins, benchmark,\nPESTEL, acteurs", GREEN),
          ("2 Idéation", "SCAMPER,\nalternatives S1–S5", GREEN),
          ("3 Convergence", "Matrice pondérée,\nKano, QFD", GREEN),
          ("4 Prototype", "MVP de 15 jours,\n3 branches parallèles", GREEN),
          ("5 Expérim.", "tests automatisés,\nAPI isolée, scénarios", AMBER),
          ("6 Implément.", "auth. de production,\ndéploiement : à faire", RED)]
    for i, (t, d, c) in enumerate(st):
        x = 1.2 + i * 12.4
        y = 5 + i * 1.8
        ax.add_patch(Rectangle((x, y), 11.2, 15.5, fc="white", ec=c, lw=1.6))
        ax.add_patch(Rectangle((x, y + 10.2), 11.2, 5.3, fc=c, ec=c))
        ax.text(x + 5.6, y + 12.8, t, color="white", ha="center", va="center", fontsize=6.6, fontweight="bold")
        ax.text(x + 5.6, y + 5, d, ha="center", va="center", fontsize=5.7, color=NAVY, linespacing=1.4)
    ax.text(2, 1.6, "■ vert : réalisé / documenté      ■ orange : partiel      ■ rouge : non réalisé", fontsize=6.6, color=GREY)
    save(fig, "f_process.png")


# 8 --- Kano --------------------------------------------------------------------------------
def f_kano():
    fig, ax = plt.subplots(figsize=(6.6, 3.8))
    x = np.linspace(0, 1, 100)
    ax.plot(x, 2 * x - 1, color=BLUE, lw=2, label="Performance (proportionnelle)")
    ax.plot(x, -1 + 1.0 * (1 - np.exp(-4 * x)), color=RED, lw=2, label="Base (indispensable)")
    ax.plot(x, -0.05 + 1.05 * x ** 2.2, color=GREEN, lw=2, label="Attractif (enthousiasme)")
    ax.axhline(0, color="k", lw=0.8)
    ax.set_xlabel("Niveau de réalisation de la fonction  →", fontsize=8); ax.set_ylabel("Satisfaction du client", fontsize=8)
    ax.set_xticks([]); ax.set_yticks([])
    ax.annotate("Création de réunion, liste des tâches,\nhistorique fiable, validation humaine", (0.62, -0.30), xytext=(0.52, -0.75), fontsize=7, color=RED, arrowprops=dict(arrowstyle="-", color=RED))
    ax.annotate("Précision de l'extraction,\ndélai, suivi des retards", (0.30, -0.40), xytext=(0.02, 0.30), fontsize=7, color=BLUE, arrowprops=dict(arrowstyle="-", color=BLUE))
    ax.annotate("Citation source, agent de clarification,\ntraitement local", (0.86, 0.72), xytext=(0.42, 0.55), fontsize=7, color=GREEN, arrowprops=dict(arrowstyle="-", color=GREEN))
    ax.legend(loc="upper left", fontsize=6.8, frameon=False)
    ax.set_ylim(-1.1, 1.15)
    ax.set_title("Modèle de Kano — classement a priori des fonctions (non issu d'un questionnaire)", fontsize=8.2, color=NAVY)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    save(fig, "f_kano.png")


# 9 --- acteurs --------------------------------------------------------------------------------
def f_stake():
    fig, ax = canvas(76, 55)
    cx, cy = 38, 29
    for r, c in ((24, "#F1F5F9"), (16.5, "#DBEAFE"), (8, "#BFDBFE")):
        ax.add_patch(Circle((cx, cy), r, fc=c, ec=BLUE, lw=0.8))
    ax.text(cx, cy, "MEETING2\nACTION AI", ha="center", va="center", fontsize=7, fontweight="bold", color=NAVY)
    items = [(cx, cy + 12.4, "Organisateur (chef de projet)  ·  Collaborateurs"), (cx - 12.2, cy + 5, "Participants"), (cx + 12.2, cy + 5, "Jury / viewer"),
             (cx - 10.5, cy - 11.5, "Direction /\nmanagers"), (cx + 10.5, cy - 11.5, "Équipe projet\n+ encadrant"),
             (cx - 20, cy + 19, "Fournisseurs techniques :\nOllama/Qwen, n8n,\nnavigateur"), (cx + 20, cy + 19, "Régulation :\nCNDP, RGPD"),
             (cx, cy - 21, "Concurrents / substituts : Fireflies, Otter, Fellow, Copilot")]
    for x, y, t in items:
        ax.text(x, y, t, ha="center", va="center", fontsize=6.2, color=NAVY, linespacing=1.25)
    ax.text(2, 0.8, "Centre : utilisateurs directs · anneau intermédiaire : parties prenantes internes · anneau externe : environnement", fontsize=6.1, color=GREY)
    save(fig, "f_stake.png")


# 10 --- carte d'empathie -----------------------------------------------------------------------
def f_empathy():
    fig, ax = canvas(76, 46)
    ax.text(38, 43.4, "Carte d'empathie — persona fictif « Amine, chef de projet » (hypothèses)", ha="center", fontsize=8.8, fontweight="bold", color=NAVY)
    Z = [(1, 22.5, 23.3, 18.5, "DIT", "« On a décidé quoi, déjà ? »\n« Qui s'en occupe ? »", BLUE),
         (26.3, 22.5, 23.3, 18.5, "PENSE", "« Si je n'écris rien,\nrien ne sera fait. »\nCraint d'oublier\nun engagement", BLUE),
         (51.6, 22.5, 23.3, 18.5, "FAIT", "Prend des notes,\nenvoie un compte rendu,\nrelance par message", BLUE),
         (1, 2, 23.3, 18.5, "RESSENT", "Frustration (relances),\nanxiété de l'oubli,\nsoulagement si tout\nest tracé", CYAN),
         (26.3, 2, 23.3, 18.5, "DOULEURS", "Décisions perdues,\nactions sans responsable\nni date, suivi dispersé", RED),
         (51.6, 2, 23.3, 18.5, "GAINS", "Actions claires, validées\net suivies ; moins de\nrelances ; preuve de\nréalisation", GREEN)]
    for x, y, w, h, t, d, c in Z:
        ax.add_patch(Rectangle((x, y), w, h, fc="white", ec=c, lw=1.4))
        ax.add_patch(Rectangle((x, y + h - 3.8), w, 3.8, fc=c, ec=c))
        ax.text(x + w / 2, y + h - 1.9, t, ha="center", va="center", color="white", fontsize=7, fontweight="bold")
        ax.text(x + w / 2, y + (h - 3.8) / 2, d, ha="center", va="center", fontsize=6.2, color=NAVY, linespacing=1.4)
    save(fig, "f_empathy.png")


# 11 --- maison de la qualité ------------------------------------------------------------------------
SHORT = {"T1": "Rappel d'extraction", "T2": "Précision des propositions", "T3": "Citation source littérale", "T4": "Tâches sans approbation",
         "T5": "Durée d'extraction", "T6": "Transitions journalisées", "T7": "Appels tiers par défaut", "T8": "Clics d'approbation", "T9": "Tests réussis"}


def f_hoq():
    scores, pct = A.qfd_scores()
    nW, nH = len(A.WHATS), len(A.HOWS)
    cw, rh, hdr = 4.6, 3.1, 13
    x0, wq, wi = 1, 24, 3.6
    gx = x0 + wq + wi
    W = gx + nH * cw + 1.5
    foot = 3 * 3.2
    ymat_top = foot + nW * rh
    yhdr_top = ymat_top + hdr
    roof_h = nH * cw / 2
    H = yhdr_top + roof_h + 7
    fig, ax = canvas(W, H)
    ax.text(1, H - 2.2, "Maison de la Qualité (QFD) — MEETING2ACTION AI", fontsize=9.6, fontweight="bold", color=NAVY)
    ax.text(1, H - 4.6, "Relations : ◎ forte = 9 · ○ moyenne = 3 · △ faible = 1   |   Toit : + synergie, – compromis   |   notes = jugements d'équipe", fontsize=5.6, color=GREY)
    # toit
    ax.add_patch(Polygon([(gx, yhdr_top), (gx + nH * cw / 2, yhdr_top + roof_h), (gx + nH * cw, yhdr_top)], closed=True, fc="#F8FAFC", ec=BLUE, lw=1))
    for i in range(nH):
        for j in range(i + 1, nH):
            cxm = gx + (i + j + 1) * cw / 2
            cym = yhdr_top + (j - i) * cw / 2
            ax.add_patch(Polygon([(cxm - cw / 2, cym), (cxm, cym + cw / 2), (cxm + cw / 2, cym), (cxm, cym - cw / 2)], closed=True, fc="none", ec="#CBD5E1", lw=0.4))
    codes = [h[0] for h in A.HOWS]
    for (a, b), sgn in A.ROOF.items():
        i, j = sorted((codes.index(a), codes.index(b)))
        cxm = gx + (i + j + 1) * cw / 2
        cym = yhdr_top + (j - i) * cw / 2
        pos = sgn == "+"
        ax.add_patch(Polygon([(cxm - cw / 2, cym), (cxm, cym + cw / 2), (cxm + cw / 2, cym), (cxm, cym - cw / 2)], closed=True, fc="#DCFCE7" if pos else "#FEE2E2", ec=GREEN if pos else RED, lw=0.8))
        ax.text(cxm, cym, "+" if pos else "–", ha="center", va="center", fontsize=7.5, fontweight="bold", color=GREEN if pos else RED)
    # entêtes COMMENT
    ax.add_patch(Rectangle((gx, ymat_top), nH * cw, hdr, fc=LIGHT, ec=BLUE, lw=1))
    for j, (t, *_r) in enumerate(A.HOWS):
        ax.text(gx + j * cw + cw / 2, ymat_top + hdr / 2, f"{t}  {SHORT[t]}", rotation=90, ha="center", va="center", fontsize=5.4, color=NAVY)
    ax.text(x0 + wq / 2, ymat_top + 1.5, "QUOI (voix du client)", ha="center", fontsize=6.8, fontweight="bold", color=NAVY)
    ax.text(x0 + wq + wi / 2, ymat_top + 1.5, "Imp.", ha="center", fontsize=6, fontweight="bold", color=NAVY)
    # matrice
    ax.add_patch(Rectangle((x0, foot), wq + wi + nH * cw, nW * rh, fc="white", ec=BLUE, lw=1))
    sym = {9: "◎", 3: "○", 1: "△"}
    for i, (b, lab, imp, _k) in enumerate(A.WHATS):
        y = ymat_top - (i + 1) * rh
        ax.plot([x0, gx + nH * cw], [y, y], color="#CBD5E1", lw=0.5)
        short = lab if len(lab) < 47 else lab[:45] + "…"
        ax.text(x0 + 0.4, y + rh / 2, f"{b} {short}", va="center", fontsize=5.1, color=NAVY)
        ax.text(x0 + wq + wi / 2, y + rh / 2, str(imp), va="center", ha="center", fontsize=7, fontweight="bold", color=BLUE)
        for j, (t, *_r) in enumerate(A.HOWS):
            w = A.REL.get(b, {}).get(t, 0)
            if w: ax.text(gx + j * cw + cw / 2, y + rh / 2, sym[w], ha="center", va="center", fontsize=8.2 if w == 9 else 7, color=NAVY)
    for j in range(nH + 1):
        ax.plot([gx + j * cw, gx + j * cw], [foot, ymat_top + hdr], color="#CBD5E1", lw=0.5)
    # pied
    rows = [("Importance (Σ imp × poids)", [str(scores[t]) for t, *_ in A.HOWS], True),
            ("Importance relative (%)", [f"{pct[t]}" for t, *_ in A.HOWS], False),
            ("Cible", [h[3] for h in A.HOWS], False)]
    for k, (lab, vals, bold) in enumerate(rows):
        y = foot - (k + 1) * 3.2
        ax.add_patch(Rectangle((x0, y), wq + wi + nH * cw, 3.2, fc=LIGHT if k == 0 else "white", ec=BLUE, lw=0.7))
        ax.text(x0 + 0.4, y + 1.6, lab, fontsize=5.6, va="center", fontweight="bold", color=NAVY)
        for j, v in enumerate(vals):
            ax.text(gx + j * cw + cw / 2, y + 1.6, v, ha="center", va="center", fontsize=6.4, fontweight="bold" if bold else "normal", color=NAVY)
    save(fig, "f_hoq.png")


# 12 --- chronologie de développement --------------------------------------------------------------------------
def f_timeline():
    fig, ax = canvas(76, 26)
    ev = [("0c074a4", "Initialisation\n+ contrat API"), ("5ba3073", "Backend\nFastAPI"), ("0ae458b", "Frontend\nReact"),
          ("5b22eee", "n8n"), ("b77cd1f", "Extraction\nLLM Ollama"), ("5f81f41", "n8n\nHeader Auth"), ("7c7715f", "Réunion en\ndirect (back)"), ("78312cf", "Salle live\n(front)")]
    ax.plot([5, 71], [13, 13], color=BLUE, lw=2)
    for i, (h, t) in enumerate(ev):
        x = 5 + i * 66 / (len(ev) - 1)
        ax.add_patch(Circle((x, 13), 1.2, fc=CYAN if i >= 6 else BLUE, ec="white", lw=1))
        up = i % 2 == 0
        ax.text(x, 19.5 if up else 6.5, t, ha="center", va="center", fontsize=6.2, color=NAVY, linespacing=1.25)
        ax.text(x, 15.8 if up else 10.2, h, ha="center", va="center", fontsize=5.4, color=GREY, family="monospace")
    save(fig, "f_timeline.png")


if __name__ == "__main__":
    for f in (f_arch, f_state, f_pipeline, f_live, f_er, f_n8n, f_process, f_kano, f_stake, f_empathy, f_hoq, f_timeline):
        f()
    print("ok", sorted(os.listdir(OUT)))
