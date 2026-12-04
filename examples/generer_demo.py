"""Génère un jeu de données de démonstration 100 % fictif : examples/clients_demo.csv

- e-mails en @example.com (domaine réservé aux exemples) ;
- numéros de téléphone dans la plage 06 39 98 xx xx, réservée à la fiction ;
- NIR et IBAN fabriqués avec des clés de contrôle valides, mais ne correspondant à personne.

Usage : python examples/generer_demo.py
"""

import csv
import random
from pathlib import Path

PRENOMS = ["Jeanne", "Paul", "Inès", "Hugo", "Léa", "Malik", "Chloé", "Tom", "Sarah", "Yanis"]
NOMS = ["Exemple", "Fictif", "Modèle", "Dupont-Test", "Martin-Demo"]
VILLES = ["Bordeaux", "Lyon", "Lille", "Nantes", "Marseille"]


def nir_fictif(rng: random.Random) -> str:
    body = f"{rng.choice([1, 2])}{rng.randint(50, 99):02d}{rng.randint(1, 12):02d}99{rng.randint(1, 999):03d}{rng.randint(1, 999):03d}"
    return f"{body}{97 - int(body) % 97:02d}"


def iban_fictif(rng: random.Random) -> str:
    bban = "".join(str(rng.randint(0, 9)) for _ in range(23))
    numeric = "".join(str(int(c, 36)) for c in bban + "FR00")
    check = 98 - int(numeric) % 97
    return f"FR{check:02d}{bban}"


def main() -> None:
    rng = random.Random(42)
    out = Path(__file__).parent / "clients_demo.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "prenom", "nom", "email", "telephone", "ville", "num_secu", "iban", "montant_commande"])
        for i in range(1, 51):
            prenom, nom = rng.choice(PRENOMS), rng.choice(NOMS)
            writer.writerow([
                i,
                prenom,
                nom,
                f"{prenom.lower()}.{i}@example.com",
                f"06 39 98 {rng.randint(0, 99):02d} {rng.randint(0, 99):02d}",
                rng.choice(VILLES),
                nir_fictif(rng),
                iban_fictif(rng),
                f"{rng.uniform(5, 300):.2f}",
            ])
    print(f"Jeu de démonstration écrit dans {out}")


if __name__ == "__main__":
    main()
