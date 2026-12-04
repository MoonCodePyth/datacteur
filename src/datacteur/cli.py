"""Interface en ligne de commande de Datacteur."""

from __future__ import annotations

import json
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from datacteur import __version__
from datacteur.scanner import scan_file

app = typer.Typer(
    help="Datacteur : détecte les données personnelles dans vos données "
    "et prépare votre registre des traitements.",
    no_args_is_help=True,
)
console = Console()


@app.command()
def scan(
    path: Path = typer.Argument(..., exists=True, readable=True, help="Fichier CSV ou Parquet à analyser."),
    sample: int = typer.Option(1000, "--sample", "-n", help="Nombre de lignes analysées."),
    threshold: float = typer.Option(0.5, "--threshold", "-t", help="Part minimale de valeurs reconnues (0 à 1)."),
    text_threshold: float = typer.Option(
        0.05, "--text-threshold", help="Part minimale de lignes de texte libre contenant une donnée (0 à 1)."
    ),
    as_json: bool = typer.Option(False, "--json", help="Sortie au format JSON."),
) -> None:
    """Analyse un fichier et liste les colonnes contenant des données personnelles."""
    findings = scan_file(path, sample_size=sample, threshold=threshold, text_threshold=text_threshold)

    if as_json:
        typer.echo(json.dumps([f.to_dict() for f in findings], ensure_ascii=False, indent=2))
        raise typer.Exit(code=1 if findings else 0)

    if not findings:
        console.print(f"[green]Aucune donnée personnelle détectée dans {path.name}.[/green]")
        raise typer.Exit(code=0)

    table = Table(title=f"Données personnelles détectées dans {path.name}")
    table.add_column("Colonne", style="bold")
    table.add_column("Catégorie")
    table.add_column("Sensibilité")
    table.add_column("Taux", justify="right")
    table.add_column("Source")
    table.add_column("Exemple masqué")
    for f in findings:
        color = "red" if f.sensitivity == "élevée" else "yellow"
        rate = f"{f.match_ratio:.0%}" if f.source != "nom de colonne" else "-"
        table.add_row(f.column, f.label, f"[{color}]{f.sensitivity}[/{color}]", rate, f.source, f.example)
    console.print(table)
    console.print(
        "[dim]Aide à la conformité uniquement : la qualification finale "
        "revient au responsable du traitement ou au DPO.[/dim]"
    )
    # Code de sortie 1 : utile pour bloquer une CI si des données personnelles sont trouvées.
    raise typer.Exit(code=1)


@app.command()
def evaluer(
    path: Path = typer.Argument(..., exists=True, readable=True, help="Jeu annoté (CSV ou Parquet)."),
    text_column: str = typer.Option("unmasked_text", "--texte", help="Colonne de texte non masqué."),
    mask_column: str = typer.Option("privacy_mask", "--annotations", help="Colonne des annotations."),
    sample: int = typer.Option(5000, "--sample", "-n", help="Nombre de lignes évaluées."),
) -> None:
    """Mesure la précision et le rappel de Datacteur sur un jeu de données annoté."""
    from datacteur.evaluation import evaluate
    from datacteur.scanner import load_table

    df = load_table(path, sample)
    for column in (text_column, mask_column):
        if column not in df.columns:
            console.print(f"[red]Colonne introuvable : {column}. Colonnes disponibles : {list(df.columns)}[/red]")
            raise typer.Exit(code=2)

    report = evaluate(df, text_column, mask_column)

    table = Table(title=f"Évaluation sur {report.rows} lignes de {path.name}")
    table.add_column("Catégorie", style="bold")
    table.add_column("Trouvées justes", justify="right")
    table.add_column("Fausses alertes", justify="right")
    table.add_column("Ratées", justify="right")
    table.add_column("Précision", justify="right")
    table.add_column("Rappel", justify="right")
    table.add_column("F1", justify="right")
    for category, s in sorted(report.scores.items()):
        table.add_row(
            category,
            str(s.true_positives),
            str(s.false_positives),
            str(s.false_negatives),
            f"{s.precision:.0%}",
            f"{s.recall:.0%}",
            f"{s.f1:.0%}",
        )
    console.print(table)

    if report.uncovered_labels:
        top = ", ".join(f"{label} ({n})" for label, n in report.uncovered_labels.most_common(8))
        console.print(f"[yellow]Pas encore couvert par Datacteur :[/yellow] {top}")


@app.command()
def registre(
    paths: list[Path] = typer.Argument(..., exists=True, readable=True, help="Fichiers CSV ou Parquet du traitement."),
    nom: str = typer.Option(..., "--nom", help="Nom du traitement, ex. « Gestion des clients »."),
    sortie: Path = typer.Option(Path("registre"), "--sortie", "-o", help="Dossier des fiches."),
    responsable: str = typer.Option("À COMPLÉTER", "--responsable", help="Nom et coordonnées du responsable."),
    dpo: str = typer.Option("À COMPLÉTER", "--dpo", help="Coordonnées du DPO, le cas échéant."),
    sample: int = typer.Option(1000, "--sample", "-n", help="Nombre de lignes analysées par fichier."),
    ia: bool = typer.Option(False, "--ia", help="Demande des suggestions à un LLM local (Ollama)."),
    modele: str = typer.Option("mistral-nemo", "--modele", help="Modèle Ollama à utiliser."),
    hote: str = typer.Option("http://localhost:11434", "--hote", help="Adresse du serveur Ollama."),
) -> None:
    """Génère ou met à jour la fiche de registre (article 30 du RGPD) d'un traitement."""
    from datacteur.registre import champs_a_completer, construire_fiche, ecrire, preparer

    resultats = {str(p): scan_file(p, sample_size=sample) for p in paths}
    fiche = construire_fiche(nom, resultats, responsable=responsable, dpo=dpo)
    fiche, chemin_yaml, chemin_md = preparer(fiche, sortie)

    if ia:
        from datacteur.ia import ErreurIA, suggerer

        with console.status(f"Le modèle « {modele} » réfléchit (aucune donnée personnelle ne lui est envoyée)…"):
            try:
                fiche["suggestions_ia"] = suggerer(fiche, modele=modele, hote=hote)
            except ErreurIA as err:
                console.print(f"[red]Suggestions IA impossibles :[/red] {err}")

    ecrire(fiche, chemin_yaml, chemin_md)

    nb = sum(len(c["colonnes"]) for c in fiche["categories_de_donnees"])
    console.print(f"[green]Fiche « {nom} » enregistrée[/green] : {chemin_yaml} et {chemin_md}")
    console.print(f"{nb} colonne(s) contenant des données personnelles documentée(s).")

    import yaml

    a_completer = champs_a_completer(yaml.safe_load(chemin_yaml.read_text(encoding="utf-8")))
    if a_completer:
        console.print(f"[yellow]Encore à compléter dans {chemin_yaml.name} :[/yellow] {', '.join(a_completer)}")
    if fiche.get("suggestions_ia"):
        console.print(f"[cyan]Suggestions de l'IA ajoutées en fin de fiche : à valider dans {chemin_md.name}.[/cyan]")


@app.command()
def exporter(
    dossier: Path = typer.Argument(Path("registre"), exists=True, file_okay=False, help="Dossier des fiches YAML."),
    sortie: Path = typer.Option(Path("registre.xlsx"), "--sortie", "-o", help="Fichier Excel à créer."),
) -> None:
    """Exporte toutes les fiches du registre dans un classeur Excel."""
    from datacteur.export_excel import exporter as exporter_excel

    try:
        nb = exporter_excel(dossier, sortie)
    except ValueError as err:
        console.print(f"[red]{err}[/red]")
        raise typer.Exit(code=2)
    console.print(f"[green]{nb} traitement(s) exporté(s) dans {sortie}[/green] (cases « À COMPLÉTER » en orange).")


@app.command()
def version() -> None:
    """Affiche la version de Datacteur."""
    typer.echo(f"datacteur {__version__}")


if __name__ == "__main__":
    app()
