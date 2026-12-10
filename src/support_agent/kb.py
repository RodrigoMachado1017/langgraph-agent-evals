"""Knowledge base loader: every `##` section of a Markdown file becomes one chunk.

A chunk id looks like `variaveis-de-ambiente#variaveis-secretas` and is what the
agent cites in its answers, so ids must be stable and human readable.
"""

from __future__ import annotations

import os
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

DEFAULT_KB_DIR = Path(__file__).resolve().parents[2] / "kb" / "nimbus"


@dataclass(frozen=True)
class Chunk:
    id: str
    doc_title: str
    section: str
    text: str


def slugify(value: str) -> str:
    ascii_text = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")


def parse_markdown(stem: str, markdown: str) -> list[Chunk]:
    doc_title = stem
    chunks: list[Chunk] = []
    section: str | None = None
    lines: list[str] = []

    def flush() -> None:
        if section is not None and "".join(lines).strip():
            chunks.append(
                Chunk(
                    id=f"{stem}#{slugify(section)}",
                    doc_title=doc_title,
                    section=section,
                    text="\n".join(lines).strip(),
                )
            )

    for line in markdown.splitlines():
        if line.startswith("# "):
            doc_title = line[2:].strip()
        elif line.startswith("## "):
            flush()
            section, lines = line[3:].strip(), []
        elif section is not None:
            lines.append(line)
    flush()
    return chunks


def load_kb(kb_dir: str | Path | None = None) -> list[Chunk]:
    directory = Path(kb_dir or os.environ.get("KB_DIR") or DEFAULT_KB_DIR)
    chunks: list[Chunk] = []
    for path in sorted(directory.glob("*.md")):
        chunks.extend(parse_markdown(path.stem, path.read_text(encoding="utf-8")))
    if not chunks:
        raise FileNotFoundError(f"no knowledge base sections found in {directory}")
    ids = [chunk.id for chunk in chunks]
    duplicated = {i for i in ids if ids.count(i) > 1}
    if duplicated:
        raise ValueError(f"duplicated chunk ids: {sorted(duplicated)}")
    return chunks
