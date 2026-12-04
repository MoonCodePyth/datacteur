"""Détecteurs de données personnelles, avec un accent sur les formats français.

Chaque détecteur reçoit une valeur (str) et renvoie True s'il la reconnaît.
Les détecteurs qui le permettent vérifient une clé de contrôle (NIR, IBAN,
carte bancaire) pour limiter les faux positifs.

Les téléphones sont reconnus dans tous les pays grâce à la librairie
``phonenumbers`` (portage Python de libphonenumber de Google). Si elle n'est
pas installée, Datacteur se replie sur le seul format français.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, Optional

try:
    import phonenumbers

    HAS_PHONENUMBERS = True
except ImportError:  # pragma: no cover - dépend de l'environnement
    phonenumbers = None
    HAS_PHONENUMBERS = False

# Région utilisée pour interpréter les numéros sans indicatif (ex. 06 12 34 56 78).
DEFAULT_REGION = "FR"

# --- Expressions régulières -------------------------------------------------

EMAIL_RE = re.compile(r"^[\w.+-]+@[\w-]+(\.[\w-]+)+$")
PHONE_FR_RE = re.compile(r"^(?:\+33\s?|0033\s?|0)[1-9](?:[\s.-]?\d{2}){4}$")
NIR_RE = re.compile(r"^[1-478]\d{4}(?:\d{2}|2[AB])\d{6}\d{2}$")
IBAN_RE = re.compile(r"^[A-Z]{2}\d{2}[A-Z0-9]{11,30}$")
CARD_RE = re.compile(r"^\d{13,19}$")


def _compact(value: str) -> str:
    """Supprime espaces, points et tirets, met en majuscules."""
    return re.sub(r"[\s.-]", "", value).upper()


# --- Détecteurs -------------------------------------------------------------

def is_email(value: str) -> bool:
    return bool(EMAIL_RE.match(value.strip()))


def is_phone_fr(value: str) -> bool:
    return bool(PHONE_FR_RE.match(value.strip()))


def is_phone(value: str) -> bool:
    """Téléphone de n'importe quel pays (valide selon libphonenumber)."""
    value = value.strip()
    # Le format français reste accepté tel quel : libphonenumber rejette les
    # plages non attribuées, dont la plage 06 39 98 xx xx réservée à la fiction.
    if is_phone_fr(value) or not HAS_PHONENUMBERS:
        return is_phone_fr(value)
    if not re.fullmatch(r"[\d\s().+\-]{7,25}", value):
        return False
    try:
        number = phonenumbers.parse(value, DEFAULT_REGION)
    except phonenumbers.NumberParseException:
        return False
    return phonenumbers.is_valid_number(number)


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


def luhn_valid(digits: str) -> bool:
    """Algorithme de Luhn, utilisé par les numéros de carte bancaire."""
    total = 0
    for i, char in enumerate(reversed(digits)):
        n = int(char)
        if i % 2 == 1:
            n = n * 2 - 9 if n > 4 else n * 2
        total += n
    return total % 10 == 0


def is_credit_card(value: str) -> bool:
    """Numéro de carte bancaire : 13 à 19 chiffres + clé de Luhn.

    Les seules cartes de 15 chiffres sont les American Express (préfixe 34 ou 37) :
    les autres numéros de 15 chiffres valides selon Luhn sont des IMEI.
    """
    card = _compact(value)
    if not CARD_RE.match(card) or len(set(card)) == 1:
        return False
    if len(card) == 15 and not card.startswith(("34", "37")):
        return False
    if is_nir(card):  # un NIR de 15 chiffres peut passer Luhn par hasard
        return False
    return luhn_valid(card)


def is_imei(value: str) -> bool:
    """Identifiant de téléphone mobile (IMEI) : 15 chiffres + clé de Luhn."""
    imei = _compact(value)
    if not re.fullmatch(r"\d{15}", imei) or len(set(imei)) == 1:
        return False
    if imei.startswith(("34", "37")) or is_nir(imei):  # American Express ou NIR
        return False
    return luhn_valid(imei)


_MDP_INTERDITS = re.compile(r"[/@]|https?|www\\.", re.IGNORECASE)
# Nom d'utilisateur du type Prenom.Nom42 ou Prenom_Nom7 : ce n'est pas un mot de passe.
_NOM_UTILISATEUR = re.compile(r"^[A-Z][a-zà-ÿ]+[._-][A-Z][A-Za-zà-ÿ-]*\d*$")
# Montant : nombre à deux décimales (74.98, 89555,58), avec ou sans devise autour.
_MONTANT = re.compile(r"\d[.,]\d{2}(?!\d)")
# Symboles « faibles », fréquents dans les identifiants : ils ne suffisent pas à faire un mot de passe.
_SYMBOLES_FAIBLES = set("._-")


def _ressemble_a_autre_chose(value: str) -> bool:
    return bool(_MDP_INTERDITS.search(value) or _NOM_UTILISATEUR.match(value) or _MONTANT.search(value))


def is_password(value: str) -> bool:
    """Mot de passe probable, sans espace, selon l'une de deux formes :

    - « complexe » : 8 à 64 caractères mêlant minuscules, majuscules, chiffres et symboles ;
    - « aléatoire » : 10 à 20 lettres et chiffres, avec au moins un chiffre placé AVANT une lettre
      (ex. ``omn1ecbpyjqc``), ce qui écarte les mots suivis d'une année comme ``Bordeaux2026``.
    """
    value = value.strip()
    if " " in value or _ressemble_a_autre_chose(value):
        return False
    if 8 <= len(value) <= 64:
        familles = (
            any(c.islower() for c in value),
            any(c.isupper() for c in value),
            any(c.isdigit() for c in value),
            any(not c.isalnum() and c not in _SYMBOLES_FAIBLES for c in value),
        )
        if all(familles):
            return True
    if value.isalnum() and 10 <= len(value) <= 20 and any(c.islower() for c in value):
        return bool(re.search(r"\d[A-Za-z]", value))
    return False


# Un mot de passe annoncé dans la phrase (« mot de passe : … », « mdp = … ») est retenu
# même s'il est simple ; sinon, seul un jeton « complexe » au sens de is_password() l'est.
PASSWORD_CONTEXT = re.compile(
    r"(?:mot de passe|mots de passe|mdp|password|passwd|pwd)"
    r"(?:\s+(?:est|actuel|temporaire|provisoire|initial|par défaut))*\s*[:=]?\s*"
    r"[«\"']?(?P<mdp>[^\s«»\"',;]{6,64})",
    re.IGNORECASE,
)
_PONCTUATION_FINALE = ".,;:!?)»\"'"


def find_passwords(text: str) -> list[str]:
    trouves: list[str] = []
    for m in PASSWORD_CONTEXT.finditer(text):
        candidat = m.group("mdp").rstrip(_PONCTUATION_FINALE)
        if len(candidat) >= 6 and not _ressemble_a_autre_chose(candidat) and candidat not in trouves:
            trouves.append(candidat)
    # Les passages « mot de passe : … » déjà traités sont retirés avant la recherche par complexité.
    for jeton in PASSWORD_CONTEXT.sub(" ", text).split():
        jeton = jeton.strip(_PONCTUATION_FINALE + "(«")
        if is_password(jeton) and jeton not in trouves:
            trouves.append(jeton)
    return trouves


# --- Recherche dans du texte libre -------------------------------------------
# Versions non ancrées des formats ci-dessus : elles repèrent des candidats au
# milieu d'une phrase, que la fonction check() valide ensuite (clé de contrôle).

EMAIL_SEARCH = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE_FR_SEARCH = re.compile(r"(?<![\d+])(?:\+33\s?|0033\s?|0)[1-9](?:[\s.-]?\d{2}){4}(?!\d)")
NIR_SEARCH = re.compile(r"(?<!\d)[1-478]\s?\d{2}\s?\d{2}\s?(?:\d{2}|2[AB])\s?\d{3}\s?\d{3}\s?\d{2}(?!\d)")
IBAN_SEARCH = re.compile(r"\b[A-Z]{2}\d{2}(?:\s?[A-Z0-9]{4}){2,7}(?:\s?[A-Z0-9]{1,4})?\b")
# Suite maximale de chiffres (séparés au plus par un espace ou un tiret), non collée
# à une lettre : évite de prendre un morceau d'IBAN pour une carte bancaire.
DIGIT_RUN_SEARCH = re.compile(r"(?<![\w-])\d(?:[ -]?\d)*(?![\w-])")


def find_credit_cards(text: str) -> list[str]:
    return [m.group(0) for m in DIGIT_RUN_SEARCH.finditer(text) if is_credit_card(m.group(0))]


def find_imeis(text: str) -> list[str]:
    return [m.group(0) for m in DIGIT_RUN_SEARCH.finditer(text) if is_imei(m.group(0))]


def find_phones(text: str) -> list[str]:
    """Trouve les téléphones dans un texte (tous pays si phonenumbers est installé)."""
    found = [m.group(0) for m in PHONE_FR_SEARCH.finditer(text)]
    if not HAS_PHONENUMBERS:
        return found
    seen = {re.sub(r"\D", "", f)[-9:] for f in found}
    matcher = phonenumbers.PhoneNumberMatcher(text, DEFAULT_REGION, leniency=phonenumbers.Leniency.VALID)
    for match in matcher:
        key = re.sub(r"\D", "", match.raw_string)[-9:]
        if key not in seen:  # évite de compter deux fois un numéro français
            seen.add(key)
            found.append(match.raw_string)
    return found


@dataclass(frozen=True)
class Detector:
    category: str  # catégorie de donnée personnelle
    label: str  # libellé lisible en français
    sensitivity: str  # "standard" ou "élevée"
    check: Callable[[str], bool]
    search: Optional[re.Pattern] = None  # motif pour trouver des candidats dans du texte
    finder: Optional[Callable[[str], list[str]]] = None  # recherche sur mesure (prioritaire)

    def find_in_text(self, text: str) -> list[str]:
        """Renvoie les occurrences validées trouvées dans un texte."""
        if self.finder is not None:
            return self.finder(text)
        if self.search is None:
            return []
        return [m.group(0) for m in self.search.finditer(text) if self.check(m.group(0))]


DETECTORS: list[Detector] = [
    Detector("email", "Adresse e-mail", "standard", is_email, search=EMAIL_SEARCH),
    Detector(
        "telephone",
        "Numéro de téléphone" if HAS_PHONENUMBERS else "Numéro de téléphone (France)",
        "standard",
        is_phone,
        finder=find_phones,
    ),
    Detector("nir", "Numéro de sécurité sociale (NIR)", "élevée", is_nir, search=NIR_SEARCH),
    Detector("iban", "Coordonnées bancaires (IBAN)", "élevée", is_iban, search=IBAN_SEARCH),
    Detector("carte_bancaire", "Numéro de carte bancaire", "élevée", is_credit_card, finder=find_credit_cards),
    Detector("imei", "Identifiant de téléphone (IMEI)", "standard", is_imei, finder=find_imeis),
    Detector("mot_de_passe", "Mot de passe", "élevée", is_password, finder=find_passwords),
]


def _ajouter_detecteurs_nlp() -> None:
    """Ajoute les détecteurs de personnes et de lieux si Presidio est installé (texte libre uniquement)."""
    from datacteur.nlp import presidio_disponible, trouver_entites

    if not presidio_disponible():
        return
    DETECTORS.extend(
        [
            Detector("personne", "Nom de personne", "standard", lambda _v: False,
                     finder=lambda texte: trouver_entites(texte, "PERSON")),
            Detector("lieu", "Lieu ou adresse", "standard", lambda _v: False,
                     finder=lambda texte: trouver_entites(texte, "LOCATION")),
        ]
    )


_ajouter_detecteurs_nlp()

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
    "carte_bancaire": ("carte", "card", "cb", "pan"),
    "imei": ("imei",),
    "mot_de_passe": ("password", "mdp", "pwd", "passwd", "mot_de_passe", "motdepasse"),
}


def column_hint(column_name: str) -> str | None:
    """Renvoie la catégorie suggérée par le nom de colonne, ou None."""
    tokens = re.split(r"[\s_\-.]+", column_name.lower())
    for category, hints in COLUMN_HINTS.items():
        if any(token in hints for token in tokens) or column_name.lower() in hints:
            return category
    return None
