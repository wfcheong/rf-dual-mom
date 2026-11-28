# Demo — what worked, what failed, and why

The package is **stdlib-only Python** and runs out-of-the-box (no pip installs).

## Run the demo
```bash
cd submission
python agent/run.py --demo
```
This replays the eight broker-verified fills from the final session through the
`PaperBroker` simulator, reconciles realized P&L to the broker order history, and
prints the result:

```
Net day P&L            : +6,270.51
Final NAV (verified)   : $105,369.82
Return vs contest start: +5.37%
```

It also writes a machine-readable decision log to `agent/decisions.jsonl`.

## Three modes
| Command | Shows |
|---|---|
| `--demo` | the actual contest result, reconciled to the verified close |
| `--sizing 2000` | the $2,000-account playbook arithmetic |
| `--sim` | strategy + risk engine on a synthetic path, **including the 6% drawdown kill-switch firing** |

## The story the demo tells
1. **Worked — the 722P reversal.** Entry 1.668 → half exit 2.879 → executor exit
   3.165. +29,793. The demo's `WORKED` line and the fills table show the scale-out.
2. **Failed — the 730C momentum.** Entry ~1.73 → stop exit 0.712. −22,892. The
   thesis invalidated fast and the stop gapped through.
3. **Why it still ended positive.** Cutting the loser (no averaging) and taking
   the next valid setup in full produced net +6,270. The `--sim` mode honestly
   shows the risk failure too: when drawdown hits 6%, the engine halts
   (`drawdown … >= kill 6%`) — the control that *should* have fired live.

## Live broker path (not run by the CLI)
`agent/broker.py` ships `MoomooAdapter`, which wraps `moomoo-api` against an OpenD
gateway for paper account 5829945 using **only `sim_trade_*`** endpoints. It is
deliberately not wired into the CLI so the submission stays safe and runnable
without credentials. Install `moomoo-api` and run OpenD to use it.

## Architecture (Qoder + Cloud Agent usage)
- **Qoder main agent** — thesis, risk policy, manual entries/exits, reporting.
- **`rf-dual-mom 3.0.0` Cloud Agent executor** — autonomous `exit-0dte` trigger
  that closed the final 110 contracts at 3.165 without manual intervention.
- **Automation scripts** — multi-source price monitor (Yahoo → CNBC fallback),
  30s quote cache, pre-agreed triggers firing without re-asking.
- **Risk Desk site** — live public dashboard + Methodology & Risk Audit report.