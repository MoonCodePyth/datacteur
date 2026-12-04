"""Génère un jeu de données de démonstration 100 % fictif : examples/clients_demo.csv

- e-mails en @example.com (domaine réservé aux exemples) ;
- numéros de téléphone dans la plage 06 39 98 xx xx, réservée à la fiction ;
- NIR et IBAN fabriqués avec des clés de contrôle valides, mais ne correspondant à personne.

Usage : python examples/generer_demo.py
"""

import csv
import random
import sqlite3
from pathlib import Path

PRENOMS = ["Jeanne", "Paul", "Inès", "Hugo", "Léa", "Malik", "Chloé", "Tom", "Sarah", "Yanis"]
NOMS = ["Exemple", "Fictif", "Modèle", "Dupont-Test", "Martin-Demo"]
VILLES = ["Bordeaux", "Lyon", "Lille", "Nantes", "Marseille"]


def nir_fictif(rng: random.Random) -> str:
    sexe, annee, mois = rng.choice([1, 2]), rng.randint(50, 99), rng.randint(1, 12)
    commune, ordre = rng.randint(1, 999), rng.randint(1, 999)
    body = f"{sexe}{annee:02d}{mois:02d}99{commune:03d}{ordre:03d}"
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

    # Même jeu dans une petite base SQLite, avec une table sans données personnelles.
    base = Path(__file__).parent / "boutique_demo.db"
    base.unlink(missing_ok=True)
    with out.open(encoding="utf-8") as f, sqlite3.connect(base) as c:
        lignes = list(csv.reader(f))
        colonnes = ", ".join(f'"{nom}" TEXT' for nom in lignes[0])
        c.execute(f"CREATE TABLE clients ({colonnes})")
        c.executemany(f"INSERT INTO clients VALUES ({', '.join('?' * len(lignes[0]))})", lignes[1:])
        c.execute("CREATE TABLE produits (id INTEGER, libelle TEXT, prix REAL)")
        c.executemany("INSERT INTO produits VALUES (?, ?, ?)", [(1, "Chaise", 49.9), (2, "Table", 189.0)])
    print(f"Base de démonstration écrite dans {base}")


if __name__ == "__main__":
    main()
