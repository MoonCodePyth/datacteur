"""Détection des noms de personnes et des lieux dans le texte libre, grâce à Presidio.

Optionnel : installé avec ``pip install -e ".[nlp]"`` puis
``python -m spacy download fr_core_news_md``. Sans ces paquets, Datacteur
fonctionne normalement et ces deux détecteurs sont simplement désactivés.
"""

from __future__ import annotations

from functools import lru_cache

MODELE_SPACY = "fr_core_news_md"
SCORE_MINIMUM = 0.6

# Correspondance entre les entités Presidio et les catégories Datacteur.
ENTITES = {"PERSON": "personne", "LOCATION": "lieu"}


def presidio_disponible() -> bool:
    try:
        import presidio_analyzer  # noqa: F401
        import spacy

        return spacy.util.is_package(MODELE_SPACY)
    except ImportError:
        return False


@lru_cache(maxsize=1)
def moteur():
    """Crée (une seule fois) le moteur d'analyse Presidio configuré pour le français."""
    from presidio_analyzer import AnalyzerEngine
    from presidio_analyzer.nlp_engine import NlpEngineProvider

    configuration = {"nlp_engine_name": "spacy", "models": [{"lang_code": "fr", "model_name": MODELE_SPACY}]}
    nlp_engine = NlpEngineProvider(nlp_configuration=configuration).create_engine()
    return AnalyzerEngine(nlp_engine=nlp_engine, supported_languages=["fr"])


def trouver_entites(texte: str, entite: str, analyseur=None) -> list[str]:
    """Renvoie les passages du texte reconnus comme ``entite`` (PERSON ou LOCATION)."""
    analyseur = analyseur or moteur()
    resultats = analyseur.analyze(text=texte, language="fr", entities=[entite])
    return [texte[r.start : r.end] for r in resultats if r.score >= SCORE_MINIMUM]
