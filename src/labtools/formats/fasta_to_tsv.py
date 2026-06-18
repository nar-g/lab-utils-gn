from __future__ import annotations

from pathlib import Path


def fasta_to_tsv(input_file: str | Path, output_file: str | Path | None = None) -> Path:
    input_path = Path(input_file)
    output_path = Path(output_file) if output_file is not None else input_path.with_suffix(".tsv")

    headers: list[list[str]] = []
    sequences: list[str] = []
    current_sequence: list[str] = []

    with input_path.open("r", encoding="utf-8") as fasta:
        for line in fasta:
            line = line.strip()
            if not line:
                continue
            if line.startswith(">"):
                if current_sequence:
                    sequences.append("".join(current_sequence))
                    current_sequence = []
                headers.append(line[1:].split("|"))
            else:
                current_sequence.append(line)

    if current_sequence:
        sequences.append("".join(current_sequence))

    if not headers:
        output_path.write_text("", encoding="utf-8")
        return output_path

    max_columns = max(len(header) for header in headers)

    with output_path.open("w", encoding="utf-8", newline="") as tsv:
        column_names = [f"col{i + 1}" for i in range(max_columns + 1)]
        tsv.write("\t".join(column_names) + "\n")

        for header, sequence in zip(headers, sequences):
            row = header + [sequence]
            row += [""] * (max_columns + 1 - len(row))
            tsv.write("\t".join(row) + "\n")

    return output_path
