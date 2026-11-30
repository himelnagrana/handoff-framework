from __future__ import annotations

import argparse
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from core.llm import OllamaClient  # noqa: E402
from core.trace import TraceLogger  # noqa: E402
from pipeline import load_domain, run_pipeline  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description="Run the document brief pipeline on one file.")
    parser.add_argument("path", help="text or markdown file to analyse")
    parser.add_argument("--focus", default=None, help="focus prompt; defaults to the domain config")
    parser.add_argument("--out", default=os.path.join(ROOT, "runs"), help="output folder")
    args = parser.parse_args()

    cfg, schemas, prompts = load_domain()
    with open(args.path) as f:
        document = f.read()
    focus = args.focus if args.focus is not None else cfg["default_focus"]

    run_id = time.strftime("%Y%m%d-%H%M%S")
    run_dir = os.path.join(args.out, run_id)
    os.makedirs(run_dir)

    llm = OllamaClient(cfg["model"], cfg["ollama_host"], cfg["num_ctx"])
    trace = TraceLogger(os.path.join(run_dir, "trace.jsonl"), run_id)
    result = run_pipeline(document, focus, llm, trace, run_id, cfg, schemas, prompts)

    with open(os.path.join(run_dir, "brief.json"), "w") as f:
        json.dump(result["brief"], f, indent=2)
    with open(os.path.join(run_dir, "metrics.json"), "w") as f:
        json.dump({k: v for k, v in result.items() if k != "brief"}, f, indent=2)

    print(json.dumps(result["brief"], indent=2))
    print("run dir: %s" % os.path.relpath(run_dir, ROOT))


if __name__ == "__main__":
    main()
