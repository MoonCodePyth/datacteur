"""Tests des suggestions IA, avec un faux modèle (aucun appel réseau)."""

import json

import pytest
import yaml

from datacteur.ia import ErreurIA, construire_message, suggerer
from datacteur.registre import construire_fiche, ecrire, preparer, vers_markdown
from datacteur.scanner import Finding

RESULTATS = {
    "clients.csv": [
        Finding("email", "email", "Adresse e-mail", "standard", 1.0, "valeurs", "je**om"),
        Finding("iban", "iban", "Coordonnées bancaires (IBAN)", "élevée", 1.0, "valeurs", "FR**89"),
    ]
}


def faux_modele(reponse: dict | str):
    def appel(modele, hote, systeme, message):
        appel.message = message
        return reponse if isinstance(reponse, str) else json.dumps(reponse, ensure_ascii=False)

    return appel


REPONSE = {
    "finalites": [
        {"finalite": "Gestion des commandes", "base_legale": "contrat", "justification": "Exécution de la vente."},
    ],
    "alertes_minimisation": ["Le NIR ne semble pas nécessaire à la gestion des commandes."],
    "personnes_concernees": ["Clients"],
    "destinataires": ["Service commercial"],
    "durees_de_conservation": "Durée de la relation commerciale puis archivage.",
    "mesures_de_securite": ["Chiffrement", "Contrôle des accès"],
    "cle_inattendue": "ignorée",
}


def test_message_sans_valeurs_personnelles():
    message = construire_message(construire_fiche("Gestion des clients", RESULTATS))
    assert "Gestion des clients" in message and "iban" in message
    assert "je**om" not in message and "FR**89" not in message  # aucun exemple, même masqué


def test_suggerer_nettoie_la_reponse():
    s = suggerer(construire_fiche("Gestion des clients", RESULTATS), appel=faux_modele(REPONSE))
    assert s["finalites"][0]["base_legale"] == "contrat"
    assert s["alertes_minimisation"]
    assert "cle_inattendue" not in s
    assert "À VALIDER" in s["statut"]


def test_base_legale_inventee_est_ecartee():
    s = suggerer(
        construire_fiche("Gestion des clients", RESULTATS),
        appel=faux_modele({**REPONSE, "finalites": [{"finalite": "Vente", "base_legale": "parce que"}]}),
    )
    assert "invalide" in s["finalites"][0]["base_legale"]


def test_ancien_format_accepte():
    s = suggerer(
        construire_fiche("X", RESULTATS),
        appel=faux_modele({"finalites": ["Vente"], "base_legale": "contrat"}),
    )
    assert s["finalites"] == [{"finalite": "Vente", "base_legale": "contrat", "justification": ""}]


def test_reponse_non_json():
    with pytest.raises(ErreurIA):
        suggerer(construire_fiche("X", RESULTATS), appel=faux_modele("pas du json"))


def test_suggestions_ne_remplacent_pas_les_champs(tmp_path):
    fiche, chemin_yaml, chemin_md = preparer(construire_fiche("Gestion des clients", RESULTATS), tmp_path)
    fiche["suggestions_ia"] = suggerer(fiche, appel=faux_modele(REPONSE))
    ecrire(fiche, chemin_yaml, chemin_md)

    sur_disque = yaml.safe_load(chemin_yaml.read_text(encoding="utf-8"))
    assert "À COMPLÉTER" in str(sur_disque["finalites"])  # le champ officiel reste à valider
    assert sur_disque["suggestions_ia"]["finalites"][0]["finalite"] == "Gestion des commandes"
    md = vers_markdown(sur_disque)
    assert "Suggestions de l'IA" in md and "Alertes de minimisation" in md and "→ *contrat*" in md

    # Une régénération sans --ia conserve les suggestions précédentes.
    fiche2, y2, m2 = preparer(construire_fiche("Gestion des clients", RESULTATS), tmp_path)
    assert fiche2["suggestions_ia"]["finalites"][0]["base_legale"] == "contrat"
