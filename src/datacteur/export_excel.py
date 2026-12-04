"""Export du registre des traitements au format Excel (.xlsx).

Le classeur réunit toutes les fiches YAML d'un dossier :
- « Registre » : une ligne par traitement, avec les rubriques de l'article 30 ;
- « Données » : une ligne par catégorie de données et par traitement ;
- « Vigilance » : points de vigilance et alertes de minimisation ;
- « Suggestions IA » : propositions du modèle local, à valider.

Les cellules encore « À COMPLÉTER » sont surlignées en orange.
"""

from __future__ import annotations

from pathlib import Path

import yaml
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from datacteur.registre import A_COMPLETER

ENTETE_FOND = PatternFill("solid", fgColor="1F3864")
ENTETE_POLICE = Font(bold=True, color="FFFFFF")
A_COMPLETER_FOND = PatternFill("solid", fgColor="FCE4D6")
SENSIBLE_FOND = PatternFill("solid", fgColor="F8CBAD")
RETOUR_LIGNE = Alignment(wrap_text=True, vertical="top")


def _texte(valeur) -> str:
    if isinstance(valeur, dict):
        return str(valeur.get("valeur", ""))
    if isinstance(valeur, list):
        return "\n".join(f"• {_texte(v)}" for v in valeur)
    return "" if valeur is None else str(valeur)


def charger_fiches(dossier: Path) -> list[dict]:
    fiches = []
    for chemin in sorted(dossier.glob("*.yaml")):
        fiche = yaml.safe_load(chemin.read_text(encoding="utf-8"))
        if isinstance(fiche, dict) and "traitement" in fiche:
            fiches.append(fiche)
    return fiches


def _feuille(classeur: Workbook, titre: str, colonnes: list[tuple[str, int]], lignes: list[list]) -> None:
    ws = classeur.create_sheet(titre)
    for i, (nom, largeur) in enumerate(colonnes, start=1):
        cellule = ws.cell(row=1, column=i, value=nom)
        cellule.fill, cellule.font, cellule.alignment = ENTETE_FOND, ENTETE_POLICE, RETOUR_LIGNE
        ws.column_dimensions[get_column_letter(i)].width = largeur
    for r, ligne in enumerate(lignes, start=2):
        for c, valeur in enumerate(ligne, start=1):
            cellule = ws.cell(row=r, column=c, value=valeur)
            cellule.alignment = RETOUR_LIGNE
            if isinstance(valeur, str) and A_COMPLETER in valeur:
                cellule.fill = A_COMPLETER_FOND
            if valeur == "élevée":
                cellule.fill = SENSIBLE_FOND
    ws.freeze_panes = "B2"
    # Impression : paysage, toutes les colonnes sur la largeur d'une page.
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    if lignes:
        ws.auto_filter.ref = ws.dimensions


def exporter(dossier: Path, sortie: Path) -> int:
    """Écrit le classeur et renvoie le nombre de traitements exportés."""
    fiches = charger_fiches(dossier)
    if not fiches:
        raise ValueError(f"Aucune fiche YAML trouvée dans {dossier}")

    classeur = Workbook()
    classeur.remove(classeur.active)

    _feuille(
        classeur,
        "Registre",
        [
            ("Traitement", 28), ("Mise à jour", 12), ("Responsable", 28), ("DPO", 22),
            ("Finalités", 40), ("Base légale", 18), ("Personnes concernées", 24),
            ("Catégories de données", 40), ("Destinataires", 28), ("Transferts hors UE", 22),
            ("Durées de conservation", 32), ("Mesures de sécurité", 36), ("Sources", 22),
        ],
        [
            [
                f["traitement"],
                f.get("mise_a_jour"),
                _texte(f.get("responsable_du_traitement")),
                _texte(f.get("delegue_a_la_protection_des_donnees")),
                _texte(f.get("finalites")),
                _texte(f.get("base_legale")),
                _texte(f.get("personnes_concernees")),
                _texte([c["categorie"] for c in f.get("categories_de_donnees", [])]),
                _texte(f.get("destinataires")),
                _texte(f.get("transferts_hors_ue")),
                _texte(f.get("durees_de_conservation")),
                _texte(f.get("mesures_de_securite")),
                _texte(f.get("sources_analysees")),
            ]
            for f in fiches
        ],
    )

    _feuille(
        classeur,
        "Données",
        [("Traitement", 28), ("Catégorie", 36), ("Données", 36), ("Colonnes", 40), ("Sensibilité", 12)],
        [
            [f["traitement"], c["categorie"], _texte(c["donnees"]), _texte(c["colonnes"]), c["sensibilite"]]
            for f in fiches
            for c in f.get("categories_de_donnees", [])
        ],
    )

    vigilance = [[f["traitement"], "Datacteur", v] for f in fiches for v in f.get("points_de_vigilance", [])]
    vigilance += [
        [f["traitement"], "IA (à valider)", v]
        for f in fiches
        for v in (f.get("suggestions_ia") or {}).get("alertes_minimisation", [])
    ]
    _feuille(classeur, "Vigilance", [("Traitement", 28), ("Source", 16), ("Point de vigilance", 90)], vigilance)

    suggestions = []
    for f in fiches:
        ia = f.get("suggestions_ia") or {}
        for item in ia.get("finalites", []):
            if isinstance(item, dict):
                suggestions.append(
                    [f["traitement"], ia.get("modele"), "Finalité", item.get("finalite"),
                     item.get("base_legale"), item.get("justification")]
                )
        for cle, libelle in (
            ("personnes_concernees", "Personnes concernées"),
            ("destinataires", "Destinataires"),
            ("durees_de_conservation", "Durées de conservation"),
            ("mesures_de_securite", "Mesures de sécurité"),
        ):
            if ia.get(cle):
                suggestions.append([f["traitement"], ia.get("modele"), libelle, _texte(ia[cle]), "", ""])
    _feuille(
        classeur,
        "Suggestions IA",
        [("Traitement", 28), ("Modèle", 14), ("Rubrique", 22), ("Proposition", 60), ("Base légale", 18),
         ("Justification", 50)],
        suggestions,
    )

    sortie.parent.mkdir(parents=True, exist_ok=True)
    classeur.save(sortie)
    return len(fiches)
