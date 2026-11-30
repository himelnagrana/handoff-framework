from __future__ import annotations

from core.validator import missing_fields

REQUIRED_FIELDS = [
    "task_id",
    "agent_role",
    "document_content",
    "focus_prompt",
    "constraints",
    "expected_output_format",
    "context_budget",
]


def build_handoff_payload(task_id, role, document, focus_prompt, constraints, output_format, budget):
    return {
        "task_id": task_id,
        "agent_role": role,
        "document_content": document,
        "focus_prompt": focus_prompt,
        "constraints": list(constraints),
        "expected_output_format": output_format,
        "context_budget": budget,
    }


def receiver_check(payload):
    """Return a rejection reason, or None when the receiver has enough to start."""
    missing = missing_fields(payload, REQUIRED_FIELDS)
    if missing:
        return "missing fields: " + ", ".join(missing)
    if not str(payload["document_content"]).strip():
        return "document_content is empty, cannot extract thesis or claims"
    if not payload["constraints"]:
        return "constraints list is empty, no bounds for the analysis"
    return None
