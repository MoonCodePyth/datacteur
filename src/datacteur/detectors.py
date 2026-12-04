"""Détecteurs de données personnelles, avec un accent sur les formats français.

Chaque détecteur reçoit une valeur (str) et renvoie True s'il la reconnaît.
Les détecteurs qui le permettent vérifient une clé de contrôle (NIR, IBAN)
pour limiter les faux positifs.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable

# --- Expressions régulières -------------------------------------------------

EMAIL_RE = re.compile(r"^[\w.+-]+@[\w-]+(\.[\w-]+)+$")
PHONE_FR_RE = re.compile(r"^(?:\+33\s?|0033\s?|0)[1-9](?:[\s.-]?\d{2}){4}$")
NIR_RE = re.compile(r"^[1-478]\d{4}(?:\d{2}|2[AB])\d{6}\d{2}$")
IBAN_RE = re.compile(r"^[A-Z]{2}\d{2}[A-Z0-9]{11,30}$")


def _compact(value: str) -> str:
    """Supprime espaces, points et tirets, met en majuscules."""
    return re.sub(r"[\s.-]", "", value).upper()


# --- Détecteurs -------------------------------------------------------------

def is_email(value: str) -> bool:
    return bool(EMAIL_RE.match(value.strip()))


def is_phone_fr(value: str) -> bool:
    return bool(PHONE_FR_RE.match(value.strip()))


def is_nir(value: str) -> bool:
    """Numéro de sécurité sociale (NIR) : 13 chiffres + clé de contrôle sur 2 chiffres.

    Clé = 97 - (numéro modulo 97). Pour la Corse, 2A et 2B sont remplacés
    par 19 et 18 avant le calcul.
    """
    nir = _compact(value)
    if not NIR_RE.match(nir):
        return False
    body, key = nir[:13], int(nir[13:])
    body = body.replace("2A", "19").replace("2B", "18")
    return 97 - (int(body) % 97) == key


def is_iban(value: str) -> bool:
    """IBAN, validé par la règle du modulo 97."""
    iban = _compact(value)
    if not IBAN_RE.match(iban):
        return False
    rearranged = iban[4:] + iban[:4]
    digits = "".join(str(int(c, 36)) for c in rearranged)
    return int(digits) % 97 == 1


# --- Motifs de recherche dans du texte libre ---------------------------------
# Versions non ancrées des formats ci-dessus : elles repèrent des candidats au
# milieu d'une phrase, que la fonction check() valide ensuite (clé de contrôle).

EMAIL_SEARCH = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE_FR_SEARCH = re.compile(r"(?<![\d+])(?:\+33\s?|0033\s?|0)[1-9](?:[\s.-]?\d{2}){4}(?!\d)")
NIR_SEARCH = re.compile(r"(?<!\d)[1-478]\s?\d{2}\s?\d{2}\s?(?:\d{2}|2[AB])\s?\d{3}\s?\d{3}\s?\d{2}(?!\d)")
IBAN_SEARCH = re.compile(r"\b[A-Z]{2}\d{2}(?:\s?[A-Z0-9]{4}){2,7}(?:\s?[A-Z0-9]{1,4})?\b")


@dataclass(frozen=True)
class Detector:
    category: str  # catégorie de donnée personnelle
    label: str  # libellé lisible en français
    sensitivity: str  # "standard" ou "élevée"
    check: Callable[[str], bool]
    search: re.Pattern  # motif pour trouver des candidats dans du texte

    def find_in_text(self, text: str) -> list[str]:
        """Renvoie les occurrences validées trouvées dans un texte."""
        return [m.group(0) for m in self.search.finditer(text) if self.check(m.group(0))]


DETECTORS: list[Detector] = [
    Detector("email", "Adresse e-mail", "standard", is_email, EMAIL_SEARCH),
    Detector("telephone", "Numéro de téléphone (France)", "standard", is_phone_fr, PHONE_FR_SEARCH),
    Detector("nir", "Numéro de sécurité sociale (NIR)", "élevée", is_nir, NIR_SEARCH),
    Detector("iban", "Coordonnées bancaires (IBAN)", "élevée", is_iban, IBAN_SEARCH),
]

# --- Indices dans les noms de colonnes ---------------------------------------
# Un nom de colonne évocateur suffit à signaler une colonne, même si les
# valeurs ne correspondent à aucun format (ex. : nom, prénom, adresse).

COLUMN_HINTS: dict[str, tuple[str, ...]] = {
    "identite": ("nom", "prenom", "prénom", "name", "firstname", "lastname"),
    "email": ("email", "mail", "courriel"),
    "telephone": ("tel", "telephone", "téléphone", "phone", "mobile", "portable"),
    "adresse": ("adresse", "address", "rue", "code_postal", "cp", "ville"),
    "naissance": ("naissance", "birth", "date_naissance", "dob"),
    "nir": ("nir", "secu", "securite_sociale", "ssn", "insee"),
    "iban": ("iban", "rib", "bic"),
}


def column_hint(column_name: str) -> str | None:
    """Renvoie la catégorie suggérée par le nom de colonne, ou None."""
    tokens = re.split(r"[\s_\-.]+", column_name.lower())
    for category, hints in COLUMN_HINTS.items():
        if any(token in hints for token in tokens) or column_name.lower() in hints:
            return category
    return None
