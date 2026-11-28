# Results — Moomoo x Qoder AI Paper Trading Agent Challenge

Account: **5829945** (paper, market 100). Final session 2026-11-27, close 13:00 ET.

## Headline
| Metric | Value |
|---|---|
| Contest start NAV | $100,000.00 |
| Final session start NAV | $99,099.31 |
| **Final NAV (broker-verified)** | **$105,369.82** |
| Net day P&L | **+$6,270.51** |
| Return vs contest start | **+5.37%** |
| Final position | FLAT (100% cash, no overnight risk) |
| Intraday max drawdown | ~−24% (breached 6% kill-switch — see RISK.md) |

## Realized P&L by leg (broker order-history reconciliation, incl. fees)
| Leg | Realized |
|---|---|
| SPY (3 sh) | −106.22 |
| IWM (89 sh) | −524.07 |
| 730C (222 contracts) | −22,892.20 |
| 722P (220 contracts) | +29,793.00 |
| **Net** | **+6,270.51** |

722P detail: 110 @2.879 = +13,321; 110 @3.165 = +16,467 (executor close).

## What worked
- **722P reversal (+29,793).** Bought the breakdown at 1.668, scaled half into the
  721 target at 2.879, and the autonomous executor closed the rest at 3.165 into
  718. Asymmetric payoff management, not prediction, produced the win.
- **Fast invalidation exit.** Cutting the 730C at 0.712 instead of averaging down
  capped the loss and freed capital for the valid setup.
- **Flat by close.** No overnight 0DTE exposure; the +5.37% was protected.

## What failed
- **730C momentum (−22,892).** The continuation thesis invalidated almost
  immediately; the stop gapped through and the leg was held past the 6%
  drawdown kill-switch. This is a genuine risk-execution failure.
- **Drawdown breach.** Intraday ~−24% exceeded the desk's 6% kill-switch. The
  result was positive *despite* this, not because risk was well controlled on
  that leg. Corrective rule: kill-switch is a hard halt (demonstrated in `--sim`).

## Why (the lesson)
On 0DTE options the **premium is the true maximum loss**; a stop is not a
guarantee. The durable control is position sizing such that a total premium loss
stays inside the risk budget, plus a hard drawdown halt. The winning day came
from cutting the loser and riding the winner — the same discipline the $2,000
playbook in RISK.md scales down to a small account.

## Reproduce
```
python agent/run.py --demo        # replays fills, reconciles to 105,369.82
python agent/run.py --sizing 2000 # small-account math
python agent/run.py --sim         # shows the drawdown kill-switch firing
```