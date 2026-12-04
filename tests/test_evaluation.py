"""Tests de l'évaluation sur un mini jeu annoté fictif."""

import pandas as pd

from datacteur.evaluation import evaluate, parse_annotations


def test_parse_annotations_formats():
    as_dict = "{'[EMAIL_1]': 'a@example.com', '[FIRSTNAME_1]': 'Jeanne'}"
    as_list = [{"label": "EMAIL", "value": "a@example.com"}]
    assert ("EMAIL", "a@example.com") in parse_annotations(as_dict)
    assert ("FIRSTNAME", "Jeanne") in parse_annotations(as_dict)
    assert parse_annotations(as_list) == [("EMAIL", "a@example.com")]
    assert parse_annotations(None) == []
    assert parse_annotations("pas une annotation") == []


def test_evaluate_scores():
    df = pd.DataFrame(
        {
            "unmasked_text": [
                "Écrivez à jeanne@example.com, merci Jeanne.",
                "Contact : paul@example.org ou autre@example.net.",  # autre@ non annoté -> faux positif
                "Appelez le +1 555 0100, c'est Inès.",  # téléphone étranger -> raté
            ],
            "privacy_mask": [
                "{'[EMAIL_1]': 'jeanne@example.com', '[FIRSTNAME_1]': 'Jeanne'}",
                "{'[EMAIL_1]': 'paul@example.org'}",
                "{'[PHONENUMBER_1]': '+1 555 0100', '[FIRSTNAME_1]': 'Inès'}",
            ],
        }
    )
    report = evaluate(df, "unmasked_text", "privacy_mask")

    email = report.scores["email"]
    assert (email.true_positives, email.false_positives, email.false_negatives) == (2, 1, 0)
    assert email.recall == 1.0
    assert round(email.precision, 2) == 0.67

    phone = report.scores["telephone"]
    assert phone.false_negatives == 1 and phone.recall == 0.0

    if "personne" not in report.scores:  # sans Presidio, les prénoms ne sont pas couverts
        assert report.uncovered_labels["FIRSTNAME"] == 2
