"""Extraction LLM : tests unitaires sans réseau, transcriptions françaises inédites.

Ces tests n'appellent aucune API externe, ne téléchargent aucun modèle et
n'utilisent aucune clé API. Ils valident :
- le fournisseur stub (hors ligne, aucune dépense) ;
- la validation Pydantic des items extraits ;
- le rejet des citations inventées (source_quote absent de la transcription) ;
- le refus d'assignee inconnu (non nommé parmi les participants) ;
- la gestion explicite des erreurs Ollama (connexion, JSON invalide) ;
- l'exclusion des discussions sans décision (faux positifs) ;
- le forçage de needs_clarification=true sur les cas ambigus ;
- le mode rules inchangé.

Un test réel contre Ollama local est ajouté (marqué ``ollama``) : il est
sauté automatiquement si Ollama n'est pas joignable.
"""

from __future__ import annotations

from datetime import date

import pytest
from pydantic import ValidationError

from app import llm_extraction
from app.config import settings
from app.llm_extraction import (
    LLMItem,
    LLMProviderError,
    LLMExtractionResult,
    OllamaProvider,
    StubProvider,
    _apply_application_validation,
    extract_with_provider,
)

from helpers import PARTICIPANTS, create_meeting, extract, extract_proposals


# -------------------------------------------------------------- stub provider


def test_stub_provider_returns_empty_without_network():
    """Aucune clé, aucun appel réseau, aucune dépense."""
    provider = StubProvider()
    items = provider.extract(
        "Sara finalise les maquettes pour le 9 décembre 2026.", ["Sara"]
    )
    assert items == []


def test_extract_with_provider_stub_default():
    """extract_with_provider utilise StubProvider quand aucun provider n'est passé."""
    items = extract_with_provider("n'importe quel texte", PARTICIPANTS)
    assert items == []


# -------------------------------------------------------------- fake provider


class FakeProvider:
    """Fournisseur simulé pour les tests (aucun réseau)."""

    def __init__(self, items: list[LLMItem]) -> None:
        self._items = items

    def extract(self, transcript: str, participants: list[str]) -> list[LLMItem]:
        return self._items


# -------------------------------------------------------------- schémas Pydantic


def test_llm_item_valid_complete():
    item = LLMItem(
        text="Finaliser les maquettes",
        source_quote="Sara finalise les maquettes pour le 9 décembre 2026.",
        assignee="Sara",
        due_date="2026-12-09",
        needs_clarification=False,
    )
    assert item.text == "Finaliser les maquettes"
    assert item.assignee == "Sara"
    assert item.due_date == "2026-12-09"
    assert item.needs_clarification is False


def test_llm_item_null_when_uncertain():
    """Jamais d'invention : assignee et due_date peuvent être null."""
    item = LLMItem(
        text="Vérifier les accès",
        source_quote="Il faudra vérifier les accès à l'espace de démonstration.",
        assignee=None,
        due_date=None,
        needs_clarification=True,
    )
    assert item.assignee is None
    assert item.due_date is None
    assert item.needs_clarification is True


def test_llm_item_due_date_invalid_rejected():
    with pytest.raises(ValidationError):
        LLMItem(
            text="x",
            source_quote="x",
            assignee=None,
            due_date="not-a-date",
            needs_clarification=False,
        )


def test_llm_item_blank_quote_rejected():
    with pytest.raises(ValidationError):
        LLMItem(text="x", source_quote="   ", assignee=None, due_date=None, needs_clarification=False)


def test_llm_extraction_result_empty_list():
    result = LLMExtractionResult(items=[])
    assert result.items == []


# -------------------------------------------------------------- citation inventée


def test_validate_rejects_invented_quote():
    """source_quote doit être un passage littéral de la transcription."""
    items = [
        LLMItem(
            text="Action inventée",
            source_quote="Ce passage n'existe absolument pas dans la transcription.",
            assignee=None,
            due_date=None,
            needs_clarification=False,
        )
    ]
    validated = _apply_application_validation(items, "Contenu réel de la réunion.")
    assert validated == []


def test_validate_keeps_exact_quote():
    items = [
        LLMItem(
            text="Finaliser les maquettes",
            source_quote="Sara finalise les maquettes",
            assignee="Sara",
            due_date=None,
            needs_clarification=False,
        )
    ]
    validated = _apply_application_validation(
        items, "Sara finalise les maquettes demain."
    )
    assert len(validated) == 1
    assert validated[0].source_quote == "Sara finalise les maquettes"


# -------------------------------------------------------------- discussions sans décision (faux positifs)


def test_discussion_sans_decision_exclue():
    """Un sujet seulement discuté, sans décision, ne produit pas d'action."""
    transcript = (
        "Réunion du projet Alpha.\n"
        "Le recrutement a été discuté, mais aucune décision n'a été prise.\n"
        "Sara doit préparer le rapport avant le 12 décembre 2026.\n"
    )
    items = [
        LLMItem(
            text="Discuter du recrutement",
            source_quote="Le recrutement a été discuté, mais aucune décision n'a été prise.",
            assignee=None,
            due_date=None,
            needs_clarification=False,
        ),
        LLMItem(
            text="Préparer le rapport",
            source_quote="Sara doit préparer le rapport avant le 12 décembre 2026.",
            assignee="Sara",
            due_date="2026-12-12",
            needs_clarification=False,
        ),
    ]
    provider = FakeProvider(items)
    result = extract_with_provider(transcript, ["Sara"], provider=provider)

    assert len(result) == 1
    assert result[0].text == "Préparer le rapport"
    assert result[0].assignee == "Sara"
    assert result[0].due_date == "2026-12-12"


def test_hypothese_sans_decision_conservee_mais_clarifiee():
    """Une hypothèse ('pourrait', 'envisager', 'à voir') est conservée
    mais marquée needs_clarification=true (pas de rejet brutal)."""
    transcript = (
        "Réunion de pilotage.\n"
        "On pourrait envisager une refonte du module, à voir plus tard.\n"
        "Youssef doit rédiger les tests.\n"
    )
    items = [
        LLMItem(
            text="Envisager une refonte",
            source_quote="On pourrait envisager une refonte du module, à voir plus tard.",
            assignee=None,
            due_date=None,
            needs_clarification=False,
        ),
        LLMItem(
            text="Rédiger les tests",
            source_quote="Youssef doit rédiger les tests.",
            assignee="Youssef",
            due_date=None,
            needs_clarification=False,
        ),
    ]
    provider = FakeProvider(items)
    result = extract_with_provider(transcript, ["Youssef"], provider=provider)

    assert len(result) == 2
    refonte = next(i for i in result if "refonte" in i.text)
    assert refonte.needs_clarification is True
    tests = next(i for i in result if "tests" in i.text)
    assert tests.needs_clarification is False


def test_ambiguite_force_needs_clarification_true():
    """Un passage ambigu (pas de responsable clair, formulation hypothétique)
    voit needs_clarification forcé à true."""
    transcript = (
        "Réunion.\n"
        "Il faudrait peut-être relancer le prestataire, mais c'est flou.\n"
    )
    items = [
        LLMItem(
            text="Relancer le prestataire",
            source_quote="Il faudrait peut-être relancer le prestataire, mais c'est flou.",
            assignee=None,
            due_date=None,
            needs_clarification=False,
        ),
    ]
    provider = FakeProvider(items)
    result = extract_with_provider(transcript, ["Sara"], provider=provider)

    assert len(result) == 1
    assert result[0].needs_clarification is True


# -------------------------------------------------------------- transcriptions françaises inédites


def test_french_transcript_with_decision_and_deadline():
    """Transcription française inédite : décision, responsable, échéance explicite."""
    transcript = (
        "Réunion du projet Alpha.\n"
        "Marc doit envoyer le rapport avant le 15 janvier 2027.\n"
        "Sophie va relancer le prestataire.\n"
    )
    items = [
        LLMItem(
            text="Envoyer le rapport",
            source_quote="Marc doit envoyer le rapport avant le 15 janvier 2027.",
            assignee="Marc",
            due_date="2027-01-15",
            needs_clarification=False,
        ),
        LLMItem(
            text="Relancer le prestataire",
            source_quote="Sophie va relancer le prestataire.",
            assignee="Sophie",
            due_date=None,
            needs_clarification=False,
        ),
    ]
    provider = FakeProvider(items)
    result = extract_with_provider(transcript, ["Marc", "Sophie"], provider=provider)

    assert len(result) == 2
    assert result[0].text == "Envoyer le rapport"
    assert result[0].assignee == "Marc"
    assert result[0].due_date == "2027-01-15"
    assert result[0].source_quote in transcript
    assert result[1].assignee == "Sophie"
    assert result[1].due_date is None


def test_french_transcript_no_actions_returns_empty_list():
    """Aucune action → liste vide (ce n'est pas une erreur)."""
    provider = FakeProvider([])
    result = extract_with_provider(
        "Tout le monde prend note du compte rendu.", PARTICIPANTS, provider=provider
    )
    assert result == []


def test_tous_champs_present_null_quand_inconnu():
    """Chaque proposition a tous les champs, avec null pour les inconnus."""
    items = [
        LLMItem(
            text="Vérifier les accès",
            source_quote="Il faudra vérifier les accès.",
            assignee=None,
            due_date=None,
            needs_clarification=True,
        )
    ]
    provider = FakeProvider(items)
    result = extract_with_provider("Il faudra vérifier les accès.", PARTICIPANTS, provider=provider)

    assert len(result) == 1
    item = result[0]
    assert item.text == "Vérifier les accès"
    assert item.source_quote == "Il faudra vérifier les accès."
    assert item.assignee is None
    assert item.due_date is None
    assert item.needs_clarification is True


# -------------------------------------------------------------- assignee inconnu (filtré par le service)


def test_unknown_assignee_becomes_null_via_service(client, monkeypatch):
    """Un responsable non nommé parmi les participants devient null."""
    monkeypatch.setattr(settings, "extraction_mode", "llm")

    class FakeProviderWithUnknownAssignee:
        def extract(self, transcript: str, participants: list[str]) -> list[LLMItem]:
            return [
                LLMItem(
                    text="Action mystère",
                    source_quote="Quelqu'un doit faire ceci.",
                    assignee="Inconnu",
                    due_date=None,
                    needs_clarification=False,
                )
            ]

    monkeypatch.setattr(
        llm_extraction, "_build_provider", lambda: FakeProviderWithUnknownAssignee()
    )

    meeting = create_meeting(
        client, transcript="Quelqu'un doit faire ceci.", participants=["Sara", "Youssef"]
    ).json()
    proposals = extract_proposals(client, meeting["id"])
    assert len(proposals) == 1
    assert proposals[0]["assignee"] is None  # jamais inventé


# -------------------------------------------------------------- erreurs Ollama (sans réseau)


def test_ollama_connection_error_raises_explicit_error():
    """Ollama absent → LLMProviderError explicite, jamais de liste vide."""
    provider = OllamaProvider(
        base_url="http://127.0.0.1:1",  # port fermé, aucune écoute
        model="qwen2.5:1.5b-instruct",
        api_key=None,
        timeout=2,
    )
    with pytest.raises(LLMProviderError):
        provider.extract("Sara finalise les maquettes.", ["Sara"])


def test_llm_mode_ollama_down_api_returns_502(client, monkeypatch):
    """EXTRACTION_MODE=llm + Ollama indisponible → HTTP 502 explicite, pas de propositions."""
    monkeypatch.setattr(settings, "extraction_mode", "llm")

    class FailingProvider:
        def extract(self, transcript: str, participants: list[str]) -> list[LLMItem]:
            raise LLMProviderError("Impossible de joindre Ollama à http://localhost:11434")

    monkeypatch.setattr(llm_extraction, "_build_provider", lambda: FailingProvider())

    meeting = create_meeting(client, transcript="test", participants=["Sara"]).json()
    response = extract(client, meeting["id"])
    assert response.status_code == 502
    assert "Échec de l'extraction LLM" in response.json()["detail"]
    # Aucune proposition créée
    detail = client.get(f"/api/meetings/{meeting['id']}").json()
    assert detail["proposal_count"] == 0


def test_llm_extraction_result_rejects_malformed_item():
    """Un item LLM mal formé est rejeté par Pydantic."""
    with pytest.raises(ValidationError):
        LLMExtractionResult.model_validate(
            {
                "items": [
                    {
                        "text": "x",
                        "source_quote": "",  # invalide : blank
                        "assignee": None,
                        "due_date": None,
                        "needs_clarification": False,
                    }
                ]
            }
        )


# -------------------------------------------------------------- assignee détecté depuis la citation (non-régression)


def test_assignee_detecte_depuis_quote_quand_llm_retourne_null():
    """Quand le LLM retourne assignee=null mais qu'un participant connu
    est nommé mot pour mot dans la citation, le responsable est associé."""
    transcript = (
        "Sara doit préparer le rapport avant le 12 décembre 2026.\n"
        "Youssef doit vérifier le budget.\n"
    )
    items = [
        LLMItem(
            text="Préparer le rapport",
            source_quote="Sara doit préparer le rapport avant le 12 décembre 2026.",
            assignee=None,  # LLM a oublié le responsable
            due_date="2026-12-12",
            needs_clarification=False,
        ),
        LLMItem(
            text="Vérifier le budget",
            source_quote="Youssef doit vérifier le budget.",
            assignee=None,  # LLM a oublié le responsable
            due_date=None,
            needs_clarification=False,
        ),
    ]
    provider = FakeProvider(items)
    result = extract_with_provider(transcript, ["Sara", "Youssef"], provider=provider)

    assert len(result) == 2
    rapport = next(i for i in result if "rapport" in i.text)
    assert rapport.assignee == "Sara"
    budget = next(i for i in result if "budget" in i.text)
    assert budget.assignee == "Youssef"


def test_assignee_reste_null_quand_aucun_participant_dans_quote():
    """Si aucun participant connu n'est nommé dans la citation, l'assignee
    reste null (jamais d'invention)."""
    transcript = "Quelqu'un doit finaliser le dossier."
    items = [
        LLMItem(
            text="Finaliser le dossier",
            source_quote="Quelqu'un doit finaliser le dossier.",
            assignee=None,
            due_date=None,
            needs_clarification=False,
        ),
    ]
    provider = FakeProvider(items)
    result = extract_with_provider(transcript, ["Sara", "Youssef"], provider=provider)

    assert len(result) == 1
    assert result[0].assignee is None
    # Responsabilité inconnue → clarification requise
    assert result[0].needs_clarification is True


def test_assignee_reste_null_quand_plusieurs_participants_dans_quote():
    """Si plusieurs participants connus sont nommés dans la citation,
    l'assignee reste null (responsabilité ambiguë, jamais d'invention)."""
    transcript = "Sara et Youssef doivent préparer le rapport."
    items = [
        LLMItem(
            text="Préparer le rapport",
            source_quote="Sara et Youssef doivent préparer le rapport.",
            assignee=None,
            due_date=None,
            needs_clarification=False,
        ),
    ]
    provider = FakeProvider(items)
    result = extract_with_provider(transcript, ["Sara", "Youssef"], provider=provider)

    assert len(result) == 1
    assert result[0].assignee is None
    assert result[0].needs_clarification is True


def test_needs_clarification_force_true_quand_assignee_null_sans_marqueur():
    """Sans marqueur d'ambiguïté explicite, un assignee null force
    needs_clarification=true (responsabilité inconnue)."""
    transcript = "Il faut commander des fournitures de bureau."
    items = [
        LLMItem(
            text="Commander des fournitures",
            source_quote="Il faut commander des fournitures de bureau.",
            assignee=None,
            due_date=None,
            needs_clarification=False,
        ),
    ]
    provider = FakeProvider(items)
    result = extract_with_provider(transcript, ["Sara"], provider=provider)

    assert len(result) == 1
    assert result[0].assignee is None
    assert result[0].needs_clarification is True


def test_needs_clarification_reste_false_quand_assignee_identifie():
    """Quand le responsable est identifié (assignee non null), needs_clarification
    peut rester false si aucun autre marqueur d'ambiguïté n'est présent."""
    transcript = "Sara doit préparer le rapport avant le 12 décembre 2026."
    items = [
        LLMItem(
            text="Préparer le rapport",
            source_quote="Sara doit préparer le rapport avant le 12 décembre 2026.",
            assignee="Sara",
            due_date="2026-12-12",
            needs_clarification=False,
        ),
    ]
    provider = FakeProvider(items)
    result = extract_with_provider(transcript, ["Sara"], provider=provider)

    assert len(result) == 1
    assert result[0].assignee == "Sara"
    assert result[0].needs_clarification is False


# -------------------------------------------------------------- UTF-8 / encodage (non-régression)


def test_caracteres_accentues_preserves_dans_validation():
    """Les caractères accentués (é, ê, à, etc.) doivent être préservés
    tel quels dans le texte et la citation source (pas de mojibake)."""
    transcript = "Sara doit préparer le rapport pour le client."
    items = [
        LLMItem(
            text="Préparer le rapport",
            source_quote="Sara doit préparer le rapport pour le client.",
            assignee="Sara",
            due_date=None,
            needs_clarification=False,
        ),
    ]
    provider = FakeProvider(items)
    result = extract_with_provider(transcript, ["Sara"], provider=provider)

    assert len(result) == 1
    assert "préparer" in result[0].text.lower()
    assert "préparer" in result[0].source_quote.lower()
    assert "prÃ©parer" not in result[0].text
    assert "prÃ©parer" not in result[0].source_quote


def test_fold_llm_text_supprime_accents_pour_comparaison():
    """La fonction de repli supprime les accents pour la comparaison
    mais le texte original est préservé."""
    from app.llm_extraction import _fold_llm_text

    assert _fold_llm_text("Sara") == "sara"
    assert _fold_llm_text("préparer") == "preparer"
    assert _fold_llm_text("Youssef") == "youssef"
    assert _fold_llm_text("à voir") == "a voir"


# -------------------------------------------------------------- test réel Ollama (conditionnel)


@pytest.mark.ollama
def test_ollama_real_extraction_on_temp_db(client, monkeypatch):
    """Test réel contre Ollama local sur une base temporaire.

    Sauté si Ollama n'est pas joignable ou si le modèle est absent.
    Nécessite : ollama serve + ollama pull qwen2.5:1.5b-instruct.
    """
    monkeypatch.setattr(settings, "extraction_mode", "llm")

    transcript = (
        "Sara doit préparer le rapport avant le 12 décembre 2026.\n"
        "Youssef doit vérifier le budget.\n"
        "Le recrutement a été discuté, mais aucune décision n'a été prise.\n"
    )

    meeting = create_meeting(
        client, transcript=transcript, participants=["Sara", "Youssef"]
    ).json()

    try:
        proposals = extract_proposals(client, meeting["id"])
    except LLMProviderError as exc:
        pytest.skip(f"Ollama non joignable ou modèle absent: {exc}")

    # Vérifier qu'aucune proposition ne provient de la discussion sans décision
    texts = [p["text"] for p in proposals]
    assert not any("recrutement" in t.lower() for t in texts)

    # Chaque proposition a tous les champs attendus, avec null toléré
    for p in proposals:
        assert set(p.keys()) >= {"id", "text", "source_quote", "assignee", "due_date", "needs_clarification", "status"}
        assert p["status"] == "PROPOSED"
        assert p["source_quote"] in transcript  # citation littérale

    # Aucune action créée sans approbation humaine
    detail = client.get(f"/api/meetings/{meeting['id']}").json()
    assert len(detail["actions"]) == 0


# -------------------------------------------------------------- mode rules inchangé


def test_rules_mode_still_works_offline(client, monkeypatch):
    """Le mode rules (défaut) continue de fonctionner sans LLM ni réseau."""
    monkeypatch.setattr(settings, "extraction_mode", "rules")
    meeting = create_meeting(client).json()
    proposals = extract_proposals(client, meeting["id"])
    assert len(proposals) == 4
    assert all(p["status"] == "PROPOSED" for p in proposals)
