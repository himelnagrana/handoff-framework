from __future__ import annotations

from core.llm import LLMError
from core.validator import ValidationError, extract_json_object, missing_fields


def run_llm_step(agent_id, llm, trace, parent_id, system, user, required, input_summary, decision_reason):
    """One model call with output validation at the boundary. Every outcome is traced."""
    try:
        res = llm.complete(system, user)
    except LLMError as exc:
        trace.log(agent_id, "llm_call", input_summary, str(exc), 0, 0, parent_id, decision_reason, "error")
        return {"status": "error", "reason": str(exc), "tokens": 0, "latency_ms": 0}

    tokens = res.prompt_tokens + res.completion_tokens
    try:
        data = extract_json_object(res.text)
        missing = missing_fields(data, required)
        if missing:
            raise ValidationError("missing keys: " + ", ".join(missing))
    except ValidationError as exc:
        trace.log(agent_id, "llm_call", input_summary, "invalid output: %s" % exc,
                  tokens, res.latency_ms, parent_id, decision_reason, "invalid_output")
        return {"status": "invalid_output", "reason": str(exc), "tokens": tokens, "latency_ms": res.latency_ms}

    trace.log(agent_id, "llm_call", input_summary, "ok, keys: " + ", ".join(required),
              tokens, res.latency_ms, parent_id, decision_reason, "success")
    return {"status": "ok", "data": data, "tokens": tokens, "latency_ms": res.latency_ms}


def reject(agent_id, trace, parent_id, reason):
    """Receiver-side rejection. No model call is made and no retry is requested for an input problem."""
    trace.log(agent_id, "handoff", "", reason, 0, 0, parent_id, "receiver check failed", "rejected")
    return {"status": "rejected", "reason": reason, "tokens": 0, "latency_ms": 0}
