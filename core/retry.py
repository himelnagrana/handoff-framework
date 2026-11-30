from __future__ import annotations


class RetryGate(object):
    """Owns the exit condition. The verifier only says pass or fail; the gate decides what a fail means."""

    def __init__(self, max_cycles=2):
        self.max_cycles = max_cycles
        self.cycles = 0

    def decide(self, passed):
        if passed:
            return "pass"
        if self.cycles < self.max_cycles:
            self.cycles += 1
            return "retry"
        return "escalate"
