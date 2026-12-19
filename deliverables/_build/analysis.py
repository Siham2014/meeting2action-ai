"""Données d'analyse partagées (QFD, matrice de priorisation) — calculées, jamais saisies à la main.

Les notes (importance 1-5, scores 1-5, poids 1/3/9) sont des JUGEMENTS ANALYTIQUES
de l'équipe reconstitués a posteriori : elles ne proviennent d'aucune enquête.
"""

# ---------- QFD ----------
WHATS = [  # (code, besoin client, importance 1-5, type Kano)
    ("B1", "Ne perdre aucune décision ni action de la réunion", 5, "Performance"),
    ("B2", "Savoir qui fait quoi et pour quand", 5, "Performance"),
    ("B3", "Garder le contrôle : rien n'est créé sans mon accord", 5, "Base"),
    ("B4", "Suivre l'avancement, les blocages et les retards", 4, "Performance"),
    ("B5", "Garder les échanges confidentiels (traitement local)", 4, "Attractif"),
    ("B6", "Gagner du temps sur le compte rendu", 4, "Performance"),
    ("B7", "Disposer d'une preuve et d'une trace des décisions", 3, "Base"),
    ("B8", "Utiliser l'outil sans formation", 3, "Base"),
]
HOWS = [  # (code, exigence de conception mesurable, unité, cible)
    ("T1", "Rappel d'extraction", "%", "≥ 90"),
    ("T2", "Précision des propositions", "%", "≥ 80"),
    ("T3", "Propositions avec citation source littérale", "%", "100"),
    ("T4", "Tâches créées sans approbation humaine", "%", "0"),
    ("T5", "Durée d'extraction (réunion 15 min)", "s", "≤ 60"),
    ("T6", "Transitions d'état journalisées", "%", "100"),
    ("T7", "Appels vers services tiers par défaut", "nb", "0"),
    ("T8", "Clics pour approuver une proposition", "nb", "≤ 2"),
    ("T9", "Tests automatisés réussis", "%", "100"),
]
# relations[b][t] ∈ {0,1,3,9}
REL = {
    "B1": {"T1": 9, "T2": 3, "T3": 1, "T5": 1},
    "B2": {"T1": 3, "T2": 9, "T3": 3, "T6": 1},
    "B3": {"T4": 9, "T3": 3, "T8": 3, "T2": 1},
    "B4": {"T6": 9, "T9": 3, "T5": 1},
    "B5": {"T7": 9},
    "B6": {"T5": 9, "T1": 3, "T2": 3, "T8": 3},
    "B7": {"T3": 9, "T6": 9, "T4": 1},
    "B8": {"T8": 9, "T9": 1},
}
# toit : corrélations entre exigences de conception  (+ / - )
ROOF = {
    ("T1", "T2"): "-",   # compromis rappel / précision
    ("T1", "T5"): "-",   # plus de rappel (plus de passes) = plus lent
    ("T2", "T3"): "+",   # citation littérale filtre les faux positifs
    ("T3", "T4"): "+",
    ("T4", "T8"): "-",   # approbation humaine ajoute un clic
    ("T6", "T5"): "-",   # journalisation coûte un peu de temps
    ("T7", "T1"): "-",   # modèle local compact vs qualité
    ("T7", "T5"): "-",   # CPU local plus lent qu'un cloud
    ("T9", "T6"): "+",
}


def qfd_scores():
    out = {}
    for t, *_ in HOWS:
        out[t] = sum(imp * REL.get(b, {}).get(t, 0) for b, _, imp, _ in WHATS)
    tot = sum(out.values())
    return out, {t: round(100 * v / tot, 1) for t, v in out.items()}


# ---------- Matrice de priorisation pondérée (Ch. 3) ----------
CRITERIA = [("Impact client", 35), ("Faisabilité (15 jours)", 25), ("Confidentialité", 20),
            ("Coût", 10), ("Différenciation", 10)]
ALTS = [
    ("S1 Bot SaaS rejoignant les visioconférences", [4, 1, 2, 1, 2]),
    ("S2 Plug-in Teams / Zoom", [4, 2, 2, 2, 2]),
    ("S3 Compte rendu automatique seul", [2, 4, 3, 4, 1]),
    ("S4 Propositions IA + validation humaine + suivi", [5, 4, 5, 4, 4]),
    ("S5 Exécution automatique sans validation", [3, 4, 3, 4, 3]),
]


def matrix_scores():
    res = []
    for name, sc in ALTS:
        res.append((name, sc, round(sum(s * w for s, (_, w) in zip(sc, CRITERIA)) / 100, 2)))
    return res


if __name__ == "__main__":
    print(qfd_scores())
    for r in matrix_scores():
        print(r)
