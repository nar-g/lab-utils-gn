from __future__ import annotations

from pathlib import Path


def count_fasta_entries(file_name: str | Path) -> int:
    file_path = Path(file_name)
    content = file_path.read_text(encoding="utf-8")
    return content.count(">")
