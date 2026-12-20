"""Conservative checks for spoken interventions, scoped to one meeting."""
import re

from sqlalchemy import select

from . import extraction
from .live_models import MeetingParticipant, TranscriptSegment


def normalize(text):
    return " ".join(extraction._fold(text).replace("’", "'").split())


COMMITMENT = re.compile(
    r"\b(?:il (?:nous )?(?:faut|faudra|reste a)|on (?:doit|va)|nous (?:devons|allons)|"
    r"je (?:vais|dois|m'engage a)|a faire|tache a faire|qui (?:va|peut|doit))\b"
)
DESCRIPTION = re.compile(
    r"\b(?:capable de|permet(?:tra)? (?:de|aux)|sert a|fonctionnalite|"
    r"l'utilisateur peut|les utilisateurs peuvent|l'objectif est|le but est)\b|"
    r"\b(?:agent|assistant|chatbot|rag|systeme|outil|application|modele|robot|logiciel)"
    r" (?:doit|peut|va|pourra|pose|repond|cherche|traite|genere|retrouve|analyse)\b"
)
CAPABILITY = re.compile(
    r"\b(?:il (?:nous )?(?:faut|faudra)|on (?:doit|va)|nous (?:devons|allons)) "
    r"(?:pouvoir|etre (?:capable|en mesure) de|que (?:le |la |l')?"
    r"(?:systeme|rag|assistant|agent|application|chatbot|modele|utilisateur))\b"
)
TECHNICAL = re.compile(
    r"\b(?:technique|rag|api|back[- ]?end|front[- ]?end|serveur|base de donnees|"
    r"deploiement|indexation|pipeline|code source)\b"
)
ROLE = r"(?:responsable|respo|referent|chef) (?:de la partie |du volet |de l'equipe )?technique"
NEGATIVE = re.compile(r"\b(?:pas|plus de responsable|jamais|annule|peut-etre|ou bien)\b")


def description(quote):
    text = normalize(quote)
    if re.match(r"^(?:merci|bonjour|d'accord|ok)\b", text) and len(text.split()) <= 4:
        return True
    return bool(CAPABILITY.search(text) or (DESCRIPTION.search(text) and not COMMITMENT.search(text)))


def needs_spoken_owner(quote):
    text = normalize(quote)
    return bool(COMMITMENT.search(text) and not NEGATIVE.search(text) and not description(quote))


def technical_owner(session, meeting):
    """Use an explicit role, never just a nearby name or a developer job title."""
    owners = {
        member.full_name for member in session.scalars(
            select(MeetingParticipant).where(MeetingParticipant.meeting_id == meeting.id)
        ) if member.attendance != "absent" and re.fullmatch(ROLE, normalize(member.role))
    }
    participants = list(meeting.participants or [])
    for text in session.scalars(select(TranscriptSegment.text).where(
        TranscriptSegment.meeting_id == meeting.id
    )):
        for sentence in extraction.split_sentences(text):
            line = normalize(sentence).strip(" .!")
            line = re.sub(
                r"^(?:pour |c'est |sur )?(?:la |une )?partie technique[, :] +"
                r"(?:le |la )?(?:respo|responsable)(?: technique)?\b",
                "responsable technique", line,
            )
            if not re.search(ROLE, line):
                continue
            if NEGATIVE.search(line) or "?" in line:
                return None
            names = extraction.find_assignees(line, participants)
            if len(names) != 1:
                return None
            name = re.escape(normalize(names[0]))
            if re.fullmatch(
                rf"(?:c'est )?{name},? (?:est |c'est )?(?:le |la )?{ROLE}|"
                rf"(?:le |la )?{ROLE}[,:]? (?:est |c'est )?{name}", line
            ):
                owners.add(names[0])
    return next(iter(owners)) if len(owners) == 1 else None
