from __future__ import annotations

import re

NUMBER = re.compile(r"\d+(?:[.,]\d+)?\s?(?:%|percent|x\b|million|billion|k\b)|\$\s?\d[\d,.]*", re.I)
SUPERLATIVE = re.compile(r"\b(best|fastest|only|leading|never|always|first|biggest|most|sane)\b", re.I)
WEASEL = re.compile(
    r"\b(generally|in some cases|many people|experts say|studies show|some say|widely|well known|everyone|nobody)\b",
    re.I,
)
CITATION = re.compile(r"\[\d+\]|https?://|according to|\bsource:", re.I)
SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


def sentences(text):
    return [s.strip() for s in SENTENCE_END.split(text or "") if s.strip()]


def find_candidates(paragraphs):
    """Flag sentences with numbers, superlatives or weasel phrases. Each candidate notes whether a citation appears."""
    found = []
    for para in paragraphs:
        for sentence in sentences(para["text"]):
            flags = []
            if NUMBER.search(sentence):
                flags.append("number")
            if SUPERLATIVE.search(sentence):
                flags.append("superlative")
            if WEASEL.search(sentence):
                flags.append("weasel")
            if not flags:
                continue
            found.append({
                "paragraph": para["id"],
                "sentence": sentence,
                "flags": flags,
                "citation_present": bool(CITATION.search(sentence)),
            })
    return found
