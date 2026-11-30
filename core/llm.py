from __future__ import annotations

import json
import time
import urllib.error
import urllib.request


class LLMError(Exception):
    pass


class LLMResult(object):
    def __init__(self, text, prompt_tokens, completion_tokens, latency_ms):
        self.text = text
        self.prompt_tokens = prompt_tokens
        self.completion_tokens = completion_tokens
        self.latency_ms = latency_ms


class OllamaClient(object):
    """Calls a local Ollama server over its chat API. Standard library only."""

    def __init__(self, model, host="http://127.0.0.1:11434", num_ctx=4096, timeout=300):
        self.model = model
        self.host = host.rstrip("/")
        self.num_ctx = num_ctx
        self.timeout = timeout

    def complete(self, system, user, json_mode=True):
        body = {
            "model": self.model,
            "stream": False,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "options": {"temperature": 0, "num_ctx": self.num_ctx},
        }
        if json_mode:
            body["format"] = "json"
        req = urllib.request.Request(
            self.host + "/api/chat",
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        start = time.time()
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, OSError, ValueError) as exc:
            raise LLMError("ollama request failed: %s" % exc)
        latency_ms = int((time.time() - start) * 1000)
        return LLMResult(
            text=data["message"]["content"],
            prompt_tokens=int(data.get("prompt_eval_count", 0)),
            completion_tokens=int(data.get("eval_count", 0)),
            latency_ms=latency_ms,
        )
