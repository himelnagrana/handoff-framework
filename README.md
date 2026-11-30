# handoff-framework

A small, dependency-free Python example of a multi-agent document-analysis pipeline. It runs on a local model through Ollama. The code is meant to be read, copied, and changed.

The pipeline has one orchestrator, two workers, and a verifier. A single-prompt baseline is included so you can compare the two on the same inputs.

This repo accompanies the blog post on the Part 3 experiment. The domain configuration (config, schemas, prompts, and the labelled test inputs) is explained in a companion docs folder, linked below: [dos repo](https://github.com/himelnagrana/handoff-framework-docs)

## Requirements

- Python 3.8 or newer. No third-party packages.
- [Ollama](https://ollama.com) running locally, with the default model pulled:

```bash
ollama pull qwen2.5:3b
ollama serve
```

## Quick start

Run the unit tests (no model needed):

```bash
python3 -m unittest tests/test_core.py
```

Run the pipeline on one file:

```bash
python3 run.py input/sample-product-spec.md
python3 run.py input/sample-essay.md --focus "extract action items"
```

Each run writes `brief.json`, `trace.jsonl` (one event per agent step), and `metrics.json` into `runs/<timestamp>/`. The `runs/` folder is git-ignored.

Run the pipeline and the baseline on all labelled inputs:

```bash
python3 eval_run.py
```

This writes per-document briefs, baseline outputs, traces, and `report.json` into `runs/eval-<timestamp>/`.

## Layout

```
core/       state, handoff payloads, trace logger, validator, retry gate, Ollama client
agents/     orchestrator, structure agent, evidence agent, verifier, shared step helper
tools/      paragraph segmenter and regex claim matcher
domains/    the example domain: config.json, schemas.json, prompts/
input/      synthetic documents, one empty file for the rejection check
eval/       ground truth for the labelled inputs
tests/      unit tests
pipeline.py, baseline.py, run.py, eval_run.py
```

To build a new domain, copy `domains/document_brief/`, change the prompts and schemas, and point `pipeline.py` at the new folder. The core and the agents do not need to change for a new text task.

## Design rules the code enforces

- **Receiver checks come first.** A worker rejects a handoff with a reason before any model call. An empty document stops the run.
- **Each state key has one owner.** A write from another agent raises `PermissionError`.
- **Output is validated at every model boundary.** A reply that is not a JSON object with the required keys is logged as `invalid_output`.
- **The retry gate owns the exit condition.** The verifier only says pass or fail. The gate allows two retry cycles, then marks the brief as partial.

## Known limitations

- The test inputs are synthetic and written by hand. They are not real documents.
- The eval scorer checks whether planted phrases appear in the findings text. It is a loose keyword match, not a claim-level match.
- The verifier checks format and word overlap with the document. It does not check citations. That is a known gap.
- `context_budget` is recorded in each payload but not enforced.
- Results depend on the model. The numbers in the blog post come from `qwen2.5:3b` at temperature 0 on Apple silicon.

## License

MIT. See `LICENSE`.
