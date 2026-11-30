from __future__ import annotations

import time

from agents.common import run_llm_step

BASELINE_KEYS = ["thesis", "key_claims", "outline", "evidence_findings", "summary"]


def run_baseline(document, focus, llm, trace, run_id, system_prompt):
    """Single-agent control: one prompt, one call, same output keys as the pipeline brief."""
    started = time.time()
    user = "Focus prompt: %s\n\nDocument:\n%s" % (focus or "(none)", document)
    res = run_llm_step(
        "baseline_agent", llm, trace, run_id, system_prompt, user, BASELINE_KEYS,
        input_summary="%d chars, single prompt" % len(document),
        decision_reason="single-agent baseline",
    )
    res["wall_ms"] = int((time.time() - started) * 1000)
    return res
