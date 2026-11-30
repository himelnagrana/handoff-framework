from __future__ import annotations

import re


def segment(document):
    """Split a document into numbered paragraphs. Blank lines separate paragraphs."""
    raw = [p.strip() for p in re.split(r"\n\s*\n", document or "")]
    paragraphs = [p for p in raw if p]
    return [{"id": "P%d" % (i + 1), "text": text} for i, text in enumerate(paragraphs)]
