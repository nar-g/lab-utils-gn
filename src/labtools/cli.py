from __future__ import annotations

from pathlib import Path

import typer

from labtools.formats.fasta_counter import count_fasta_entries
from labtools.formats.fasta_to_tsv import fasta_to_tsv
from labtools.images.microscopy_publish import run_publish
from labtools.proteome.add_contaminants import add_contaminants
from labtools.proteome.contaminants_reducer import filter_fasta


app = typer.Typer(add_completion=False, help="Lab utilities for FASTA files, contaminants, and microscopy images.")
formats_app = typer.Typer(help="FASTA and tabular format utilities.")
proteome_app = typer.Typer(help="Proteome and contaminant FASTA utilities.")
images_app = typer.Typer(help="Microscopy image utilities.")

app.add_typer(formats_app, name="formats")
app.add_typer(proteome_app, name="proteome")
app.add_typer(images_app, name="images")


@formats_app.command("to-tsv")
def formats_to_tsv(input_file: Path, output_file: Path | None = typer.Option(None, "--output-file", "-o")) -> None:
    output_path = fasta_to_tsv(input_file, output_file)
    typer.echo(str(output_path))


@formats_app.command("count")
def formats_count(input_file: Path) -> None:
    typer.echo(str(count_fasta_entries(input_file)))


@proteome_app.command("add-contaminants")
def proteome_add_contaminants(
    input_file: Path,
    contaminants_file: Path | None = typer.Option(None, "--contaminants-file", "-c"),
) -> None:
    output_path = add_contaminants(input_file, contaminants_file)
    typer.echo(str(output_path))


@proteome_app.command("reduce-contaminants")
def proteome_reduce_contaminants(
    input_file: Path,
    output_file: Path = typer.Option(Path("filtered_contaminants.fasta"), "--output-file", "-o"),
) -> None:
    output_path = filter_fasta(input_file, output_file)
    typer.echo(str(output_path))


@images_app.command("microscopy-publish")
def images_microscopy_publish(
    input_dir: Path,
    output_dir: Path | None = typer.Argument(None),
    target_width_cm: float = typer.Option(8.0, "--target-width-cm"),
    target_height_cm: float | None = typer.Option(None, "--target-height-cm"),
    bar_length_um: float | None = typer.Option(None, "--bar-length-um"),
    bar_lengths_json: Path | None = typer.Option(None, "--bar-lengths-json"),
    bar_color: str = typer.Option("white", "--bar-color"),
    bar_thickness_ratio: float = typer.Option(0.015, "--bar-thickness-ratio"),
    margin_ratio: float = typer.Option(0.04, "--margin-ratio"),
    fallback_pixel_size_um: float | None = typer.Option(None, "--fallback-pixel-size-um"),
    recursive: bool = typer.Option(False, "--recursive"),
    config: Path | None = typer.Option(None, "--config"),
    print_config_template: bool = typer.Option(False, "--print-config-template"),
    dry_run: bool = typer.Option(False, "--dry-run"),
) -> None:
    run_publish(
        input_dir=input_dir,
        output_dir=output_dir,
        target_width_cm=target_width_cm,
        target_height_cm=target_height_cm,
        bar_length_um=bar_length_um,
        bar_lengths_json=bar_lengths_json,
        bar_color=bar_color,
        bar_thickness_ratio=bar_thickness_ratio,
        margin_ratio=margin_ratio,
        fallback_pixel_size_um=fallback_pixel_size_um,
        recursive=recursive,
        config=config,
        print_config_template=print_config_template,
        dry_run=dry_run,
    )


def main() -> None:
    app()
