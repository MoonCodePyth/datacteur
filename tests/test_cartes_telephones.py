"""Tests v0.4 : cartes bancaires (Luhn) et téléphones internationaux. Valeurs fictives."""

import pytest

from datacteur.detectors import (
    DETECTORS,
    HAS_PHONENUMBERS,
    find_credit_cards,
    is_credit_card,
    is_phone,
    luhn_valid,
)

# Numéros de test publiés par les réseaux de paiement (aucune vraie carte).
VISA_TEST = "4111 1111 1111 1111"
MASTERCARD_TEST = "5555-5555-5555-4444"
AMEX_TEST = "378282246310005"


def test_luhn():
    assert luhn_valid("4111111111111111")
    assert not luhn_valid("4111111111111112")


def test_credit_card_values():
    assert is_credit_card(VISA_TEST)
    assert is_credit_card(MASTERCARD_TEST)
    assert is_credit_card(AMEX_TEST)
    assert not is_credit_card("4111 1111 1111 1112")  # mauvaise clé
    assert not is_credit_card("0000000000000000")  # chiffres identiques
    assert not is_credit_card("1234")


def test_credit_card_in_text():
    text = f"Payé avec la carte {VISA_TEST} hier, commande n° 12345."
    assert find_credit_cards(text) == [VISA_TEST]


def test_iban_is_not_taken_for_a_card():
    text = "Virement vers FR76 3000 6000 0112 3456 7890 189 effectué."
    assert find_credit_cards(text) == []


def test_french_phone_still_detected():
    by_cat = {d.category: d for d in DETECTORS}
    assert is_phone("06 39 98 00 01")
    assert by_cat["telephone"].find_in_text("Rappelez le 06 39 98 00 01 svp") == ["06 39 98 00 01"]


@pytest.mark.skipif(not HAS_PHONENUMBERS, reason="phonenumbers non installé")
def test_international_phones():
    by_cat = {d.category: d for d in DETECTORS}
    assert is_phone("+44 20 7946 0958")  # Royaume-Uni, plage réservée aux fictions
    found = by_cat["telephone"].find_in_text("Appelez Londres au +44 20 7946 0958 ou Paris au 01 42 68 53 00.")
    assert len(found) == 2
    assert not is_phone("12345")


# IMEI de test : 49015420323751 + clé de Luhn (exemple de documentation, fictif).
IMEI_TEST = "490154203237518"


def test_imei_not_a_card():
    from datacteur.detectors import find_imeis, is_imei

    assert is_imei(IMEI_TEST)
    assert not is_credit_card(IMEI_TEST)  # 15 chiffres hors American Express
    assert is_credit_card(AMEX_TEST) and not is_imei(AMEX_TEST)
    assert find_imeis(f"Mon téléphone a l'IMEI {IMEI_TEST}, merci.") == [IMEI_TEST]
