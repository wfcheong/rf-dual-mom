# Risk Limits & Controls

All limits live in `agent/config.json` and are enforced by `agent/risk.py`
(`RiskEngine`). The engine treats **option premium as the true maximum loss** —
a stop order may not fill on a gap, so sizing, not the stop, is the hard control.

## Limit table
| Control | Value | Enforcement |
|---|---|---|
| Risk per trade | 10% of NAV | `size_contracts = floor(budget / (price × 100))` |
| Daily loss stop | 20% | `mark()` halts trading |
| Weekly drawdown stop | 30% | halt |
| Drawdown kill-switch | 6% from peak | `mark()` halts |
| Max open positions | 1 | `pre_trade()` blocks |
| Max gross exposure | 80% | `pre_trade()` blocks |
| Max short exposure | 40% | config |
| Consecutive-loss halt | 3 | `record_close()` |
| Averaging down | forbidden | `no_averaging_down: true` |
| Direction | long options only | no naked short premium |
| Flat-by | 12:30 ET | no overnight 0DTE risk |
| Option price band | 0.8 – 2.0 | liquidity / cheap premium |

## Sizing formula
```
budget_usd = NAV × risk_per_trade_pct / 100
contracts  = floor(budget_usd / (option_price × 100))
max_loss   = contracts × option_price × 100   # = the premium paid
```

## $2,000 small-account playbook (worked numbers)
Risk budget = $2,000 × 10% = **$200 per trade**. Daily loss stop = **$400**.

| Option price | Contracts | Premium = max loss |
|---|---|---|
| 0.80 | 2 | $160.00 |
| 1.20 | 1 | $120.00 |
| 1.668 | 1 | $166.80 |
| 2.00 | 1 | $200.00 |

Rules: keep **≥90% cash**, one position at a time, premium is the max loss, never
rely on a stop filling, flat by 12:30 ET. Run `python agent/run.py --sizing 2000`.

## Honest audit — what failed
During the authorized max-variance sprint the intraday drawdown reached **~−24%**
(≈$101k → $76k), which **breached the 6% kill-switch**. The kill-switch logic
exists in `RiskEngine.mark()`, but in the live sprint the losing 730C leg was held
through the gap instead of being halted at 6%. This is a real risk-execution
failure, not a reporting error.

**Corrective rule adopted:** the kill-switch is a hard halt, not advisory — once
peak-to-trough drawdown hits the limit, the agent flattens and stops for the
session. The `--sim` mode demonstrates the halt firing (`drawdown … >= kill 6%`).
The contest result (+5.37%) was achieved *despite* this breach, not because the
risk design was sound on that leg; the submission reports it plainly.