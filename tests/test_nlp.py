"""Tests de l'intégration Presidio avec un faux analyseur (Presidio n'est pas requis)."""

from dataclasses import dataclass

from datacteur.evaluation import _unites
from datacteur.nlp import trouver_entites


@dataclass
class FauxResultat:
    start: int
    end: int
    score: float


class FauxAnalyseur:
    def analyze(self, text, language, entities):
        assert language == "fr"
        debut = text.index("Jeanne Exemple")
        return [FauxResultat(debut, debut + len("Jeanne Exemple"), 0.85), FauxResultat(0, 7, 0.3)]


def test_trouver_entites_filtre_le_score():
    texte = "Bonjour, je suis Jeanne Exemple et j'habite à Lyon."
    assert trouver_entites(texte, "PERSON", analyseur=FauxAnalyseur()) == ["Jeanne Exemple"]


def test_comparaison_mot_a_mot():
    assert _unites(["Jeanne Exemple"], "personne") == {"jeanne", "exemple"}
    assert _unites(["a@example.com"], "email") == {"a@example.com"}


def test_nettoyer_passage():
    from datacteur.nlp import nettoyer_passage

    assert nettoyer_passage("Veuillez", "PERSON") == ""
    assert nettoyer_passage("Cher Ms. Keebler", "PERSON") == "Keebler"
    assert nettoyer_passage("Bonjour Jeanne Exemple,", "PERSON") == "Jeanne Exemple,"
    assert nettoyer_passage("Mozilla/5.0 (Windows NT 10.0)", "LOCATION") == ""
    assert nettoyer_passage("jeanne@example.com", "PERSON") == ""
    assert nettoyer_passage("9128 N Union Street", "LOCATION") == "9128 N Union Street"
    assert nettoyer_passage("FR7630006000011234567890189", "LOCATION") == ""
    assert nettoyer_passage("Agent 007 Bond", "PERSON") == "Agent Bond"


def test_etiquettes_neutres(monkeypatch):
    import pandas as pd

    from datacteur import evaluation
    from datacteur.detectors import Detector

    faux = Detector("lieu", "Lieu", "standard", lambda _v: False, finder=lambda t: ["9128 N Union Street"])
    monkeypatch.setattr(evaluation, "DETECTORS", [faux])
    df = pd.DataFrame(
        {
            "unmasked_text": ["Au 9128 N Union Street."],
            "privacy_mask": [
                "{'[BUILDINGNUMBER_1]': '9128', '[ORDINALDIRECTION_1]': 'N', '[STREET_1]': 'Union Street'}"
            ],
        }
    )
    score = evaluation.evaluate(df, "unmasked_text", "privacy_mask").scores["lieu"]
    assert (score.true_positives, score.false_positives, score.false_negatives) == (2, 0, 0)
