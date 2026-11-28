# Submission — rf-dual-mom 3.0.0

**Moomoo × Qoder AI Paper Trading Agent Challenge** · paper account **5829945**
Final session 2026-11-27 · verified final NAV **$105,369.82 (+5.37%)** · net day **+$6,270**.

A presentation deck plus a **runnable, stdlib-only Python trading-agent package**.
No dependencies, no credentials needed to run the demo.

## Quick start
```bash
cd submission
python agent/run.py --demo        # replay the recorded contest fills → $105,369.82
python agent/run.py --sizing 2000 # the $2,000-account playbook math
python agent/run.py --sim         # strategy + risk engine; shows the 6% kill-switch firing
```
Open the deck: `deck/index.html` in any browser (← / → to navigate).

## Layout
```
submission/
├── README.md              ← this file + submission checklist
├── deck/index.html        ← presentation deck (self-contained, 10 slides)
├── agent/                 ← runnable trading-agent package (stdlib only)
│   ├── config.json        ← account, risk limits, strategy levels, $2000 playbook
│   ├── broker.py          ← PaperBroker sim + MoomooAdapter (live paper path)
│   ├── risk.py            ← RiskEngine: sizing, loss stops, drawdown kill-switch
│   ├── strategy.py        ← MomentumReversal signal generator
│   ├── agent.py           ← orchestrator + decision log + contest replay
│   ├── run.py             ← CLI (--demo / --sim / --sizing)
│   └── decisions.jsonl    ← generated machine-readable decision log
├── docs/
│   ├── STRATEGY.md        ← thesis, edge, levels, invalidation
│   ├── RISK.md            ← limits, sizing, $2000 playbook, honest breach audit
│   ├── DECISIONS.md       ← timestamped trading-decision log
│   ├── RESULTS.md         ← fills, results, what worked / failed / why
│   └── DEMO.md            ← demo narrative + how to run
└── data/
    ├── fills.csv          ← broker-verified trade fills (order IDs)
    └── equity_history.csv ← NAV curve (verified anchors + labelled estimates)
```

## Submission checklist (required item → file)
| Required item | Where |
|---|---|
| Presentation deck | `deck/index.html` |
| Runnable trading-agent package | `agent/` (`python agent/run.py --demo`) |
| Strategy explanation | `docs/STRATEGY.md` + deck slide 2 |
| Risk limits | `docs/RISK.md` + `agent/config.json` + deck slide 3 |
| Log of trading decisions | `docs/DECISIONS.md` + `agent/decisions.jsonl` + deck slide 4 |
| Trade fills and results | `data/fills.csv` + `docs/RESULTS.md` + deck slide 5 |
| Demo: what worked / failed / why | `docs/DEMO.md` + `docs/RESULTS.md` + deck slide 6 |

## Judging-rubric coverage
- **Risk-adjusted return (25%)** — +5.37% verified; drawdown breach reported honestly (`RISK.md`).
- **Qoder & Cloud Agent usage (30%)** — main agent + `rf-dual-mom` Cloud Agent executor + automation (`DEMO.md`, deck slide 7).
- **Strategy & risk design (30%)** — config-driven risk engine, hard kill-switch, invalidation discipline (`STRATEGY.md`, `RISK.md`).
- **Reusability & documentation (15%)** — stdlib-only package, $2,000 playbook, full docs + checklist.

## Safety
The CLI never places live orders. `MoomooAdapter` uses **only `sim_trade_*`**
endpoints for the paper account; live `trading_*` is never called. The demo runs
entirely on the embedded `PaperBroker` simulator.

## Honest note
The +5.37% was achieved **despite** an intraday ~−24% drawdown that breached the
6% kill-switch on the losing 730C leg. The submission reports this plainly and
ships the corrective hard-halt rule, demonstrated in `--sim`.