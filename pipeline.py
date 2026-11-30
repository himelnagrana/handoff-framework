from __future__ import annotations

import json
import os
import time

from agents import evidence_agent, orchestrator, structure_agent, verifier
from core.handoff import build_handoff_payload
from core.parallel import run_parallel
from core.retry import RetryGate
from core.state import WorkflowState
from tools.text_segmenter import segment

ROOT = os.path.dirname(os.path.abspath(__file__))
DOMAIN = os.path.join(ROOT, "domains", "document_brief")
STATE_KEYS = {"structure": "structure_findings", "evidence": "evidence_findings"}
PROMPT_NAMES = ("orchestrator", "structure", "evidence", "verifier", "baseline")


def load_domain():
    with open(os.path.join(DOMAIN, "config.json")) as f:
        cfg = json.load(f)
    with open(os.path.join(DOMAIN, "schemas.json")) as f:
        schemas = json.load(f)
    prompts = {}
    for name in PROMPT_NAMES:
        with open(os.path.join(DOMAIN, "prompts", name + ".txt")) as f:
            prompts[name] = f.read().strip()
    return cfg, schemas, prompts


def run_pipeline(document, focus, llm, trace, run_id, cfg, schemas, prompts):
    started = time.time()
    state = WorkflowState(focus_prompt=focus)
    paragraph_count = len(segment(document))

    constraints, _tokens, _latency, source = orchestrator.extract_constraints(
        llm, trace, run_id, document, focus, prompts["orchestrator"], cfg["default_constraints"])

    attempts = {"structure": 0, "evidence": 0}
    workers = {"structure": structure_agent.run, "evidence": evidence_agent.run}

    def call(role, feedback=None):
        attempts[role] += 1
        payload = build_handoff_payload(
            task_id="%s-%s-%d" % (run_id, role, attempts[role]),
            role=role, document=document, focus_prompt=focus,
            constraints=constraints[role], output_format=schemas[role],
            budget=cfg["context_budget"][role])
        if feedback:
            payload["verifier_feedback"] = feedback
        return workers[role](payload, llm, trace, run_id, prompts[role])

    def dispatch(roles, feedback=None):
        feedback = feedback or {}
        outs = run_parallel([(lambda r=r: call(r, feedback.get(r))) for r in roles])
        for role, res in zip(roles, outs):
            if res["status"] == "ok":
                state.write(STATE_KEYS[role], res["data"], role + "_agent")
        return dict(zip(roles, outs))

    results = dispatch(["structure", "evidence"])
    gate = RetryGate(cfg["max_retry_cycles"])
    status, problems, corrected = None, [], None

    while True:
        if any(res["status"] == "rejected" for res in results.values()):
            status = "rejected"
            break
        passed, problems, corrected = verifier.check(results, paragraph_count, document)
        decision = gate.decide(passed)
        if decision == "pass":
            status = "verified"
            break
        if decision == "escalate":
            status = "partial_needs_human_review"
            break
        roles = sorted(set(role for role, _ in problems))
        feedback = {r: [msg for role, msg in problems if role == r] for r in roles}
        results.update(dispatch(roles, feedback))

    brief = {"status": status, "retry_cycles": gate.cycles, "constraint_source": source}
    if status == "verified":
        summary = verifier.summarise(llm, trace, run_id, prompts["verifier"], focus, corrected)
        brief.update(corrected)
        brief["summary"] = summary["data"]["summary"] if summary["status"] == "ok" else None
        state.write("verdict", status, "verifier_agent")
    elif status == "rejected":
        brief["reason"] = [res["reason"] for res in results.values() if res["status"] == "rejected"]
        state.write("verdict", status, "verifier_agent")
    else:
        brief["open_problems"] = [{"role": r, "message": m} for r, m in problems]
        brief["partial"] = {r: results[r].get("data") for r in results}
        state.write("verdict", status, "verifier_agent")

    events = trace.events
    llm_events = [e for e in events if e["step_type"] == "llm_call"]
    return {
        "brief": brief,
        "status": status,
        "retry_cycles": gate.cycles,
        "constraint_source": source,
        "llm_calls": len(llm_events),
        "tokens_total": sum(e["tokens_used"] for e in events),
        "wall_ms": int((time.time() - started) * 1000),
        "steps": [{k: e[k] for k in ("agent_id", "step_type", "status", "tokens_used", "latency_ms")}
                  for e in events],
    }
