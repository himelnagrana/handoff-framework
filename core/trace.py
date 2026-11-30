from __future__ import annotations

import json
import threading
import time


class TraceLogger(object):
    """Append-only JSONL trace with one event per agent step."""

    def __init__(self, path, trace_id):
        self.path = path
        self.trace_id = trace_id
        self.events = []
        self._lock = threading.Lock()
        self._counter = 0

    def log(self, agent_id, step_type, input_summary, output_summary,
            tokens_used, latency_ms, parent_trace_id, decision_reason, status):
        with self._lock:
            self._counter += 1
            event = {
                "trace_id": self.trace_id,
                "span_id": "%s-%03d" % (self.trace_id, self._counter),
                "agent_id": agent_id,
                "step_type": step_type,
                "input_summary": input_summary,
                "output_summary": output_summary,
                "tokens_used": tokens_used,
                "latency_ms": latency_ms,
                "parent_trace_id": parent_trace_id,
                "decision_reason": decision_reason,
                "status": status,
                "ts": time.time(),
            }
            self.events.append(event)
            with open(self.path, "a") as f:
                f.write(json.dumps(event) + "\n")
        return event
