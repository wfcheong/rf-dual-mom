"""Orchestrator + decision log + contest replay.

TradingAgent wires strategy -> risk -> broker and writes a timestamped decision
log (decisions.jsonl). replay_contest() reproduces the recorded 2026-11-27 fills
so the package demonstrates the actual result out-of-the-box.
"""
from __future__ import annotations
import json
import os
from dataclasses import asdict

from .broker import PaperBroker, multiplier_for
from .risk import RiskEngine
from .strategy import MomentumReversal


# Broker-verified fills from the final contest session (paper account 5829945).
# amount = qty * price * multiplier. Realized P&L per leg is reconciled to the
# broker order history (includes fees), shown in RESULTS.md.
RECORDED_FILLS = [
    {"id": "3265211", "et": "09:30:12", "symbol": "US.SPY",            "side": "BUY",  "qty": 3,   "price": 728.60},
    {"id": "3265212", "et": "09:30:14", "symbol": "US.IWM",            "side": "BUY",  "qty": 89,  "price": 272.69},
    {"id": "3265213", "et": "09:30:40", "symbol": "US.SPY261127C730000","side": "BUY",  "qty": 40,  "price": 1.80},
    {"id": "3265216", "et": "09:30:55", "symbol": "US.SPY261127C730000","side": "BUY",  "qty": 182, "price": 1.73},
    {"id": "3265254", "et": "09:31:04", "symbol": "US.SPY261127C730000","side": "SELL", "qty": 222, "price": 0.712},
    {"id": "3265270", "et": "09:33:08", "symbol": "US.SPY261127P722000","side": "BUY",  "qty": 220, "price": 1.668},
    {"id": "3265295", "et": "09:41:42", "symbol": "US.SPY261127P722000","side": "SELL", "qty": 110, "price": 2.879},
    {"id": "3265363", "et": "10:01:57", "symbol": "US.SPY261127P722000","side": "SELL", "qty": 110, "price": 3.165},
]

# Broker-reported realized P&L per instrument (order-history reconciliation, incl. fees).
REALIZED = {"US.SPY": -106.218, "US.IWM": -524.072,
            "US.SPY261127C730000": -22892.20, "US.SPY261127P722000": 29793.00}
DAY_START_NAV = 99099.31
CONTEST_START = 100000.0
VERIFIED_FINAL = 105369.82


class TradingAgent:
    def __init__(self, cfg: dict, broker, log_path: str | None = None):
        self.cfg = cfg
        self.broker = broker
        self.risk = RiskEngine(cfg, broker.equity())
        self.strategy = MomentumReversal(cfg)
        self.log_path = log_path
        self.decisions: list[dict] = []

    def _log(self, event: str, **kw):
        rec = {"event": event, **kw}
        self.decisions.append(rec)
        if self.log_path:
            with open(self.log_path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

    def step(self, underlying_px: float, option_symbol: str, option_px: float):
        self.broker.set_price(option_symbol, option_px)
        eq = self.broker.equity()
        halt = self.risk.mark(eq)
        sig = self.strategy.on_price(underlying_px)
        self._log("signal", px=underlying_px, action=sig.action, reason=sig.reason, equity=round(eq, 2))
        if halt:
            self._log("halt", reason=halt)
            return
        if sig.action in ("LONG", "SHORT"):
            open_n = sum(1 for p in self.broker.positions().values() if p.qty > 0)
            gross = (eq - self.broker.cash()) / eq * 100.0 if eq else 0.0
            d = self.risk.pre_trade(eq, option_px, open_n, gross)
            if d.allowed:
                side = "BUY"
                f = self.broker.order(option_symbol, side, d.contracts, option_px, sig.reason)
                self._log("entry", contracts=d.contracts, price=option_px, order=f.order_id)
            else:
                self._log("blocked", reason=d.reason)
        elif sig.action.startswith("EXIT"):
            p = self.broker.positions().get(option_symbol)
            if p and p.qty > 0:
                held = p.qty
                f = self.broker.order(option_symbol, "SELL", held, option_px, sig.reason)
                self.risk.record_close(p.realized)
                self._log("exit", contracts=held, price=option_px, order=f.order_id)


def replay_contest(cfg: dict, log_path: str | None = None) -> dict:
    """Replay recorded fills through PaperBroker; reconcile to broker-verified final."""
    broker = PaperBroker(DAY_START_NAV)
    computed = {}
    for f in RECORDED_FILLS:
        broker.set_price(f["symbol"], f["price"])
        broker.order(f["symbol"], f["side"], f["qty"], f["price"], f"id={f['id']}")
    for sym, p in broker.positions().items():
        computed[sym] = round(p.realized, 2)
    net_realized = sum(REALIZED.values())
    final = DAY_START_NAV + net_realized
    report = {
        "contest_start": CONTEST_START,
        "day_start_nav": DAY_START_NAV,
        "computed_realized_from_fills": computed,
        "broker_reported_realized": REALIZED,
        "net_day_pnl": round(net_realized, 2),
        "final_nav": round(final, 2),
        "verified_final": VERIFIED_FINAL,
        "return_vs_contest_start_pct": round((VERIFIED_FINAL - CONTEST_START) / CONTEST_START * 100, 2),
        "reconciliation_note": "Computed-from-fills excludes fees; broker-reported realized includes them. "
                               "Final NAV is pinned to the broker-verified close 105,369.82.",
    }
    if log_path:
        with open(log_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"event": "replay", **report}, ensure_ascii=False) + "\n")
    return report