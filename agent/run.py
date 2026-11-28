#!/usr/bin/env python3
"""CLI entry point. Stdlib only — runs out-of-the-box.

Usage:
    python submission/agent/run.py --demo        # replay the recorded contest fills
    python submission/agent/run.py --sim         # run strategy+risk on a synthetic SPY path
    python submission/agent/run.py --sizing 2000 # show the $2000-account playbook math

Live paper trading (requires moomoo-api + OpenD) is intentionally NOT wired into
the CLI to keep the package safe and runnable; see MoomooAdapter in broker.py.
"""
from __future__ import annotations
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(HERE))
    from agent.agent import TradingAgent, replay_contest
    from agent.broker import PaperBroker
    from agent.risk import RiskEngine
else:
    from .agent import TradingAgent, replay_contest
    from .broker import PaperBroker
    from .risk import RiskEngine


def load_cfg() -> dict:
    with open(os.path.join(HERE, "config.json"), encoding="utf-8") as fh:
        return json.load(fh)


def demo(cfg):
    log = os.path.join(HERE, "decisions.jsonl")
    if os.path.exists(log):
        os.remove(log)
    rep = replay_contest(cfg, log)
    print("=" * 64)
    print("rf-dual-mom 3.0.0 — CONTEST REPLAY (paper account 5829945)")
    print("=" * 64)
    print(f"Contest start NAV      : ${rep['contest_start']:,.2f}")
    print(f"Final session start    : ${rep['day_start_nav']:,.2f}")
    print("\nRealized P&L per leg (broker-reported, incl. fees):")
    for sym, pnl in rep["broker_reported_realized"].items():
        print(f"  {sym:28s} {pnl:+12,.2f}")
    print(f"\nNet day P&L            : {rep['net_day_pnl']:+,.2f}")
    print(f"Final NAV (computed)   : ${rep['final_nav']:,.2f}")
    print(f"Final NAV (verified)   : ${rep['verified_final']:,.2f}")
    print(f"Return vs contest start: {rep['return_vs_contest_start_pct']:+.2f}%")
    print("\nWhat worked / what failed:")
    print("  WORKED : 722P reversal +29,793 — bought the breakdown, sold half into")
    print("           the 721 target and let the executor ride the rest to 718.")
    print("  FAILED : 730C momentum -22,892 — continuation thesis invalidated fast;")
    print("           the stop gapped through, breaching the 6% drawdown kill-switch.")
    print("  WHY    : 0DTE premium is the true max loss; a stop is not a guarantee.")
    print(f"\nDecision log written to {log}")
    return rep


def sim(cfg):
    broker = PaperBroker(cfg["account"]["starting_equity"])
    agent = TradingAgent(cfg, broker, os.path.join(HERE, "decisions.jsonl"))
    # Synthetic intraday path: open above long level, break down, bounce, target.
    path = [(726.0, 1.50), (725.0, 1.20), (724.0, 1.60), (722.5, 2.20),
            (721.0, 2.90), (718.5, 3.40), (726.7, 0.40)]
    sym = "US.SPY261127P722000"
    print("Simulated strategy+risk run (synthetic SPY path):")
    for px, opt in path:
        agent.step(px, sym, opt)
    for d in agent.decisions:
        print(" ", json.dumps(d, ensure_ascii=False))
    print(f"Final equity: ${broker.equity():,.2f}")


def sizing(cfg, nav):
    r = RiskEngine(cfg, nav)
    print(f"${nav:,.0f} account playbook (risk_per_trade={cfg['risk']['risk_per_trade_pct']}%):")
    budget = nav * cfg["risk"]["risk_per_trade_pct"] / 100.0
    print(f"  Risk budget per trade : ${budget:,.2f}")
    for price in (0.80, 1.20, 1.668, 2.00):
        n = r.size_contracts(nav, price)
        maxloss = n * price * 100
        print(f"  option @ {price:5.3f} -> {n:3d} contracts, premium/max-loss ${maxloss:8,.2f}")
    print(f"  Daily loss stop       : ${nav * cfg['risk']['daily_loss_stop_pct'] / 100:,.2f}")
    print("  Rule: premium IS the max loss. Never rely on a stop filling. Keep >=90% cash.")


def main():
    ap = argparse.ArgumentParser(description="rf-dual-mom trading agent")
    ap.add_argument("--demo", action="store_true", help="replay recorded contest fills")
    ap.add_argument("--sim", action="store_true", help="run strategy+risk on a synthetic path")
    ap.add_argument("--sizing", type=float, metavar="NAV", help="show sizing math for a NAV")
    args = ap.parse_args()
    cfg = load_cfg()
    if args.sizing is not None:
        sizing(cfg, args.sizing)
    elif args.sim:
        sim(cfg)
    else:
        demo(cfg)


if __name__ == "__main__":
    main()