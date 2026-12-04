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
