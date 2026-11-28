"""Risk engine: position sizing, loss stops, drawdown kill-switch.

All limits come from config.json. The engine is deliberately conservative and
treats option premium as the true maximum loss (a stop may not fill on a gap).
"""
from __future__ import annotations
import math
from dataclasses import dataclass


@dataclass
class RiskDecision:
    allowed: bool
    reason: str
    contracts: int = 0


class RiskEngine:
    def __init__(self, cfg: dict, starting_equity: float):
        r = cfg["risk"]
        self.r = r
        self.starting_equity = starting_equity
        self.peak_equity = starting_equity
        self.consecutive_losses = 0
        self.halted = False
        self.halt_reason = ""

    def size_contracts(self, equity: float, option_price: float) -> int:
        budget = equity * self.r["risk_per_trade_pct"] / 100.0
        if option_price <= 0:
            return 0
        return int(math.floor(budget / (option_price * 100.0)))

    def pre_trade(self, equity: float, option_price: float, open_positions: int,
                  gross_exposure_pct: float) -> RiskDecision:
        if self.halted:
            return RiskDecision(False, f"halted: {self.halt_reason}")
        if open_positions >= self.r["max_open_positions"]:
            return RiskDecision(False, "max_open_positions reached")
        if gross_exposure_pct >= self.r["max_gross_exposure_pct"]:
            return RiskDecision(False, "max_gross_exposure reached")
        if not (self.r["option_price_min"] <= option_price <= self.r["option_price_max"]):
            return RiskDecision(False, "option price outside band")
        n = self.size_contracts(equity, option_price)
        if n < 1:
            return RiskDecision(False, "budget too small for 1 contract")
        return RiskDecision(True, "ok", n)

    def mark(self, equity: float) -> str | None:
        """Update peak / drawdown and enforce kill switches. Returns halt reason if triggered."""
        self.peak_equity = max(self.peak_equity, equity)
        dd = (self.peak_equity - equity) / self.peak_equity * 100.0
        daily = (self.starting_equity - equity) / self.starting_equity * 100.0
        if dd >= self.r["drawdown_kill_pct"]:
            self._halt(f"drawdown {dd:.1f}% >= kill {self.r['drawdown_kill_pct']}%")
        if daily >= self.r["daily_loss_stop_pct"]:
            self._halt(f"daily loss {daily:.1f}% >= stop {self.r['daily_loss_stop_pct']}%")
        return self.halt_reason if self.halted else None

    def record_close(self, pnl: float):
        if pnl < 0:
            self.consecutive_losses += 1
            if self.consecutive_losses >= self.r["consecutive_loss_halt"]:
                self._halt(f"{self.consecutive_losses} consecutive losses")
        else:
            self.consecutive_losses = 0

    def _halt(self, reason: str):
        self.halted = True
        self.halt_reason = reason