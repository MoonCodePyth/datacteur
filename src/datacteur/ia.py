"""Suggestions par un LLM local (Ollama) pour compléter une fiche de registre.

Principes :
- 100 % local : Datacteur appelle Ollama sur votre machine, rien ne part sur Internet ;
- aucune donnée personnelle n'est envoyée au modèle : seulement le nom du traitement,
  les catégories de données et les noms de colonnes ;
- les propositions sont rangées dans une section « suggestions_ia » séparée : elles ne
  remplacent jamais un champ, c'est à un humain de les valider et de les recopier.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Callable

from datacteur.registre import BASES_LEGALES

MODELE_PAR_DEFAUT = "mistral-nemo"
HOTE_PAR_DEFAUT = "http://localhost:11434"

CHAMPS_SUGGERES = (
    "finalites",
    "alertes_minimisation",
    "personnes_concernees",
    "destinataires",
    "durees_de_conservation",
    "mesures_de_securite",
)

CONSIGNE = """Tu es un assistant de mise en conformité RGPD pour des entreprises françaises.
À partir de la description d'un traitement de données, propose de quoi remplir sa fiche
de registre (article 30 du RGPD). Sois concret, prudent et bref.

Règles impératives :
- ne propose QUE des finalités cohérentes avec le nom du traitement et les données détectées ;
  n'invente jamais de finalité supplémentaire (prospection, newsletter, statistiques…) ;
- la base légale se choisit finalité par finalité ;
- applique le principe de minimisation (article 5 du RGPD) : signale toute donnée détectée
  qui ne semble pas nécessaire à ces finalités, en particulier les données à sensibilité élevée.

Réponds UNIQUEMENT avec un objet JSON contenant exactement ces clés :
- "finalites" : liste de 1 à 3 objets {{"finalite": ..., "base_legale": ..., "justification": ...}},
  où "base_legale" vaut une seule valeur parmi {bases} ;
- "alertes_minimisation" : liste de phrases (vide si toutes les données semblent nécessaires) ;
- "personnes_concernees" : liste ;
- "destinataires" : liste (services internes, prestataires…) ;
- "durees_de_conservation" : une phrase, en citant si possible la règle usuelle ;
- "mesures_de_securite" : liste de 3 à 5 mesures adaptées à la sensibilité des données.
"""


class ErreurIA(RuntimeError):
    pass


def construire_message(fiche: dict) -> str:
    """Description du traitement envoyée au modèle : aucune valeur de donnée, seulement la structure."""
    lignes = [f"Nom du traitement : {fiche['traitement']}", "Catégories de données détectées :"]
    for c in fiche.get("categories_de_donnees", []):
        colonnes = ", ".join(col.split("→")[-1].strip() for col in c["colonnes"])
        donnees = ", ".join(c["donnees"])
        lignes.append(f"- {c['categorie']} (sensibilité {c['sensibilite']}) : {donnees} ; colonnes : {colonnes}")
    if fiche.get("points_de_vigilance"):
        lignes.append("Points de vigilance : " + " ".join(fiche["points_de_vigilance"]))
    finalites = fiche.get("finalites")
    if finalites and "À COMPLÉTER" not in str(finalites):
        lignes.append("Finalités déjà connues : " + "; ".join(finalites))
    return "\n".join(lignes)


def appel_ollama(modele: str, hote: str, systeme: str, message: str, timeout: int = 300) -> str:
    """Appelle l'API de chat d'Ollama et renvoie le texte de la réponse."""
    corps = json.dumps(
        {
            "model": modele,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.2},
            "messages": [{"role": "system", "content": systeme}, {"role": "user", "content": message}],
        }
    ).encode("utf-8")
    requete = urllib.request.Request(f"{hote}/api/chat", data=corps, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(requete, timeout=timeout) as reponse:
            return json.loads(reponse.read().decode("utf-8"))["message"]["content"]
    except urllib.error.HTTPError as err:
        raise ErreurIA(f"Ollama a répondu {err.code} : le modèle « {modele} » est-il installé ? (ollama pull {modele})")
    except (urllib.error.URLError, TimeoutError) as err:
        raise ErreurIA(f"Impossible de joindre Ollama sur {hote} ({err}). Ollama est-il lancé ?")


def _verifier_base(base) -> str:
    base = str(base or "").strip().lower()
    if base in BASES_LEGALES:
        return base
    return f"(proposition invalide écartée : « {base} »)" if base else "(non proposée)"


def nettoyer(brut: dict) -> dict:
    """Garde uniquement les clés attendues et vérifie chaque base légale proposée."""
    propre: dict = {}
    for cle in CHAMPS_SUGGERES:
        if cle in brut and brut[cle]:
            propre[cle] = brut[cle]

    finalites = []
    for item in propre.get("finalites", []) if isinstance(propre.get("finalites"), list) else []:
        if isinstance(item, dict) and item.get("finalite"):
            finalites.append(
                {
                    "finalite": str(item["finalite"]),
                    "base_legale": _verifier_base(item.get("base_legale")),
                    "justification": str(item.get("justification", "")),
                }
            )
        elif isinstance(item, str):  # ancien format : finalité seule, base légale globale
            finalites.append(
                {"finalite": item, "base_legale": _verifier_base(brut.get("base_legale")), "justification": ""}
            )
    if finalites:
        propre["finalites"] = finalites
    else:
        propre.pop("finalites", None)
    return propre


def suggerer(
    fiche: dict,
    modele: str = MODELE_PAR_DEFAUT,
    hote: str = HOTE_PAR_DEFAUT,
    appel: Callable[..., str] = appel_ollama,
) -> dict:
    """Renvoie les suggestions du modèle pour une fiche (sans la modifier)."""
    systeme = CONSIGNE.format(bases=", ".join(f"« {b} »" for b in BASES_LEGALES))
    texte = appel(modele, hote, systeme, construire_message(fiche))
    try:
        brut = json.loads(texte)
    except json.JSONDecodeError:
        raise ErreurIA("Le modèle n'a pas renvoyé de JSON valide. Réessayez ou changez de modèle.")
    if not isinstance(brut, dict):
        raise ErreurIA("Réponse inattendue du modèle.")
    suggestions = nettoyer(brut)
    suggestions["modele"] = modele
    suggestions["statut"] = "À VALIDER par le responsable du traitement ou le DPO"
    return suggestions
