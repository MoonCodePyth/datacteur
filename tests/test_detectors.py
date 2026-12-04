"""Tests des détecteurs. Toutes les valeurs sont fictives."""

from datacteur.detectors import column_hint, is_email, is_iban, is_nir, is_phone_fr


def make_nir(body: str) -> str:
    """Construit un NIR fictif valide à partir de ses 13 premiers caractères."""
    numeric = body.replace("2A", "19").replace("2B", "18")
    return f"{body}{97 - int(numeric) % 97:02d}"


def test_email():
    assert is_email("jeanne.exemple@example.com")
    assert not is_email("pas un email")


def test_phone_fr():
    assert is_phone_fr("06 39 98 00 01")
    assert is_phone_fr("+33 6 39 98 00 01")
    assert is_phone_fr("0639980001")
    assert not is_phone_fr("12345")


def test_nir_valid_and_invalid():
    nir = make_nir("1850199123456")
    assert is_nir(nir)
    assert is_nir(f"{nir[0]} {nir[1:3]} {nir[3:5]} {nir[5:7]} {nir[7:10]} {nir[10:13]} {nir[13:]}")
    wrong_key = nir[:13] + f"{(int(nir[13:]) + 1) % 100:02d}"
    assert not is_nir(wrong_key)


def test_nir_corsica():
    # sexe 2, année 85, mois 02, département 2A, commune 123, ordre 456
    assert is_nir(make_nir("285022A123456"))


def test_iban():
    assert is_iban("FR76 3000 6000 0112 3456 7890 189")  # IBAN d'exemple
    assert not is_iban("FR76 3000 6000 0112 3456 7890 188")


def test_find_in_text():
    from datacteur.detectors import DETECTORS

    by_cat = {d.category: d for d in DETECTORS}
    nir = make_nir("1850199123456")
    text = f"Mon numéro de sécu est {nir}, mail : a.b@example.com, tel 0639980001."
    assert by_cat["nir"].find_in_text(text) == [nir]
    assert by_cat["email"].find_in_text(text) == ["a.b@example.com"]
    assert by_cat["telephone"].find_in_text(text) == ["0639980001"]
    # un NIR avec une mauvaise clé n'est pas retenu
    assert by_cat["nir"].find_in_text(f"Numéro {nir[:13]}00 invalide") == []


def test_column_hint():
    assert column_hint("date_naissance") == "naissance"
    assert column_hint("Prénom") == "identite"
    assert column_hint("montant_commande") is None
