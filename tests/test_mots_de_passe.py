"""Tests du détecteur de mots de passe. Valeurs fictives."""

from datacteur.detectors import column_hint, find_passwords, is_password


def test_is_password():
    assert is_password("aB3$kLm9q")
    assert not is_password("motdepasse")  # une seule famille de caractères
    assert not is_password("Bonjour2026")  # pas de symbole
    assert not is_password("https://ex.com/Ab1!")  # URL
    assert not is_password("a.b@example.com")  # e-mail
    assert not is_password("FR7630006000011234567890189")  # IBAN


def test_mot_de_passe_annonce():
    assert find_passwords("Votre mot de passe temporaire est : soleil42.") == ["soleil42"]
    assert find_passwords("mdp=Azerty123") == ["Azerty123"]
    assert find_passwords("Password: «xK9#mPq2»") == ["xK9#mPq2"]


def test_mot_de_passe_complexe_sans_contexte():
    assert find_passwords("Connectez-vous avec Zt7!pQx2w puis changez-le.") == ["Zt7!pQx2w"]
    assert find_passwords("Bonjour, la réunion est à 14h à Paris.") == []


def test_indice_colonne():
    assert column_hint("mot_de_passe") == "mot_de_passe"
    assert column_hint("user_pwd") == "mot_de_passe"
