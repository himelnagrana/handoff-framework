from __future__ import annotations

import json

from agents.common import reject, run_llm_step
from core.handoff import receiver_check
from tools.text_segmenter import segment

AGENT_ID = "structure_agent"
REQUIRED = ["thesis", "key_claims", "outline", "confidence"]


def build_user(payload, paragraphs):
    lines = ["Focus prompt: " + (payload["focus_prompt"] or "(none)"), "Constraints:"]
    lines += ["- " + rule for rule in payload["constraints"]]
    if payload.get("verifier_feedback"):
        lines.append("Fix these problems from the previous attempt:")
        lines += ["- " + msg for msg in payload["verifier_feedback"]]
    lines.append("Return JSON with this shape: " + json.dumps(payload["expected_output_format"]))
    lines.append("Document paragraphs:")
    lines += ["[%s] %s" % (p["id"], p["text"]) for p in paragraphs]
    return "\n".join(lines)


def run(payload, llm, trace, parent_id, system_prompt):
    reason = receiver_check(payload)
    if reason:
        return reject(AGENT_ID, trace, parent_id, reason)
    paragraphs = segment(payload["document_content"])
    return run_llm_step(
        AGENT_ID, llm, trace, parent_id, system_prompt, build_user(payload, paragraphs), REQUIRED,
        input_summary="handoff %s, %d paragraphs" % (payload["task_id"], len(paragraphs)),
        decision_reason="routed by orchestrator: structure role",
    )
