"""Extraction **déterministe et simulée** de propositions d'actions.

Aucun LLM n'est utilisé : la transcription est analysée par des règles
textuelles reproductibles (lexique de verbes d'action, participants,
dates explicites). Le même texte donne toujours les mêmes propositions.

Principes :
- jamais de responsable inventé : l'assigné n'est retenu que s'il est
  explicitement nommé dans la phrase ;
- jamais d'échéance inventée : seules les dates **explicites** (ISO,
  ``9 décembre 2026``, ``09/12/2026``) sont retenues, jamais les
  expressions relatives (« semaine prochaine », « vendredi ») ;
- chaque proposition conserve l'extrait source exact de la transcription ;
- les phrases ambiguës ou hypothétiques sont marquées
  ``needs_clarification``.

Un LLM/JEV pourra être branché plus tard comme connecteur **facultatif** ;
cela ne change pas ce module ni le contrat.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from datetime import date

# ----------------------------------------------------------------- helpers


def strip_accents(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text)
    return "".join(char for char in normalized if not unicodedata.combining(char))


def _fold(text: str) -> str:
    """forme repliée (sans accents, minuscules) pour les comparaisons."""
    return strip_accents(text).lower()


# ------------------------------------------------------------- segmentation

SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|\n+")


def split_sentences(transcript: str) -> list[str]:
    return [part.strip() for part in SENTENCE_SPLIT_RE.split(transcript) if part.strip()]


# ------------------------------------------------------- lexique d'actions

# Formes conjuguées (repliées) → infinitif affiché.
VERB_FORMS: dict[str, str] = {
    # finaliser
    "finalise": "finaliser", "finalisent": "finaliser", "finalisons": "finaliser",
    "finalisera": "finaliser", "finaliserons": "finaliser", "finalisait": "finaliser",
    "finaliser": "finaliser",
    # envisager
    "envisage": "envisager", "envisagent": "envisager", "envisageons": "envisager",
    "envisagera": "envisager", "envisager": "envisager",
    # rédiger
    "redige": "rédiger", "redigent": "rédiger", "redigeons": "rédiger",
    "redigera": "rédiger", "rediger": "rédiger",
    # vérifier
    "verifie": "vérifier", "verifient": "vérifier", "verifions": "vérifier",
    "verifiera": "vérifier", "verifier": "vérifier",
    # reporter
    "reporte": "reporter", "reportent": "reporter", "reportons": "reporter",
    "reportera": "reporter", "reporter": "reporter",
    # préparer
    "prepare": "préparer", "preparent": "préparer", "preparons": "préparer",
    "preparer": "préparer",
    # organiser
    "organise": "organiser", "organisent": "organiser", "organisons": "organiser",
    "organiser": "organiser",
    # tester
    "teste": "tester", "testent": "tester", "testons": "tester", "tester": "tester",
    # relancer
    "relance": "relancer", "relancent": "relancer", "relancons": "relancer",
    "relancer": "relancer",
    # affecter / assigner
    "affecte": "affecter", "affectent": "affecter", "affecter": "affecter",
    "assigne": "assigner", "assignent": "assigner", "assigner": "assigner",
    # définir
    "definit": "définir", "definissent": "définir", "definissons": "définir",
    "definir": "définir",
    # publier / envoyer / partager
    "publie": "publier", "publient": "publier", "publier": "publier",
    "envoie": "envoyer", "envoient": "envoyer", "envoyer": "envoyer",
    "partage": "partager", "partagent": "partager", "partager": "partager",
    # planifier
    "planifie": "planifier", "planifient": "planifier", "planifier": "planifier",
}

# amorces impersonnelles qui signalent une action à venir.
IMPERSONAL_TRIGGERS = [
    "il faudra", "il faut", "il serait necessaire de", "il reste a",
    "a faire", "todo", "a prendre en charge", "a mettre en place",
]

AMBIGUITY_MARKERS = [
    "ambigu", "a clarifier", "a confirmer", "a voir", "a determiner",
    "a preciser", "a debattre", "peut-etre", "eventuellement", "si possible",
    "non precise", "non determine", "non attribue", "sans responsable",
    "pas clair", "imprecis", "flou", "lequel", "laquelle",
]

TENTATIVE_MARKERS = [
    "envisage", "envisager", "pourrait", "pourrions", "probablement",
    "sans doute", "propose de",
]

# ------------------------------------------------------------- échéances

MONTHS = {
    "janvier": 1, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6,
    "juillet": 7, "aout": 8, "septembre": 9, "octobre": 10, "novembre": 11,
    "decembre": 12,
}
ISO_DATE_RE = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
FRENCH_LONG_RE = re.compile(
    r"\b(\d{1,2})\s+(?:er\s+)?(" + "|".join(MONTHS) + r")(?:\s+(\d{4}))?\b"
)
FRENCH_SHORT_RE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")


def parse_due_date(sentence: str) -> date | None:
    """Extrait une échéance **explicite** ; renvoie ``None`` sinon.

    Les formulations relatives (« demain », « vendredi », « semaine
    prochaine ») ne sont volontairement pas interprétées afin de ne jamais
    inventer d'échéance.
    """
    folded = _fold(sentence)

    match = ISO_DATE_RE.search(folded)
    if match:
        return _safe_date(int(match.group(1)), int(match.group(2)), int(match.group(3)))

    match = FRENCH_SHORT_RE.search(folded)
    if match:
        return _safe_date(int(match.group(3)), int(match.group(2)), int(match.group(1)))

    match = FRENCH_LONG_RE.search(folded)
    if match:
        year = match.group(3)
        if not year:
            # Année absente → aucune invention : échéance inconnue.
            return None
        return _safe_date(int(year), MONTHS[match.group(2)], int(match.group(1)))

    return None


def _safe_date(year: int, month: int, day: int) -> date | None:
    try:
        return date(year, month, day)
    except ValueError:
        return None


# -------------------------------------------------------------- assignés


def find_assignees(sentence: str, participants: list[str]) -> list[str]:
    """Participants explicitement nommés dans la phrase (dans l'ordre)."""
    folded = " " + _fold(sentence) + " "
    found: list[str] = []
    for name in participants:
        clean = name.strip()
        if not clean:
            continue
        if re.search(rf"(?<![\w-]){_fold(clean)}(?![\w-])", folded):
            found.append(clean)
    return found


# ---------------------------------------------------------------- titre


LEADING_SUBJECTS = [
    "il faudra que", "il faudra", "il faut que", "il faut",
    "il serait necessaire de", "il reste a", "nous devons", "nous allons",
    "on doit", "nous", "je", "tu", "vous", "il", "elle", "on", "ils", "elles",
]

TRAILING_NOTE_RE = re.compile(
    r"[,;]\s*(?:a|à)\s+(?:clarifier|confirmer|voir|determiner|preciser|debattre).*",
    re.IGNORECASE,
)


def build_title(sentence: str, assignee: str | None = None) -> str:
    """Produit un titre action à partir de la phrase source."""
    text = sentence.strip()
    # On ne garde que la première clause (la note d'ambiguïté est après « : »).
    text = text.split(":", 1)[0]
    text = TRAILING_NOTE_RE.sub("", text)
    text = text.strip().rstrip(".!?").strip()

    # Retrait du sujet nommé en tête de phrase.
    if assignee:
        folded = _fold(text)
        name = _fold(assignee)
        if folded.startswith(name) and len(text) > len(assignee):
            text = text[len(assignee):].lstrip()

    # Retrait des amorces impersonnelles / pronoms.
    folded = _fold(text)
    for subject in LEADING_SUBJECTS:
        if folded.startswith(subject) and len(text) > len(subject):
            text = text[len(subject):].lstrip()
            folded = _fold(text)
            break

    # Première forme conjuguée → infinitif.
    parts = text.split(" ", 1)
    if parts:
        key = _fold(parts[0]).strip(".,;:")
        infinitive = VERB_FORMS.get(key)
        if infinitive:
            text = infinitive + ((" " + parts[1]) if len(parts) > 1 else "")

    text = text.strip()
    if not text:
        text = sentence.strip().rstrip(".!?").strip()
    return text[0].upper() + text[1:] if text else text


# --------------------------------------------------------------- pipeline


@dataclass(frozen=True)
class ExtractedProposal:
    """Résultat déterministe de l'analyse d'une phrase."""

    text: str
    source_quote: str
    assignee: str | None
    due_date: date | None
    needs_clarification: bool


def _has_action_trigger(folded: str) -> bool:
    if any(re.search(rf"(?<![\w-]){re.escape(verb)}(?![\w-])", folded) for verb in VERB_FORMS):
        return True
    return any(trigger in folded for trigger in IMPERSONAL_TRIGGERS)


def _needs_clarification(folded: str, assignees: list[str]) -> bool:
    if len(assignees) > 1:
        return True
    if any(marker in folded for marker in AMBIGUITY_MARKERS):
        return True
    return any(marker in folded for marker in TENTATIVE_MARKERS)


def extract_actions(
    transcript: str,
    participants: list[str] | None = None,
    limit: int = 10,
) -> list[ExtractedProposal]:
    """Analyse déterministe d'une transcription → propositions d'actions."""
    participants = participants or []
    results: list[ExtractedProposal] = []

    for sentence in split_sentences(transcript):
        folded = _fold(sentence)
        if not _has_action_trigger(folded):
            continue

        assignees = find_assignees(sentence, participants)
        assignee = assignees[0] if len(assignees) == 1 else None

        results.append(
            ExtractedProposal(
                text=build_title(sentence, assignee),
                source_quote=sentence,
                assignee=assignee,
                due_date=parse_due_date(sentence),
                needs_clarification=_needs_clarification(folded, assignees),
            )
        )
        if len(results) >= limit:
            break

    return results
