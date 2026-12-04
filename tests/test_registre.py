"""Tests de la génération du registre des traitements."""

import yaml

from datacteur.registre import (
    A_COMPLETER,
    champs_a_completer,
    construire_fiche,
    enregistrer,
    slugify,
)
from datacteur.scanner import Finding


def _finding(column, category, label, sensitivity="standard"):
    return Finding(column, category, label, sensitivity, 1.0, "valeurs", "xx**xx")


RESULTATS = {
    "clients.csv": [
        _finding("email", "email", "Adresse e-mail"),
        _finding("num_secu", "nir", "Numéro de sécurité sociale (NIR)", "élevée"),
        _finding("iban", "iban", "Coordonnées bancaires (IBAN)", "élevée"),
    ]
}


def test_slugify():
    assert slugify("Gestion des clients & prospects") == "gestion-des-clients-prospects"
    assert slugify("Paie des salariés") == "paie-des-salaries"


def test_construire_fiche():
    fiche = construire_fiche("Gestion des clients", RESULTATS)
    categories = {c["categorie"]: c for c in fiche["categories_de_donnees"]}
    assert "Numéro de sécurité sociale (NIR)" in categories
    assert categories["Numéro de sécurité sociale (NIR)"]["sensibilite"] == "élevée"
    assert "clients.csv → email" in categories["Coordonnées (e-mail, téléphone)"]["colonnes"]
    assert any("cadre NIR" in v for v in fiche["points_de_vigilance"])
    assert "finalites" in champs_a_completer(fiche)


def test_regeneration_conserve_les_champs_completes(tmp_path):
    fiche = construire_fiche("Gestion des clients", RESULTATS)
    chemin_yaml, chemin_md = enregistrer(fiche, tmp_path)
    assert chemin_md.read_text(encoding="utf-8").startswith("# Fiche de registre : Gestion des clients")

    # Un humain complète la finalité.
    donnees = yaml.safe_load(chemin_yaml.read_text(encoding="utf-8"))
    donnees["finalites"] = ["Gestion des commandes et de la relation client"]
    chemin_yaml.write_text(yaml.safe_dump(donnees, allow_unicode=True), encoding="utf-8")

    # Nouveau scan : une colonne de téléphone est apparue.
    nouveaux = {"clients.csv": RESULTATS["clients.csv"] + [_finding("tel", "telephone", "Numéro de téléphone")]}
    enregistrer(construire_fiche("Gestion des clients", nouveaux), tmp_path)

    apres = yaml.safe_load(chemin_yaml.read_text(encoding="utf-8"))
    assert apres["finalites"] == ["Gestion des commandes et de la relation client"]
    colonnes = [col for c in apres["categories_de_donnees"] for col in c["colonnes"]]
    assert "clients.csv → tel" in colonnes
    assert A_COMPLETER in str(apres["base_legale"])


def test_alerte_minimisation_nir():
    fiche = construire_fiche("Gestion des clients", RESULTATS)
    assert fiche["points_de_vigilance"][0].startswith("Minimisation")
    fiche_paie = construire_fiche("Paie des salariés", RESULTATS)
    assert not any(v.startswith("Minimisation") for v in fiche_paie["points_de_vigilance"])
