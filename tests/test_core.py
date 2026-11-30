from __future__ import annotations

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from agents import verifier  # noqa: E402
from core.handoff import build_handoff_payload, receiver_check  # noqa: E402
from core.retry import RetryGate  # noqa: E402
from core.state import WorkflowState  # noqa: E402
from core.validator import ValidationError, extract_json_object  # noqa: E402
from tools.claim_matcher import find_candidates  # noqa: E402
from tools.text_segmenter import segment  # noqa: E402


def ok(data):
    return {"status": "ok", "data": data, "tokens": 0, "latency_ms": 0}


class ValidatorTests(unittest.TestCase):
    def test_extracts_object_from_fence_and_prose(self):
        text = 'Here you go:\n```json\n{"a": {"b": 1}, "c": "x}y"}\n```\nthanks'
        self.assertEqual(extract_json_object(text), {"a": {"b": 1}, "c": "x}y"})

    def test_raises_without_object(self):
        with self.assertRaises(ValidationError):
            extract_json_object("no json here")


class HandoffTests(unittest.TestCase):
    def test_empty_document_rejected(self):
        payload = build_handoff_payload("t1", "structure", "  \n", "f", ["c"], {}, 2000)
        self.assertIn("empty", receiver_check(payload))

    def test_valid_payload_accepted(self):
        payload = build_handoff_payload("t1", "structure", "hello", "f", ["c"], {}, 2000)
        self.assertIsNone(receiver_check(payload))


class StateTests(unittest.TestCase):
    def test_owner_only_writes(self):
        state = WorkflowState("f")
        state.write("structure_findings", {"x": 1}, "structure_agent")
        with self.assertRaises(PermissionError):
            state.write("structure_findings", {}, "evidence_agent")
        state.write("structure_findings", {"x": 2}, "structure_agent")
        self.assertEqual(state.read("structure_findings"), {"x": 2})


class RetryTests(unittest.TestCase):
    def test_two_retries_then_escalate(self):
        gate = RetryGate(2)
        self.assertEqual([gate.decide(False) for _ in range(3)], ["retry", "retry", "escalate"])
        self.assertEqual(gate.decide(True), "pass")


class ToolTests(unittest.TestCase):
    def test_segment_paragraphs(self):
        paras = segment("First.\n\nSecond.\n\n\n   \n\nThird.")
        self.assertEqual([p["id"] for p in paras], ["P1", "P2", "P3"])

    def test_candidates_note_citations(self):
        paras = segment("Growth was 40% last year.\n\nSales rose [1] by 5%.")
        found = find_candidates(paras)
        self.assertEqual(len(found), 2)
        self.assertFalse(found[0]["citation_present"])
        self.assertTrue(found[1]["citation_present"])


class VerifierTests(unittest.TestCase):
    DOC = "Lumen syncs notes across devices. Offline editing uses CRDT merges."

    def test_unsupported_claim_moved_to_evidence(self):
        structure = {
            "thesis": "Lumen syncs notes across devices.",
            "key_claims": ["Offline editing uses CRDT merges.", "Revenue doubled after launch in Berlin."],
            "outline": ["intro"],
            "confidence": 0.8,
        }
        evidence = {"findings": [], "scanned_paragraphs": 1, "confidence": 0.7}
        passed, problems, corrected = verifier.check(
            {"structure": ok(structure), "evidence": ok(evidence)}, 1, self.DOC)
        self.assertTrue(passed, problems)
        self.assertEqual(corrected["key_claims"], ["Offline editing uses CRDT merges."])
        self.assertEqual(len(corrected["evidence_findings"]), 1)

    def test_two_sentence_thesis_fails(self):
        structure = {"thesis": "One. Two.", "key_claims": ["Lumen syncs notes."], "outline": [], "confidence": 0.8}
        evidence = {"findings": [], "scanned_paragraphs": 1, "confidence": 0.7}
        passed, problems, _ = verifier.check(
            {"structure": ok(structure), "evidence": ok(evidence)}, 1, self.DOC)
        self.assertFalse(passed)
        self.assertTrue(any("thesis" in msg for _, msg in problems))

    def test_missing_confidence_fails(self):
        structure = {"thesis": "Lumen syncs notes.", "key_claims": ["Lumen syncs notes."], "outline": []}
        evidence = {"findings": [], "scanned_paragraphs": 1, "confidence": 0.7}
        passed, problems, _ = verifier.check(
            {"structure": ok(structure), "evidence": ok(evidence)}, 1, self.DOC)
        self.assertFalse(passed)
        self.assertTrue(any(role == "structure" for role, _ in problems))


if __name__ == "__main__":
    unittest.main()
