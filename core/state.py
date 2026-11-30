from __future__ import annotations


class WorkflowState(object):
    """Shared state with namespaced keys. Each key has one owner; only the owner may write it."""

    OWNERS = {
        "structure_findings": "structure_agent",
        "evidence_findings": "evidence_agent",
        "verdict": "verifier_agent",
    }

    def __init__(self, focus_prompt=""):
        self.data = {
            "focus_prompt": focus_prompt,
            "structure_findings": None,
            "evidence_findings": None,
            "verdict": None,
        }

    def write(self, key, value, writer):
        owner = self.OWNERS.get(key)
        if owner is None:
            raise KeyError("unknown state key: %s" % key)
        if writer != owner:
            raise PermissionError("%s may not write %s (owner: %s)" % (writer, key, owner))
        self.data[key] = value

    def read(self, key):
        return self.data[key]
