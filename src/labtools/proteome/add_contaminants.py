from __future__ import annotations

from importlib import resources
from pathlib import Path


def _default_contaminants_resource() -> resources.abc.Traversable:
    return resources.files("labtools.data").joinpath("0602_Universal_Contaminants.fasta")


def add_contaminants(input_file: str | Path, contaminants_file: str | Path | None = None) -> Path:
    input_path = Path(input_file)
    output_path = input_path.with_name(f"{input_path.stem}_wCont.fasta")

    input_data = input_path.read_text(encoding="utf-8")
    contaminants_source = Path(contaminants_file) if contaminants_file is not None else _default_contaminants_resource()
    contaminants_data = contaminants_source.read_text(encoding="utf-8")

    with output_path.open("w", encoding="utf-8") as outfile:
        outfile.write(input_data)
        if not input_data.endswith("\n"):
            outfile.write("\n")
        outfile.write(contaminants_data)

    return output_path
