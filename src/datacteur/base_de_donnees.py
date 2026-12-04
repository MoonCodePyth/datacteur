"""Scan d'une base de données (PostgreSQL, MySQL, SQLite…) table par table.

- SQLite fonctionne sans dépendance : ``sqlite:///chemin/vers/base.db`` ;
- PostgreSQL et les autres moteurs passent par SQLAlchemy : ``pip install -e ".[db]"``,
  puis une URL du type ``postgresql+psycopg://utilisateur@hote:5432/base``.

Seul un échantillon de lignes est lu (``LIMIT``), en lecture seule, et l'URL de connexion
(qui peut contenir un mot de passe) n'est jamais affichée ni écrite dans le registre.
"""

from __future__ import annotations

import re
import sqlite3
from contextlib import closing

import pandas as pd

from datacteur.scanner import Finding, scan_dataframe


def nom_affichable(url: str) -> str:
    """Nom de la base sans identifiants : ``postgresql://bob:secret@hote/ventes`` → ``ventes``."""
    if url.startswith("sqlite:///"):
        return url.removeprefix("sqlite:///").rsplit("/", 1)[-1]
    return re.sub(r"\?.*$", "", url).rsplit("/", 1)[-1] or "base"


def _ident(nom: str) -> str:
    """Identifiant SQL entre guillemets doubles (protège les noms spéciaux)."""
    return '"' + nom.replace('"', '""') + '"'


def _lister_tables_sqlite(connexion) -> list[str]:
    lignes = connexion.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
    ).fetchall()
    return [nom for (nom,) in lignes]


def lire_tables(url: str, schema: str | None = None, tables: list[str] | None = None, echantillon: int = 1000):
    """Renvoie un dictionnaire {nom de table: DataFrame échantillon}."""
    resultats: dict[str, pd.DataFrame] = {}
    if url.startswith("sqlite:///"):
        chemin = url.removeprefix("sqlite:///")
        with closing(sqlite3.connect(f"file:{chemin}?mode=ro", uri=True)) as connexion:
            for table in tables or _lister_tables_sqlite(connexion):
                requete = f"SELECT * FROM {_ident(table)} LIMIT {int(echantillon)}"
                resultats[table] = pd.read_sql_query(requete, connexion).astype(str)
        return resultats

    try:
        from sqlalchemy import create_engine, inspect, text
    except ImportError as err:
        raise RuntimeError('SQLAlchemy est nécessaire pour ce moteur : pip install -e ".[db]"') from err

    moteur = create_engine(url)
    try:
        noms = tables or inspect(moteur).get_table_names(schema=schema)
        with moteur.connect() as connexion:
            for table in noms:
                cible = f"{_ident(schema)}.{_ident(table)}" if schema else _ident(table)
                requete = text(f"SELECT * FROM {cible} LIMIT {int(echantillon)}")
                resultats[table] = pd.read_sql_query(requete, connexion).astype(str)
    finally:
        moteur.dispose()
    return resultats


def scan_database(
    url: str,
    schema: str | None = None,
    tables: list[str] | None = None,
    echantillon: int = 1000,
    threshold: float = 0.5,
    text_threshold: float = 0.05,
) -> dict[str, list[Finding]]:
    """Scanne chaque table et renvoie {"base.table": [Finding, ...]}."""
    base = nom_affichable(url)
    return {
        f"{base}.{table}": scan_dataframe(df, threshold, text_threshold)
        for table, df in lire_tables(url, schema, tables, echantillon).items()
    }
