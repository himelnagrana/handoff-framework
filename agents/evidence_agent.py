from __future__ import annotations

import json

from agents.common import reject, run_llm_step
from core.handoff import receiver_check
from tools.claim_matcher import find_candidates
from tools.text_segmenter import segment

AGENT_ID = "evidence_agent"
REQUIRED = ["findings", "confidence"]


def build_user(payload, paragraphs, candidates):
    lines = ["Focus prompt: " + (payload["focus_prompt"] or "(none)"), "Constraints:"]
    lines += ["- " + rule for rule in payload["constraints"]]
    if payload.get("verifier_feedback"):
        lines.append("Fix these problems from the previous attempt:")
        lines += ["- " + msg for msg in payload["verifier_feedback"]]
    lines.append("Return JSON with this shape: " + json.dumps(payload["expected_output_format"]))
    lines.append("Candidates flagged by the claim matcher (it can miss things, so read every paragraph):")
    if candidates:
        for c in candidates:
            lines.append('- [%s] "%s" (flags: %s; citation: %s)' % (
                c["paragraph"], c["sentence"], ", ".join(c["flags"]),
                "yes" if c["citation_present"] else "no"))
    else:
        lines.append("- none flagged")
    lines.append("Document paragraphs:")
    lines += ["[%s] %s" % (p["id"], p["text"]) for p in paragraphs]
    return "\n".join(lines)


def run(payload, llm, trace, parent_id, system_prompt):
    reason = receiver_check(payload)
    if reason:
        return reject(AGENT_ID, trace, parent_id, reason)
    paragraphs = segment(payload["document_content"])
    candidates = find_candidates(paragraphs)
    res = run_llm_step(
        AGENT_ID, llm, trace, parent_id, system_prompt,
        build_user(payload, paragraphs, candidates), REQUIRED,
        input_summary="handoff %s, %d paragraphs, %d candidates" % (
            payload["task_id"], len(paragraphs), len(candidates)),
        decision_reason="routed by orchestrator: evidence role",
    )
    if res["status"] == "ok":
        # The scan count comes from the segmenter, not from the model's own count.
        res["data"]["scanned_paragraphs"] = len(paragraphs)
    return res
