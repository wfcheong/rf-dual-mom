# Strategy — SPY 0DTE Momentum / Reversal (`spy_momentum_reversal_0dte`)

## Thesis
SPY's final contest session (2026-11-27, half day, close 13:00 ET) was traded as a
two-stage directional read on the underlying, expressed through 0DTE SPY options:

- **Stage A — Momentum continuation (long calls).** Above the long-invalidation
  level **725.5**, the read was continuation higher; the vehicle was the **730C**.
- **Stage B — Breakdown / reversal (long puts).** Once price lost the short-break
  level **724.6**, the read flipped to a downside reversal; the vehicle was the
  **722P**, targeting **721.0** (half off) then **718.0** (flat).

## Edge
The edge was not prediction accuracy but **asymmetric payoff management** on 0DTE
premium: cut the invalidated leg fast, and let the working leg run into predefined
targets with a partial scale-out. The winning leg (722P) was bought at 1.668 and
exited at 2.879 / 3.165 — a +73% / +90% move on premium — while the losing leg was
closed rather than averaged.

## Levels (from `agent/config.json`)
| Parameter | Value | Meaning |
|---|---|---|
| long_invalidation | 725.5 | long thesis dead below this |
| short_break | 724.6 | breakdown trigger for puts |
| short_invalidation | 726.5 | reversal dead above this |
| short_target_half | 721.0 | scale out 50% |
| short_target_flat | 718.0 | close remainder |
| option_stop_loss_pct | 50 | premium stop (advisory, see RISK) |
| option_price band | 0.8 – 2.0 | only trade liquid, cheap premium |

## Invalidation discipline
Every entry has a written invalidation level **before** the order. When price
crosses it, the position is closed — no averaging down, no "it'll come back."
This is the single rule that turned a -22,892 losing leg into a net +6,270 day:
the loss was capped by exiting, and the next, valid setup was taken in full.

## What this strategy is NOT
It is not a high-win-rate system. On 0DTE options the premium is the true maximum
loss and a stop order is **not** a guarantee (it can gap through). The design
therefore sizes each trade so that even a total premium loss stays inside the
account's risk budget. See `RISK.md`.