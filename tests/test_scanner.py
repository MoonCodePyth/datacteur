"""Tests du scanner sur un petit jeu de données fictif."""

import pandas as pd

from datacteur.scanner import mask, scan_dataframe


def test_scan_detects_columns():
    df = pd.DataFrame(
        {
            "contact": ["a.exemple@example.com", "b.exemple@example.org", "inconnu"],
            "portable": ["06 39 98 00 01", "06 39 98 00 02", "06 39 98 00 03"],
            "prenom": ["Jeanne", "Paul", "Inès"],
            "montant": ["12.5", "8", "40"],
        }
    )
    findings = {f.column: f for f in scan_dataframe(df)}

    assert findings["contact"].category == "email"
    assert findings["contact"].match_ratio > 0.6
    assert findings["portable"].category == "telephone"
    assert findings["prenom"].source == "nom de colonne"
    assert "montant" not in findings


def test_scan_free_text():
    df = pd.DataFrame(
        {
            "message": [
                "Bonjour, vous pouvez me joindre à jeanne.exemple@example.com dès demain.",
                "Merci de rappeler au 06 39 98 00 01 avant 18 h, c'est assez urgent.",
                "Votre commande a bien été expédiée, elle arrivera sous trois jours.",
                "Le virement partira vers FR76 3000 6000 0112 3456 7890 189 cette semaine.",
            ]
        }
    )
    found = {f.category: f for f in scan_dataframe(df)}

    assert found["email"].source == "texte libre"
    assert found["email"].match_ratio == 0.25
    assert "telephone" in found
    assert "iban" in found
    assert "nir" not in found


def test_short_values_are_not_free_text():
    df = pd.DataFrame({"code": ["A1", "B2", "C3"]})
    assert scan_dataframe(df) == []


def test_mask_hides_value():
    assert mask("jeanne@example.com") == "je**************om"
    assert mask("abc") == "***"
