"""Tests de l'export Excel du registre."""

import pytest
from openpyxl import load_workbook

from datacteur.export_excel import exporter
from datacteur.registre import construire_fiche, enregistrer
from datacteur.scanner import Finding

RESULTATS = {
    "clients.csv": [
        Finding("email", "email", "Adresse e-mail", "standard", 1.0, "valeurs", "x"),
        Finding("num_secu", "nir", "Numéro de sécurité sociale (NIR)", "élevée", 1.0, "valeurs", "x"),
    ]
}


def test_export_classeur(tmp_path):
    dossier = tmp_path / "registre"
    enregistrer(construire_fiche("Gestion des clients", RESULTATS), dossier)
    enregistrer(construire_fiche("Paie des salariés", RESULTATS), dossier)

    sortie = tmp_path / "registre.xlsx"
    assert exporter(dossier, sortie) == 2

    wb = load_workbook(sortie)
    assert wb.sheetnames == ["Registre", "Données", "Vigilance", "Suggestions IA"]

    registre = wb["Registre"]
    assert registre.max_row == 3  # en-tête + 2 traitements
    noms = {registre.cell(row=r, column=1).value for r in (2, 3)}
    assert noms == {"Gestion des clients", "Paie des salariés"}
    assert registre.cell(row=2, column=5).fill.fgColor.rgb.endswith("FCE4D6")  # finalité à compléter

    vigilance = [wb["Vigilance"].cell(row=r, column=3).value for r in range(2, wb["Vigilance"].max_row + 1)]
    assert any(v.startswith("Minimisation") for v in vigilance)


def test_dossier_vide(tmp_path):
    with pytest.raises(ValueError):
        exporter(tmp_path, tmp_path / "x.xlsx")
