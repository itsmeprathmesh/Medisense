"""Small, local, source-attributed retrieval index; no live search or fabricated citations."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

KNOWLEDGE_PATH = Path(__file__).resolve().parents[1] / "knowledge" / "sources.json"


def load_sources() -> list[dict[str, Any]]:
    with KNOWLEDGE_PATH.open(encoding="utf-8") as source_file:
        return json.load(source_file)


def retrieve(query: str, *, limit: int = 3) -> list[dict[str, Any]]:
    """Return only local documents with lexical overlap; require at least two terms."""
    terms = set(re.findall(r"[a-z]{3,}", query.casefold()))
    if not terms:
        return []
    ranked: list[tuple[int, dict[str, Any]]] = []
    for document in load_sources():
        searchable = " ".join((document["title"], document["content"], *document["keywords"])).casefold()
        score = sum(1 for term in terms if term in searchable)
        if score >= 2:
            ranked.append((score, document))
    ranked.sort(key=lambda row: (-row[0], row[1]["id"]))
    return [document for _, document in ranked[:limit]]
