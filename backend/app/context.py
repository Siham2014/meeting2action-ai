"""Meeting-local evidence pass shared by imported and incremental transcripts."""
import re
from dataclasses import dataclass
from datetime import date

from . import extraction
from .voice_context import normalize, description

AI = re.compile(r"\b(?:ai|ia|intelligence artificielle|artificial intelligence|llms?|rag|assistant intelligent|intelligent assistant)\b")
BROAD = re.compile(r"\b(?:ai|ia|intelligence artificielle|artificial intelligence)\b")
ROLE = re.compile(
    r"\b(?:handles|will take care of|is responsible for|will work on|"
    r"prend en charge|s'occupe de|se charge de|est responsable de|est en charge de|gere|va travailler sur)\b"
)
SUGGEST = re.compile(r"\b(?:could|might|maybe|perhaps|pourrait|pourrions|eventuellement|et si|je propose|on envisage)\b")
DECISION = re.compile(r"\b(?:we (?:have )?decided|we agreed|nous avons decide|on a decide|on retient|on part sur|finalement on choisit)\b")
BLOCKED = re.compile(r"\b(?:blocked|blocked by|waiting for|bloquees?|bloques?|en attente de)\b")
DONE = re.compile(r"\b(?:has completed|is done|is complete|a termine|a deja (?:livre|fait|envoye)|est termine[e]?|est livre[e]?)\b")
NEG = re.compile(r"\b(?:not|never|no longer|ne .{1,32} (?:pas|plus)|annule|aucune decision)\b")
WORK = re.compile(
    r"\b(?:implement(?:er|e|era)?|integr(?:er|e|era|ate)|develop(?:per|pe|pera)?|"
    r"deploy|deploiement|deployer|configure|configurer|test(?:er|e|era)?|"
    r"verify|verifier|validate|valider|prepare|preparer|livrer|deliver|send|envoyer|"
    r"document(?:er|e)?|build|create|creer|request|demander|unblock|debloquer|"
    r"finaliser|rediger|write|train|entrainer|installer|publier|corriger|fix)\b"
)
MODAL = re.compile(r"\b(?:will|must|shall|need to|il faut|il faudra|doit|devra|on va|nous allons|va|doivent|doit etre)\b")
DATE_HINT = re.compile(r"\b(?:avant|before|by|deadline|echeance|date limite|au plus tard)\b")
MONTHS = 'january february march april may june july august september october november december'.split()
EN_DATE = re.compile(r"\b(" + "|".join(MONTHS) + r") (\d{1,2})(?:st|nd|rd|th)?[,]? (\d{4})\b")


def due(text):
    m = EN_DATE.search(normalize(text))
    if m:
        try:
            return date(int(m[3]), MONTHS.index(m[1]) + 1, int(m[2]))
        except ValueError:
            return None
    return extraction.parse_due_date(text)


def replaces(current, old):
    match = re.search(r"\b(?:instead of|a la place de|plutot que|au lieu de) ([\w-]+)", current)
    return bool(match and re.search(rf"\b{re.escape(match[1])}\b", old))


def category(sentence):
    t = normalize(sentence)
    if '?' in t or SUGGEST.search(t) or NEG.search(t):
        return "discussion"
    if DONE.search(t):
        return "completed"
    if BLOCKED.search(t) and not (WORK.search(t) and MODAL.search(t)):
        return "blocker"
    if DECISION.search(t):
        return "decision"
    return None


def scope(t):
    if ROLE.search(t) and AI.search(t) and not WORK.search(t):
        return "ai" if BROAD.search(t) else ("rag" if "rag" in t else "llm" if "llm" in t else "assistant")
    return None


def key(quote, participants):
    t = normalize(quote)
    for name in participants:
        t = re.sub(r"(?<![\w-])" + re.escape(normalize(name)) + r"(?![\w-])", "", t)
    t = re.sub(r"\b(?:il faudra|il faut|on doit|devra|doit|will|must|vraiment|demain matin)\b", "", t)
    t = re.sub(r"\b(?:implementer|implemente|implementera|implement)\b", "implement", t)
    t = re.sub(r"\b(?:verifier|verifie|verify)\b", "verify", t)
    t = re.sub(r"\b(?:valide|valider|validate)\b", "validate", t)
    return tuple(re.findall(r"[\w-]+", t))


def same(a, b, participants):
    if a.assignee and b.assignee and a.assignee != b.assignee:
        return False
    if a.due_date and b.due_date and str(a.due_date) != str(b.due_date):
        return False
    left, right = map(normalize, (a.source_quote, b.source_quote))
    if left == right:
        return True
    if a.assignee and a.assignee == b.assignee and scope(left) and scope(right):
        if {scope(left), scope(right)} in ({"ai", "llm"}, {"ai", "assistant"}) and not re.search(
            r"\b(?:another|separate|distinct|autre|second|client|interne|externe|autonome|audit|documentation|security|securite|evaluation|training)\b", left + " " + right
        ):
            return True
    return key(left, participants) == key(right, participants)


@dataclass(frozen=True)
class Candidate(extraction.ExtractedProposal):
    support: str = ""


def refine(items, transcript, participants, history=(), reviewed=None):
    """Replay ordered turns. Retain only owner evidence and a one-turn antecedent."""
    owners = {}
    previous = None
    subject_gap = 0
    result = []
    by_quote = {normalize(i.source_quote).strip(' .!'): i for i in items}

    def read(sentence, fresh):
        nonlocal previous, subject_gap
        t = normalize(sentence)
        kind = category(sentence)
        names = extraction.find_assignees(sentence, participants)
        name = names[0] if len(names) == 1 else None
        prior, previous = previous, None
        # A single non-personal design turn can separate a subject and pronoun.
        # Never jump over a named speaker, a correction, or a topic change.
        bridge = (prior and not subject_gap and not names and not kind and AI.search(t)
                  and AI.search(normalize(prior[1]))
                  and re.match(r"^(?:we will use|nous allons utiliser|on va utiliser)\b", t))
        subject_gap = 1 if bridge else 0
        if bridge:
            previous = prior
        area = scope(t)
        # Mentioning a participant as a recipient does not make them the owner.
        if name and re.search(rf"\b(?:to|a|pour|for|avec|with) {re.escape(normalize(name))}\b", t):
            name = None
        if area and reviewed and t in reviewed:
            # A human correction/rejection takes precedence over the original turn.
            name = reviewed[t]
            if not name:
                return
        if area and (NEG.search(t) or len(names) > 1):
            owners[area] = {}
        if kind in {"discussion", "blocker", "completed"} or description(sentence):
            return
        if area and name:
            if re.search(r"\b(?:instead|desormais|finalement|remplace)\b", t):
                owners[area] = {}
            owners.setdefault(area, {})[name] = sentence
        if name and (area or WORK.search(t)):
            previous = (name, sentence)
        if not fresh:
            return
        item = by_quote.get(t.strip(" .!"))
        work = WORK.search(t)
        if kind == "decision" and not work and not item:
            return
        if not work and re.search(r"\b(?:will use|allons utiliser|va utiliser|decided to use|decide d'utiliser)\b", t):
            return
        if not item and not (area and name or work and (MODAL.search(t) or kind == "decision")):
            return
        support = ""
        if not names and prior and re.match(r"^(?:il |elle |he |she )(?!faut|faudra)", t):
            if not AI.search(t) or not AI.search(normalize(prior[1])) or len(owners.get("ai", {})) <= 1:
                name, support = prior
        elif not names and work and AI.search(t) and re.match(
            r"^(?:il faut|il faudra|on doit|nous devons|we (?:must|need to|will)|the team must)", t
        ):
            specific = "rag" if "rag" in t else "llm" if "llm" in t else "assistant" if "assistant" in t else "ai"
            possible = owners.get(specific, owners.get("ai", {}))
            if specific not in owners and re.search(
                r"\b(?:budget|contrat|achat|licen[cs]e|juridique|marketing|commercial|legal|invoice)\b", t
            ):
                possible = {}
            if len(possible) == 1:
                name, support = next(iter(possible.items()))
        title = item.text if item else sentence.rstrip(".")
        if (set(extraction.find_assignees(title, participants)) - set(names)
                or (due(title) and due(title) != due(sentence))):
            title = sentence.rstrip(".")
        candidate = Candidate(
            title,
            sentence, name, due(sentence),
            bool(support or (item.needs_clarification if item else not name)), support,
        )
        for idx, old in enumerate(result):
            if same(old, candidate, participants):
                result[idx] = Candidate(old.text, old.source_quote, old.assignee or name,
                                        old.due_date or candidate.due_date, old.needs_clarification,
                                        old.support or sentence)
                return
        result.append(candidate)

    for turn in history:
        for line in extraction.split_sentences(turn):
            read(line, False)
    for line in extraction.split_sentences(transcript):
        read(line, True)
    return result[:10]
