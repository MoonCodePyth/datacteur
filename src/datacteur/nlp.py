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


# Mots que le modèle français prend à tort pour des noms ou des lieux (formules de politesse
# en début de phrase, civilités) : ils sont retirés des bords de chaque passage détecté.
MOTS_PARASITES = {
    "veuillez", "cher", "chère", "chers", "chères", "bonjour", "bonsoir", "salut", "merci",
    "cordialement", "bienvenue", "madame", "monsieur", "mademoiselle", "mesdames", "messieurs",
    "mme", "mlle", "m", "mr", "mrs", "ms", "miss", "dr", "pr", "me",
}
_PONCTUATION = ".,;:!?()[]{}«»\"'"


def _parasite(mot: str) -> bool:
    return mot.strip(_PONCTUATION).lower() in MOTS_PARASITES


def nettoyer_passage(passage: str, entite: str) -> str:
    """Retire les mots parasites aux bords et écarte les passages qui ne peuvent pas être l'entité."""
    if "@" in passage or "/" in passage or "http" in passage.lower():
        return ""  # e-mail, URL ou user-agent : déjà traités ailleurs ou hors sujet
    mots = passage.split()
    while mots and _parasite(mots[0]):
        mots.pop(0)
    while mots and _parasite(mots[-1]):
        mots.pop()
    if entite == "PERSON":
        # un nom de personne ne contient pas de chiffres
        mots = [m for m in mots if not any(c.isdigit() for c in m)]
    else:
        # un lieu peut contenir un numéro de rue, mais pas un identifiant (IBAN, carte…)
        mots = [m for m in mots if sum(c.isdigit() for c in m) < 6]
    return " ".join(mots)


def trouver_entites(texte: str, entite: str, analyseur=None) -> list[str]:
    """Renvoie les passages du texte reconnus comme ``entite`` (PERSON ou LOCATION), nettoyés."""
    analyseur = analyseur or moteur()
    resultats = analyseur.analyze(text=texte, language="fr", entities=[entite])
    passages = (nettoyer_passage(texte[r.start : r.end], entite) for r in resultats if r.score >= SCORE_MINIMUM)
    return [p for p in passages if p]
