from __future__ import annotations

import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from baseline import run_baseline  # noqa: E402
from core.llm import OllamaClient  # noqa: E402
from core.trace import TraceLogger  # noqa: E402
from pipeline import load_domain, run_pipeline  # noqa: E402


def planted_hits(findings, planted):
    blob = json.dumps(findings or []).lower()
    return len([k for k in planted if k.lower() in blob])


def pipeline_findings(brief):
    if brief.get("status") == "verified":
        return brief.get("evidence_findings") or []
    partial = brief.get("partial") or {}
    evidence = partial.get("evidence") or {}
    return evidence.get("findings") or []


def baseline_findings(res):
    if res["status"] != "ok":
        return []
    return res["data"].get("evidence_findings") or []


def main():
    cfg, schemas, prompts = load_domain()
    with open(os.path.join(ROOT, "eval", "ground_truth.json")) as f:
        truth = json.load(f)

    stamp = time.strftime("%Y%m%d-%H%M%S")
    out_dir = os.path.join(ROOT, "runs", "eval-" + stamp)
    os.makedirs(out_dir)
    llm = OllamaClient(cfg["model"], cfg["ollama_host"], cfg["num_ctx"])
    focus = cfg["default_focus"]

    report = []
    for name, info in sorted(truth.items()):
        with open(os.path.join(ROOT, "input", name)) as f:
            doc = f.read()
        planted = info.get("planted", [])
        slug = name.replace(".", "-")

        run_id = "%s-%s-pipeline" % (stamp, slug)
        trace = TraceLogger(os.path.join(out_dir, run_id + ".jsonl"), run_id)
        pipe = run_pipeline(doc, focus, llm, trace, run_id, cfg, schemas, prompts)
        pipe_find = pipeline_findings(pipe["brief"])

        base_id = "%s-%s-baseline" % (stamp, slug)
        base_trace = TraceLogger(os.path.join(out_dir, base_id + ".jsonl"), base_id)
        base = run_baseline(doc, focus, llm, base_trace, base_id, prompts["baseline"])
        base_find = baseline_findings(base)
        base_tokens = sum(e["tokens_used"] for e in base_trace.events)

        with open(os.path.join(out_dir, slug + "-brief.json"), "w") as f:
            json.dump(pipe["brief"], f, indent=2)
        with open(os.path.join(out_dir, slug + "-baseline.json"), "w") as f:
            json.dump(base.get("data") or {"status": base["status"], "reason": base.get("reason")}, f, indent=2)

        report.append({
            "doc": name,
            "expect": info.get("expect"),
            "pipeline": {
                "status": pipe["status"],
                "retry_cycles": pipe["retry_cycles"],
                "constraint_source": pipe["constraint_source"],
                "llm_calls": pipe["llm_calls"],
                "tokens_total": pipe["tokens_total"],
                "wall_ms": pipe["wall_ms"],
                "findings": len(pipe_find),
                "planted_hits": planted_hits(pipe_find, planted),
            },
            "baseline": {
                "status": base["status"],
                "tokens_total": base_tokens,
                "wall_ms": base.get("wall_ms", 0),
                "findings": len(base_find),
                "planted_hits": planted_hits(base_find, planted),
            },
            "planted_total": len(planted),
        })
        print("done %s: pipeline=%s baseline=%s" % (name, pipe["status"], base["status"]), flush=True)

    with open(os.path.join(out_dir, "report.json"), "w") as f:
        json.dump(report, f, indent=2)

    print(json.dumps(report, indent=2))
    print("report: %s" % os.path.relpath(os.path.join(out_dir, "report.json"), ROOT))


if __name__ == "__main__":
    main()
