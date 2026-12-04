"""Génération de fiches du registre des activités de traitement (article 30 du RGPD).

Datacteur pré-remplit ce qu'il peut déduire des données (catégories de données
personnelles, colonnes concernées, points de vigilance) et laisse « À COMPLÉTER »
ce qui relève d'une décision humaine (finalité, base légale, durée de conservation…).

Les fiches sont enregistrées en YAML (lisible par une machine, versionnable dans Git)
et en Markdown (lisible par un humain). Relancer la génération met à jour les données
détectées sans écraser ce qui a déjà été complété à la main.
"""

from __future__ import annotations

import re
import unicodedata
from datetime import date
from pathlib import Path

import yaml

from datacteur.scanner import Finding

A_COMPLETER = "À COMPLÉTER"

# Catégories de données inspirées du modèle de registre de la CNIL.
CATEGORIE_CNIL: dict[str, str] = {
    "identite": "État civil, identité, données d'identification",
    "naissance": "État civil, identité, données d'identification",
    "adresse": "État civil, identité, données d'identification",
    "email": "Coordonnées (e-mail, téléphone)",
    "telephone": "Coordonnées (e-mail, téléphone)",
    "iban": "Informations d'ordre économique et financier",
    "carte_bancaire": "Informations d'ordre économique et financier",
    "nir": "Numéro de sécurité sociale (NIR)",
    "imei": "Données de connexion et identifiants techniques",
    "mot_de_passe": "Données de connexion et identifiants techniques",
}

VIGILANCE: dict[str, str] = {
    "nir": "Le NIR ne peut être utilisé que dans les cas prévus par la réglementation "
    "(décret « cadre NIR ») : vérifier que ce traitement en fait partie.",
    "carte_bancaire": "Numéros de carte bancaire : limiter la conservation au strict nécessaire "
    "et ne jamais conserver le cryptogramme visuel.",
    "iban": "Coordonnées bancaires : accès à restreindre et à tracer.",
    "mot_de_passe": "Mots de passe en clair : ne jamais les stocker ni les transmettre ainsi ; "
    "utiliser un hachage adapté (bcrypt, Argon2) et les retirer des exports.",
}

# Libellés lisibles pour les colonnes repérées par leur seul nom.
LIBELLE_INDICE: dict[str, str] = {
    "identite": "Nom, prénom",
    "adresse": "Adresse postale",
    "naissance": "Date de naissance",
    "email": "Adresse e-mail",
    "telephone": "Numéro de téléphone",
    "nir": "Numéro de sécurité sociale (NIR)",
    "iban": "Coordonnées bancaires (IBAN)",
    "carte_bancaire": "Numéro de carte bancaire",
    "imei": "Identifiant de téléphone (IMEI)",
    "mot_de_passe": "Mot de passe",
}

BASES_LEGALES = [
    "consentement",
    "contrat",
    "obligation légale",
    "sauvegarde des intérêts vitaux",
    "mission d'intérêt public",
    "intérêt légitime",
]

# Traitements pour lesquels la présence d'un NIR est habituelle (paie, RH, santé…).
TRAITEMENTS_NIR_HABITUELS = re.compile(
    r"paie|salari|\brh\b|ressources humaines|personnel|embauche|sant[ée]|mutuelle|pr[ée]voyance|"
    r"s[ée]curit[ée] sociale|retraite|patient|m[ée]dical"
)

# Champs remplis par Datacteur : ils sont recalculés à chaque génération.
CHAMPS_AUTOMATIQUES = ("categories_de_donnees", "sources_analysees", "points_de_vigilance", "mise_a_jour")


def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "traitement"


def construire_fiche(
    nom: str,
    resultats: dict[str, list[Finding]],
    responsable: str = A_COMPLETER,
    dpo: str = A_COMPLETER,
) -> dict:
    """Construit une fiche de registre à partir des résultats de scan, fichier par fichier."""
    categories: dict[str, dict] = {}
    vigilance: list[str] = []
    for fichier, findings in resultats.items():
        for f in findings:
            libelle = CATEGORIE_CNIL.get(f.category, "Autres données personnelles")
            entree = categories.setdefault(libelle, {"donnees": set(), "colonnes": set(), "sensibilite": "standard"})
            donnee = LIBELLE_INDICE.get(f.category, f.label) if f.source == "nom de colonne" else f.label
            entree["donnees"].add(donnee)
            entree["colonnes"].add(f"{Path(fichier).name} → {f.column}")
            if f.sensitivity == "élevée":
                entree["sensibilite"] = "élevée"
            if f.category in VIGILANCE and VIGILANCE[f.category] not in vigilance:
                vigilance.append(VIGILANCE[f.category])

    categories_trouvees = {f.category for findings in resultats.values() for f in findings}
    if "nir" in categories_trouvees and not TRAITEMENTS_NIR_HABITUELS.search(nom.lower()):
        vigilance.insert(
            0,
            f"Minimisation : un NIR dans un traitement « {nom} » est inhabituel. "
            "Sauf obligation légale précise, ces données ne devraient pas être collectées : "
            "envisager de supprimer la colonne.",
        )

    return {
        "traitement": nom,
        "creation": date.today().isoformat(),
        "mise_a_jour": date.today().isoformat(),
        "responsable_du_traitement": responsable,
        "delegue_a_la_protection_des_donnees": dpo,
        "finalites": [A_COMPLETER],
        "base_legale": {"valeur": A_COMPLETER, "choix_possibles": BASES_LEGALES},
        "personnes_concernees": [A_COMPLETER + " (ex. clients, salariés, prospects)"],
        "categories_de_donnees": [
            {
                "categorie": libelle,
                "donnees": sorted(e["donnees"]),
                "colonnes": sorted(e["colonnes"]),
                "sensibilite": e["sensibilite"],
            }
            for libelle, e in sorted(categories.items())
        ],
        "destinataires": [A_COMPLETER],
        "transferts_hors_ue": A_COMPLETER + " (oui / non, pays, garanties)",
        "durees_de_conservation": A_COMPLETER,
        "mesures_de_securite": [A_COMPLETER],
        "points_de_vigilance": vigilance,
        "sources_analysees": sorted(Path(f).name for f in resultats),
        "genere_par": "Datacteur — aide à la conformité, à faire valider par le responsable du traitement ou le DPO",
    }


def fusionner(existante: dict, nouvelle: dict) -> dict:
    """Met à jour les champs automatiques sans écraser ce qui a été complété à la main."""
    fusion = dict(existante)
    for champ in CHAMPS_AUTOMATIQUES:
        fusion[champ] = nouvelle[champ]
    for champ, valeur in nouvelle.items():
        fusion.setdefault(champ, valeur)
    return fusion


def _liste(valeurs) -> str:
    if isinstance(valeurs, list):
        return "\n".join(f"- {v}" for v in valeurs) if valeurs else "- (aucun)"
    return f"- {valeurs}"


def vers_markdown(fiche: dict) -> str:
    lignes = [
        f"# Fiche de registre : {fiche['traitement']}",
        "",
        f"*Créée le {fiche['creation']}, mise à jour le {fiche['mise_a_jour']}.*",
        "",
        "## Acteurs",
        f"- **Responsable du traitement** : {fiche['responsable_du_traitement']}",
        f"- **Délégué à la protection des données** : {fiche['delegue_a_la_protection_des_donnees']}",
        "",
        "## Finalités",
        _liste(fiche["finalites"]),
        "",
        "## Base légale",
        f"- {fiche['base_legale']['valeur']}",
        "",
        "## Personnes concernées",
        _liste(fiche["personnes_concernees"]),
        "",
        "## Catégories de données personnelles (détectées par Datacteur)",
        "",
        "| Catégorie | Données | Colonnes | Sensibilité |",
        "|---|---|---|---|",
    ]
    for c in fiche["categories_de_donnees"]:
        lignes.append(
            f"| {c['categorie']} | {', '.join(c['donnees'])} | {'<br>'.join(c['colonnes'])} | {c['sensibilite']} |"
        )
    lignes += [
        "",
        "## Destinataires",
        _liste(fiche["destinataires"]),
        "",
        "## Transferts hors Union européenne",
        _liste(fiche["transferts_hors_ue"]),
        "",
        "## Durées de conservation",
        _liste(fiche["durees_de_conservation"]),
        "",
        "## Mesures de sécurité",
        _liste(fiche["mesures_de_securite"]),
        "",
        "## Points de vigilance",
        _liste(fiche["points_de_vigilance"]),
        "",
        "## Sources analysées",
        _liste(fiche["sources_analysees"]),
        "",
    ]
    ia = fiche.get("suggestions_ia")
    if ia:
        lignes += [
            f"## Suggestions de l'IA ({ia.get('modele', '?')}) — {ia.get('statut', 'à valider')}",
            "",
            "*Propositions générées localement, à vérifier puis recopier dans les rubriques ci-dessus.*",
            "",
        ]
        if ia.get("alertes_minimisation"):
            lignes += ["**⚠️ Alertes de minimisation**", _liste(ia["alertes_minimisation"]), ""]
        if ia.get("finalites"):
            lignes.append("**Finalités et bases légales**")
            for f in ia["finalites"]:
                justification = f" — {f['justification']}" if f.get("justification") else ""
                lignes.append(f"- {f['finalite']} → *{f['base_legale']}*{justification}")
            lignes.append("")
        for cle, titre in (
            ("personnes_concernees", "Personnes concernées"),
            ("destinataires", "Destinataires"),
            ("durees_de_conservation", "Durées de conservation"),
            ("mesures_de_securite", "Mesures de sécurité"),
        ):
            if cle in ia:
                lignes += [f"**{titre}**", _liste(ia[cle]), ""]
    lignes += [
        "---",
        f"*{fiche['genere_par']}.*",
        "",
    ]
    return "\n".join(lignes)


def champs_a_completer(fiche: dict) -> list[str]:
    """Liste les champs qui contiennent encore « À COMPLÉTER »."""
    return [champ for champ, valeur in fiche.items() if A_COMPLETER in str(valeur)]


def preparer(fiche: dict, dossier: Path) -> tuple[dict, Path, Path]:
    """Fusionne la fiche avec une version existante éventuelle et renvoie les chemins de sortie."""
    dossier.mkdir(parents=True, exist_ok=True)
    base = slugify(fiche["traitement"])
    chemin_yaml, chemin_md = dossier / f"{base}.yaml", dossier / f"{base}.md"
    if chemin_yaml.exists():
        existante = yaml.safe_load(chemin_yaml.read_text(encoding="utf-8")) or {}
        fiche = fusionner(existante, fiche)
    return fiche, chemin_yaml, chemin_md


def ecrire(fiche: dict, chemin_yaml: Path, chemin_md: Path) -> None:
    chemin_yaml.write_text(yaml.safe_dump(fiche, allow_unicode=True, sort_keys=False), encoding="utf-8")
    chemin_md.write_text(vers_markdown(fiche), encoding="utf-8")


def enregistrer(fiche: dict, dossier: Path) -> tuple[Path, Path]:
    """Écrit la fiche en YAML et en Markdown, en fusionnant avec une fiche existante."""
    fiche, chemin_yaml, chemin_md = preparer(fiche, dossier)
    ecrire(fiche, chemin_yaml, chemin_md)
    return chemin_yaml, chemin_md
