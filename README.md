# Datacteur

[![Tests](https://github.com/MoonCodePyth/datacteur/actions/workflows/tests.yml/badge.svg)](https://github.com/MoonCodePyth/datacteur/actions/workflows/tests.yml)

**Détecte les données personnelles dans vos données et prépare votre registre des traitements RGPD.**

Datacteur analyse vos fichiers (et bientôt vos bases de données) en local, repère les colonnes
contenant des données personnelles, avec une attention particulière aux formats français
(numéro de sécurité sociale, IBAN, téléphones), puis vous aide à documenter vos traitements.

> ⚠️ Datacteur est une **aide à la conformité**, pas une certification. La qualification
> finale des données et des traitements revient au responsable du traitement ou au DPO.

## Pourquoi

- Avant d'envoyer des données à un LLM, de les partager ou de les publier, il faut savoir ce qu'elles contiennent.
- Le registre des activités de traitement (article 30 du RGPD) est obligatoire mais rarement à jour.
- Les outils existants sont souvent lourds, payants ou pensés pour d'autres pays.

## Installation

```bash
pip install datacteur                 # version de base
pip install "datacteur[nlp,db]"       # + noms/lieux (Presidio) et PostgreSQL
```

Pour contribuer, depuis les sources :

```bash
git clone https://github.com/MoonCodePyth/datacteur.git
cd datacteur
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

## Utilisation

```bash
# Générer un jeu de démonstration 100 % fictif
python examples/generer_demo.py

# Analyser un fichier CSV ou Parquet
datacteur scan examples/clients_demo.csv

# Sortie JSON (pour l'intégrer à un pipeline)
datacteur scan examples/clients_demo.csv --json
```

Le code de sortie vaut `1` si des données personnelles sont détectées : pratique pour bloquer une CI.

## Scanner une base de données

```bash
# SQLite : aucune dépendance supplémentaire
datacteur scan-db sqlite:///examples/boutique_demo.db

# PostgreSQL (et autres moteurs) : via SQLAlchemy
pip install -e ".[db]"
datacteur scan-db "postgresql+psycopg://utilisateur@localhost:5432/ma_base" --schema public --tables clients,commandes
```

- **Lecture seule** et **échantillon** de lignes par table (`--sample`, 1 000 par défaut).
- L'URL de connexion, qui peut contenir un mot de passe, **n'est jamais affichée** ni écrite dans le registre :
  seul le nom de la base apparaît. Préférez un fichier `~/.pgpass` à un mot de passe dans l'URL.
- Une base peut alimenter directement le registre :
  `datacteur registre --db sqlite:///examples/boutique_demo.db --nom "Gestion des clients"`.

## Registre des traitements

Datacteur pré-remplit la fiche de registre d'un traitement (article 30 du RGPD), en YAML et en Markdown :

```bash
datacteur registre examples/clients_demo.csv --nom "Gestion des clients" --responsable "Ma Société, 1 rue Exemple, Bordeaux"
```

- **Rempli automatiquement** : catégories de données personnelles (inspirées du modèle CNIL),
  colonnes concernées, niveau de sensibilité, points de vigilance (NIR, coordonnées bancaires…).
- **Laissé « À COMPLÉTER »** : finalités, base légale, personnes concernées, destinataires,
  transferts hors UE, durées de conservation, mesures de sécurité.
- **Registre vivant** : relancer la commande après une évolution des données met à jour
  les catégories détectées **sans écraser** ce qui a été complété à la main.
  Versionnez le dossier `registre/` dans Git pour garder l'historique.

### Export Excel

```bash
datacteur exporter registre --sortie registre.xlsx
```

Un classeur réunit toutes les fiches : onglets **Registre**, **Données**, **Vigilance** et
**Suggestions IA**. Les cases encore « À COMPLÉTER » sont surlignées en orange, les données
à sensibilité élevée en rouge.

### Suggestions par une IA locale (optionnel)

Avec [Ollama](https://ollama.com) installé sur votre machine, Datacteur peut proposer
finalités, base légale, destinataires, durées de conservation et mesures de sécurité :

```bash
ollama pull mistral-nemo
datacteur registre examples/clients_demo.csv --nom "Gestion des clients" --ia
```

- **Rien ne quitte votre machine** : le modèle tourne en local.
- **Aucune donnée personnelle n'est envoyée au modèle**, seulement le nom du traitement,
  les catégories de données et les noms de colonnes.
- Les propositions sont rangées dans une section « Suggestions de l'IA » **à valider** :
  elles ne remplacent jamais une rubrique de la fiche. Une base légale inventée par le
  modèle (hors des six bases du RGPD) est automatiquement écartée.
- Modèle par défaut : `mistral-nemo` (12 milliards de paramètres, tient dans 12 Go de mémoire vidéo).
  Autre modèle : `--modele mistral`.
- La base légale est proposée **finalité par finalité**, et le modèle signale les données
  qui ne semblent pas nécessaires (**alertes de minimisation**, article 5 du RGPD).

#### Comparaison des modèles (traitement « Gestion des clients » du jeu de démonstration)

| Critère | mistral (7B) | mistral-nemo (12B) |
|---|---|---|
| Finalités inventées | oui (newsletter, factures, paiements) | non |
| Base légale | correcte pour les commandes, erronée pour la facturation | correcte |
| Alerte NIR (minimisation) | reformule le point de vigilance | recommande de supprimer la colonne `num_secu` |
| Personnes concernées | ajoute des « employés » sans raison | clients uniquement |
| Durée de conservation | vague (« raisonnable ») | précise, mais justification approximative |

Conclusion : l'IA reste une aide à la rédaction. Les points certains (comme le NIR) sont traités
par des règles déterministes de Datacteur, indépendantes du modèle.

## Évaluation

Datacteur se mesure sur des jeux de données annotés (données synthétiques uniquement) :

```bash
datacteur evaluer data/jeu_annote.parquet --texte unmasked_text --annotations privacy_mask
```

La commande affiche, par catégorie, la **précision** (part des détections justes)
et le **rappel** (part des vraies données retrouvées), ainsi que les types de données
pas encore couverts.

### Résultats

Mesurés sur le jeu synthétique [TypicaAI/pii-masking-60k_fr](https://huggingface.co/datasets/TypicaAI/pii-masking-60k_fr)
(texte libre en français) :

| Catégorie | Précision | Rappel | F1 | Méthode |
|---|---|---|---|---|
| E-mail | 99 % | 100 % | 99 % | expression régulière |
| IBAN | 100 % | 100 % | 100 % | format + modulo 97 |
| IMEI | 100 % | 96 % | 98 % | 15 chiffres + Luhn |
| Téléphone | 86 % | 32 % | 47 % | libphonenumber |
| Nom de personne | 56 % | 66 % | 60 % | Presidio + spaCy `fr_core_news_md`, nettoyé |
| Mot de passe | 90 % | 85 % | 87 % | contexte + complexité, noms d'utilisateur et montants exclus |
| Lieu | 42 % | 67 % | 52 % | Presidio + spaCy `fr_core_news_md`, nettoyé |
| Carte bancaire | 33 % | 8 % | 14 % | Luhn (voir limite ci-dessous) |

Le nettoyage des détections Presidio (formules de politesse, civilités, e-mails et identifiants
pris pour des noms ou des lieux) a fait passer la précision des noms de **35 % à 56 %** sans perte de rappel.

Pour les noms et les lieux (option `nlp`), la comparaison se fait mot à mot. Les morceaux
d'adresse (numéro de rue, complément, direction, code postal) et les civilités sont
« neutres » : les trouver ou les rater n'est pas compté comme une erreur.

> **Limite connue des données synthétiques.** Dans le jeu TypicaAI/pii-masking-60k_fr, seuls
> 10 % des numéros de carte annotés respectent la clé de Luhn : les autres sont des suites de
> chiffres aléatoires qu'aucune vraie carte ne peut avoir. Datacteur conserve volontairement
> la vérification de Luhn, indispensable pour éviter les fausses alertes sur des données réelles.

## Option : noms de personnes et lieux (Presidio)

```bash
pip install -e ".[nlp]"
python -m spacy download fr_core_news_md
```

Une fois installés, Datacteur détecte aussi les **noms de personnes** et les **lieux** dans le
texte libre, grâce à [Microsoft Presidio](https://github.com/microsoft/presidio) et à un modèle
spaCy français. Sans ces paquets, ces deux détecteurs sont simplement désactivés.

## Deux modes de détection

- **valeurs** : la cellule entière est une donnée personnelle (une colonne d'e-mails, de NIR…) ;
- **texte libre** : la cellule contient des données personnelles au milieu d'une phrase
  (commentaires, messages, tickets). Réglable avec `--text-threshold` (5 % des lignes par défaut).

## Ce qui est détecté (v0.5)

| Catégorie | Méthode | Sensibilité |
|---|---|---|
| Adresse e-mail | format | standard |
| Téléphone (tous pays, via libphonenumber) | format + validité du numéro | standard |
| Numéro de sécurité sociale (NIR) | format + clé de contrôle | élevée |
| IBAN | format + modulo 97 | élevée |
| Carte bancaire | 13 à 19 chiffres + clé de Luhn | élevée |
| Identifiant de téléphone (IMEI) | 15 chiffres + clé de Luhn | standard |
| Mot de passe | annoncé dans la phrase (« mot de passe : … »), jeton complexe (minuscules, majuscules, chiffres et symboles) ou chaîne aléatoire de lettres et chiffres ; noms d'utilisateur et montants exclus | élevée |
| Nom, prénom, adresse, date de naissance… | indices dans le nom de colonne | standard |

## Feuille de route

- [x] Scan de fichiers CSV et Parquet
- [x] Détection dans le texte libre (e-mail, téléphone, NIR, IBAN)
- [x] Commande d'évaluation (précision, rappel, F1)
- [x] Cartes bancaires, IMEI et téléphones internationaux
- [x] Scan de bases de données (SQLite natif, PostgreSQL et autres via SQLAlchemy)
- [x] Détection enrichie avec Microsoft Presidio (noms de personnes, lieux), en option
- [x] Génération de fiches de registre (YAML, Markdown) inspirées du modèle CNIL
- [x] Export Excel des fiches de registre
- [x] Suggestions de finalité, base légale et durée de conservation par un LLM local (Ollama)
- [x] Intégration continue (GitHub Actions : ruff + pytest)
- [x] Publication automatique sur PyPI (GitHub Release → Trusted Publishing)
- [ ] GitHub Action de scan et intégration dbt

## Principes

- **Local d'abord** : aucune donnée analysée ne quitte votre machine.
- **Échantillonnage** : seules les premières lignes sont lues (option `--sample`).
- **Masquage** : les exemples affichés sont toujours masqués.
- **Données fictives uniquement** dans ce dépôt.

## Licence

MIT
