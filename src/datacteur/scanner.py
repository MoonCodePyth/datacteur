"""Analyse d'un fichier tabulaire à la recherche de données personnelles.

Le scan travaille sur un échantillon de lignes, en local : aucune donnée
ne quitte la machine.

Deux modes de détection par colonne :
- « valeurs » : la cellule entière EST une donnée personnelle (ex. une colonne d'e-mails) ;
- « texte libre » : la cellule CONTIENT des données personnelles au milieu d'une phrase.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path

import pandas as pd

from datacteur.detectors import DETECTORS, column_hint

# Libellés lisibles pour les colonnes repérées par leur seul nom.
LIBELLE_INDICE: dict[str, str] = {
    "identite": "Nom, prénom",
    "adresse": "Adresse postale",
    "naissance": "Date de naissance",
    "email": "Adresse e-mail",
    "telephone": "Numéro de téléphone",
    "nir": "Numéro de sécurité sociale (NIR)",
    "iban": "Coordonnées bancaires (IBAN)",
    "carte_bancaire": "Numéro de carte bancaire",
    "imei": "Identifiant de téléphone (IMEI)",
    "mot_de_passe": "Mot de passe",
}

# Une colonne est considérée comme du texte libre si la longueur médiane
# de ses valeurs dépasse ce seuil (en caractères).
FREE_TEXT_MIN_MEDIAN_LENGTH = 30


@dataclass
class Finding:
    column: str
    category: str
    label: str
    sensitivity: str
    match_ratio: float  # part des valeurs non vides concernées (0 à 1)
    source: str  # "valeurs", "texte libre" ou "nom de colonne"
    example: str  # exemple masqué

    def to_dict(self) -> dict:
        return asdict(self)


def mask(value: str) -> str:
    """Masque une valeur pour l'afficher sans la révéler."""
    value = str(value)
    if len(value) <= 4:
        return "*" * len(value)
    return value[:2] + "*" * (len(value) - 4) + value[-2:]


def load_table(path: Path, sample_size: int) -> pd.DataFrame:
    suffix = path.suffix.lower()
    if suffix == ".csv":
        try:
            return pd.read_csv(path, dtype=str, nrows=sample_size, sep=None, engine="python")
        except UnicodeDecodeError:
            return pd.read_csv(path, dtype=str, nrows=sample_size, sep=None, engine="python", encoding="latin-1")
    if suffix == ".parquet":
        return pd.read_parquet(path).head(sample_size).astype(str)
    raise ValueError(f"Format non pris en charge : {suffix} (CSV ou Parquet attendu)")


def _clean_values(series: pd.Series) -> pd.Series:
    values = series.dropna().astype(str).str.strip()
    return values[(values != "") & (values.str.lower() != "nan")]


def _scan_whole_values(column: str, values: pd.Series, threshold: float) -> Finding | None:
    """Mode « valeurs » : la meilleure catégorie reconnue sur les cellules entières."""
    best: Finding | None = None
    for detector in DETECTORS:
        matches = values[values.map(detector.check)]
        ratio = len(matches) / len(values)
        if ratio >= threshold and (best is None or ratio > best.match_ratio):
            best = Finding(
                column=column,
                category=detector.category,
                label=detector.label,
                sensitivity=detector.sensitivity,
                match_ratio=round(ratio, 3),
                source="valeurs",
                example=mask(matches.iloc[0]),
            )
    return best


def _scan_free_text(column: str, values: pd.Series, text_threshold: float) -> list[Finding]:
    """Mode « texte libre » : une ligne par catégorie trouvée dans les phrases."""
    findings: list[Finding] = []
    for detector in DETECTORS:
        hits = values.map(detector.find_in_text)
        rows_with_hits = hits[hits.map(len) > 0]
        ratio = len(rows_with_hits) / len(values)
        if ratio >= text_threshold:
            findings.append(
                Finding(
                    column=column,
                    category=detector.category,
                    label=detector.label,
                    sensitivity=detector.sensitivity,
                    match_ratio=round(ratio, 3),
                    source="texte libre",
                    example=mask(rows_with_hits.iloc[0][0]),
                )
            )
    return findings


def scan_dataframe(df: pd.DataFrame, threshold: float = 0.5, text_threshold: float = 0.05) -> list[Finding]:
    findings: list[Finding] = []
    for raw_column in df.columns:
        column = str(raw_column)
        values = _clean_values(df[raw_column])

        if len(values) > 0:
            whole = _scan_whole_values(column, values, threshold)
            if whole is not None:
                findings.append(whole)
                continue

            if values.str.len().median() >= FREE_TEXT_MIN_MEDIAN_LENGTH:
                text_findings = _scan_free_text(column, values, text_threshold)
                if text_findings:
                    findings.extend(text_findings)
                    continue

        hint = column_hint(column)
        if hint:
            findings.append(
                Finding(
                    column=column,
                    category=hint,
                    label=f"{LIBELLE_INDICE.get(hint, hint)} (d'après le nom)",
                    sensitivity="élevée" if hint in ("nir", "iban", "carte_bancaire", "mot_de_passe") else "standard",
                    match_ratio=0.0,
                    source="nom de colonne",
                    example=mask(values.iloc[0]) if len(values) else "",
                )
            )
    return findings


def scan_file(
    path: Path, sample_size: int = 1000, threshold: float = 0.5, text_threshold: float = 0.05
) -> list[Finding]:
    df = load_table(path, sample_size)
    return scan_dataframe(df, threshold, text_threshold)
