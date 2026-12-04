"""Tests du scan de base de données, sur une base SQLite fictive (aucun serveur requis)."""

import sqlite3

from datacteur.base_de_donnees import nom_affichable, scan_database
from datacteur.registre import construire_fiche


def _base(tmp_path):
    chemin = tmp_path / "boutique.db"
    with sqlite3.connect(chemin) as c:
        c.execute('CREATE TABLE clients (id INTEGER, email TEXT, telephone TEXT, "num secu" TEXT)')
        c.executemany(
            "INSERT INTO clients VALUES (?, ?, ?, ?)",
            [(1, "a@example.com", "06 39 98 00 01", "x"), (2, "b@example.org", "06 39 98 00 02", "y")],
        )
        c.execute("CREATE TABLE produits (id INTEGER, libelle TEXT, prix REAL)")
        c.execute("INSERT INTO produits VALUES (1, 'Chaise', 49.9)")
    return chemin


def test_nom_affichable_masque_les_identifiants():
    assert nom_affichable("postgresql+psycopg://bob:secret@hote:5432/ventes") == "ventes"
    assert nom_affichable("postgresql://bob:secret@hote/ventes?sslmode=require") == "ventes"
    assert nom_affichable("sqlite:///data/boutique.db") == "boutique.db"


def test_scan_sqlite(tmp_path):
    resultats = scan_database(f"sqlite:///{_base(tmp_path)}")
    assert set(resultats) == {"boutique.db.clients", "boutique.db.produits"}
    categories = {f.column: f.category for f in resultats["boutique.db.clients"]}
    assert categories["email"] == "email"
    assert categories["telephone"] == "telephone"
    assert categories["num secu"] == "nir"  # repéré par le nom de colonne
    assert resultats["boutique.db.produits"] == []


def test_selection_de_tables(tmp_path):
    resultats = scan_database(f"sqlite:///{_base(tmp_path)}", tables=["clients"])
    assert list(resultats) == ["boutique.db.clients"]


def test_registre_depuis_une_base(tmp_path):
    resultats = scan_database(f"sqlite:///{_base(tmp_path)}")
    fiche = construire_fiche("Gestion des clients", resultats)
    colonnes = [col for c in fiche["categories_de_donnees"] for col in c["colonnes"]]
    assert "boutique.db.clients → email" in colonnes
    assert "boutique.db" in str(fiche["sources_analysees"])
    assert "secret" not in str(fiche)
