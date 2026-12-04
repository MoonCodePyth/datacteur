"""Évaluation de Datacteur sur un jeu de données annoté.

Le jeu de données doit contenir :
- une colonne de texte non masqué (ex. ``unmasked_text``) ;
- une colonne d'annotations (ex. ``privacy_mask``) donnant, pour chaque ligne,
  les vraies données personnelles et leur type.

Formats d'annotation acceptés (sous forme d'objet Python ou de chaîne) :
- dictionnaire ``{'[EMAIL_1]': 'a@b.com', '[FIRSTNAME_1]': 'Jeanne'}`` ;
- liste ``[{'label': 'EMAIL', 'value': 'a@b.com'}, ...]``.

Pour chaque catégorie couverte, on compare les valeurs trouvées par Datacteur
aux valeurs annotées :
- précision = détections justes / toutes les détections ;
- rappel    = détections justes / toutes les vraies valeurs.
"""

from __future__ import annotations

import ast
import re
from collections import Counter
from dataclasses import dataclass, field

import pandas as pd

from datacteur.detectors import DETECTORS

# Correspondance entre les étiquettes du jeu de données et les catégories Datacteur.
LABEL_TO_CATEGORY: dict[str, str] = {
    "EMAIL": "email",
    "PHONENUMBER": "telephone",
    "PHONE_NUMBER": "telephone",
    "TELEPHONENUM": "telephone",
    "IBAN": "iban",
    "CREDITCARDNUMBER": "carte_bancaire",
    "CREDIT_CARD": "carte_bancaire",
    "PHONEIMEI": "imei",
    "IMEI": "imei",
    "PASSWORD": "mot_de_passe",
    "FIRSTNAME": "personne",
    "LASTNAME": "personne",
    "MIDDLENAME": "personne",
    "CITY": "lieu",
    "STREET": "lieu",
    "STATE": "lieu",
    "COUNTY": "lieu",
}

# Pour les noms et les lieux, on compare mot à mot : Presidio renvoie « Jeanne Dupont »
# alors que le jeu annote séparément FIRSTNAME « Jeanne » et LASTNAME « Dupont ».
CATEGORIES_MOT_A_MOT = {"personne", "lieu"}

# Étiquettes « neutres » : des morceaux d'adresse ou de civilité qui accompagnent souvent un
# nom ou un lieu. Les trouver n'est pas une erreur, les rater non plus.
ETIQUETTES_NEUTRES: dict[str, set[str]] = {
    "lieu": {"BUILDINGNUMBER", "SECONDARYADDRESS", "ORDINALDIRECTION", "ZIPCODE", "NEARBYGPSCOORDINATE"},
    "personne": {"PREFIX"},
}

_LABEL_KEY_RE = re.compile(r"^\[?([A-Z_]+?)(?:_\d+)?\]?$")


@dataclass
class CategoryScore:
    true_positives: int = 0
    false_positives: int = 0
    false_negatives: int = 0

    @property
    def precision(self) -> float:
        found = self.true_positives + self.false_positives
        return self.true_positives / found if found else 0.0

    @property
    def recall(self) -> float:
        expected = self.true_positives + self.false_negatives
        return self.true_positives / expected if expected else 0.0

    @property
    def f1(self) -> float:
        p, r = self.precision, self.recall
        return 2 * p * r / (p + r) if p + r else 0.0


@dataclass
class EvaluationReport:
    rows: int
    scores: dict[str, CategoryScore]
    uncovered_labels: Counter = field(default_factory=Counter)


def _normalize(value: str) -> str:
    return re.sub(r"\s+", "", str(value)).strip(".,;:!?()[]{}<>\"'").lower()


def parse_annotations(raw) -> list[tuple[str, str]]:
    """Transforme une annotation en liste de (étiquette, valeur)."""
    if raw is None or (isinstance(raw, float) and pd.isna(raw)):
        return []
    if isinstance(raw, str):
        try:
            raw = ast.literal_eval(raw)
        except (ValueError, SyntaxError):
            return []
    pairs: list[tuple[str, str]] = []
    if isinstance(raw, dict):
        for key, value in raw.items():
            match = _LABEL_KEY_RE.match(str(key))
            if match:
                pairs.append((match.group(1), str(value)))
    elif isinstance(raw, (list, tuple)) or hasattr(raw, "__iter__"):
        for item in raw:
            if isinstance(item, dict) and "label" in item and "value" in item:
                match = _LABEL_KEY_RE.match(str(item["label"]))
                if match:
                    pairs.append((match.group(1), str(item["value"])))
    return pairs


def _unites(valeurs, category: str) -> set[str]:
    if category in CATEGORIES_MOT_A_MOT:
        return {_normalize(mot) for v in valeurs for mot in str(v).split() if _normalize(mot)}
    return {_normalize(v) for v in valeurs}


def evaluate(df: pd.DataFrame, text_column: str, mask_column: str) -> EvaluationReport:
    detectors = {d.category: d for d in DETECTORS}
    covered = {c for c in LABEL_TO_CATEGORY.values() if c in detectors}
    scores = {category: CategoryScore() for category in covered}
    uncovered: Counter = Counter()

    for text, raw_mask in zip(df[text_column].astype(str), df[mask_column]):
        expected: dict[str, set[str]] = {category: set() for category in covered}
        neutral: dict[str, set[str]] = {category: set() for category in covered}
        for label, value in parse_annotations(raw_mask):
            category = LABEL_TO_CATEGORY.get(label)
            for cat, labels in ETIQUETTES_NEUTRES.items():
                if label in labels and cat in covered:
                    neutral[cat] |= _unites([value], cat)
            if category in covered:
                expected[category] |= _unites([value], category)
            elif not any(label in ETIQUETTES_NEUTRES.get(cat, set()) for cat in covered):
                uncovered[label] += 1

        for category in covered:
            found = _unites(detectors[category].find_in_text(text), category)
            score = scores[category]
            score.true_positives += len(found & expected[category])
            score.false_positives += len(found - expected[category] - neutral[category])
            score.false_negatives += len(expected[category] - found)

    return EvaluationReport(rows=len(df), scores=scores, uncovered_labels=uncovered)
