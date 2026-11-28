"""Strategy: SPY 0DTE momentum / reversal.

The contest thesis was a two-stage read on SPY:
  Stage A (long): momentum continuation above the long_invalidation level.
  Stage B (short): breakdown / reversal once price loses short_break, targeting
                   short_target_half then short_target_flat, invalidated at
                   short_invalidation.

This module turns a price path into directional signals. Position sizing and
loss stops are enforced by RiskEngine, not here.
"""
from __future__ import annotations
from dataclasses import dataclass


@dataclass
class Signal:
    action: str          # LONG / SHORT / EXIT_LONG / EXIT_SHORT / HOLD
    reason: str
    target: float = 0.0


class MomentumReversal:
    def __init__(self, cfg: dict):
        s = cfg["strategy"]
        self.long_invalidation = s["long_invalidation"]
        self.short_break = s["short_break"]
        self.short_invalidation = s["short_invalidation"]
        self.target_half = s["short_target_half"]
        self.target_flat = s["short_target_flat"]
        self.state = "FLAT"   # FLAT / LONG / SHORT

    def on_price(self, px: float) -> Signal:
        if self.state == "FLAT":
            if px > self.long_invalidation:
                self.state = "LONG"
                return Signal("LONG", f"momentum continuation above {self.long_invalidation}")
            if px < self.short_break:
                self.state = "SHORT"
                return Signal("SHORT", f"breakdown below {self.short_break}", self.target_flat)
            return Signal("HOLD", "no edge between levels")

        if self.state == "LONG":
            if px <= self.long_invalidation:
                self.state = "FLAT"
                return Signal("EXIT_LONG", f"invalidated at {self.long_invalidation}")
            return Signal("HOLD", "long intact")

        # SHORT
        if px >= self.short_invalidation:
            self.state = "FLAT"
            return Signal("EXIT_SHORT", f"reversal invalidated at {self.short_invalidation}")
        if px <= self.target_flat:
            self.state = "FLAT"
            return Signal("EXIT_SHORT", f"target {self.target_flat} reached", self.target_flat)
        return Signal("HOLD", "short intact", self.target_half)