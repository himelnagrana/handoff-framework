from __future__ import annotations

import json
import re

from agents.common import run_llm_step
from tools.claim_matcher import sentences

BANNED_WORDS = ["generally", "in some cases"]
WORD = re.compile(r"[a-z0-9]+")
STOP = set("the and for with that this from have will were what when which into their there about would could should".split())


def content_words(text):
    return [w for w in WORD.findall(text.lower()) if len(w) > 3 and w not in STOP]


def is_supported(claim, document):
    """A claim is supported when at least 60% of its content words appear in the document."""
    words = set(content_words(claim))
    if not words:
        return False
    doc_words = set(WORD.findall(document.lower()))
    hits = len([w for w in words if w in doc_words])
    return hits / float(len(words)) >= 0.6


def _valid_confidence(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return False
    return 0.5 < number <= 1.0


def check(results, paragraph_count, document):
    """Deterministic checklist. Returns (passed, problems, corrected). problems is a list of (role, message)."""
    problems = []
    for role in ("structure", "evidence"):
        res = results.get(role)
        if res is None or res["status"] != "ok":
            status = res["status"] if res else "missing"
            reason = res.get("reason", "") if res else ""
            problems.append((role, "worker status %s %s" % (status, reason)))
    if problems:
        return False, problems, None

    s = results["structure"]["data"]
    e = results["evidence"]["data"]

    thesis = str(s.get("thesis", "")).strip()
    if not thesis or len(sentences(thesis)) != 1 or len(thesis) > 300:
        problems.append(("structure", "thesis must be one sentence of at most 300 characters"))

    claims = s.get("key_claims")
    if not isinstance(claims, list) or not 1 <= len(claims) <= 5:
        problems.append(("structure", "key_claims must hold between 1 and 5 claims"))
        claims = claims if isinstance(claims, list) else []

    kept, moved = [], []
    for claim in claims[:5]:
        text = str(claim).strip()
        if is_supported(text, document):
            kept.append(text)
        else:
            moved.append({"claim": text, "issue": "no supporting text in document",
                          "paragraph": None, "moved_by": "verifier"})

    for role, data in (("structure", s), ("evidence", e)):
        if not _valid_confidence(data.get("confidence")):
            problems.append((role, "confidence must be a number above 0.5"))

    findings = e.get("findings")
    if not isinstance(findings, list):
        problems.append(("evidence", "findings must be a list"))
        findings = []
    for f in findings:
        if not isinstance(f, dict) or not str(f.get("claim", "")).strip():
            problems.append(("evidence", "every finding must name the claim it challenges"))
            break
    for f in findings:
        issue = str(f.get("issue", "")).lower() if isinstance(f, dict) else ""
        if any(word in issue for word in BANNED_WORDS):
            problems.append(("evidence", "finding uses vague wording in its issue text"))
            break

    if not findings:
        try:
            scanned = int(e.get("scanned_paragraphs"))
        except (TypeError, ValueError):
            scanned = -1
        if scanned != paragraph_count:
            problems.append(("evidence", "no findings, but the scan does not cover every paragraph"))

    corrected = {
        "thesis": thesis,
        "key_claims": kept,
        "outline": s.get("outline", []),
        "evidence_findings": [f for f in findings if isinstance(f, dict)] + moved,
    }
    return (not problems), problems, corrected


def summarise(llm, trace, run_id, system_prompt, focus, verified):
    body = {
        "thesis": verified["thesis"],
        "key_claims": verified["key_claims"],
        "evidence_findings": verified["evidence_findings"],
    }
    user = "Focus prompt: %s\n\nVerified findings (JSON):\n%s" % (focus or "(none)", json.dumps(body, indent=1))
    return run_llm_step(
        "verifier_agent", llm, trace, run_id, system_prompt, user, ["summary"],
        input_summary="verified brief: %d claims, %d findings" % (
            len(verified["key_claims"]), len(verified["evidence_findings"])),
        decision_reason="all checks passed, write final summary",
    )
