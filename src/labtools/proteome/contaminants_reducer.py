from __future__ import annotations

from pathlib import Path


def filter_fasta(input_file: str | Path, output_file: str | Path, keep_species: list[str] | None = None) -> Path:
    input_path = Path(input_file)
    output_path = Path(output_file)
    species = keep_species or ["Homo sapiens", "Ovis aries", "Sus scrofa"]

    with input_path.open("r", encoding="utf-8") as infile, output_path.open("w", encoding="utf-8") as outfile:
        write_entry = False
        for line in infile:
            if line.startswith(">"):
                write_entry = any(item in line for item in species)
            if write_entry:
                outfile.write(line)

    return output_path
