from __future__ import annotations

from agents.common import run_llm_step

AGENT_ID = "orchestrator"
ROLES = ("structure", "evidence")


def extract_constraints(llm, trace, run_id, document, focus, system_prompt, defaults):
    """Translate the focus prompt into per-role constraints. Falls back to config defaults if the output is unusable."""
    user = "Focus prompt: %s\n\nDocument:\n%s" % (focus or "(none)", document)
    res = run_llm_step(
        AGENT_ID, llm, trace, run_id, system_prompt, user, list(ROLES),
        input_summary="%d chars, focus set: %s" % (len(document), bool(focus)),
        decision_reason="decompose task into per-role constraints",
    )
    usable = res["status"] == "ok" and all(
        isinstance(res["data"].get(role), list) and res["data"].get(role) for role in ROLES
    )
    if not usable:
        trace.log(AGENT_ID, "fallback", "", "default constraints from config", 0, 0,
                  run_id, "orchestrator output unusable", "fallback")
        constraints = {role: list(defaults[role]) for role in ROLES}
        return constraints, res["tokens"], res["latency_ms"], "fallback"
    constraints = {role: [str(item) for item in res["data"][role]] for role in ROLES}
    return constraints, res["tokens"], res["latency_ms"], "model"
