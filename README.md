# Nifty Options Risk Calculator

A small, dependency-free Python tool that helps buyers of Indian index
options (Nifty, Bank Nifty, and similar) answer five questions **before**
entering a trade:

1. **How many lots can I buy?** — position sizing from your capital and
   the percentage you are willing to lose on one trade.
2. **Where is my breakeven?** — the spot price at expiry where a bought
   call or put starts making money.
3. **What happens at expiry?** — a profit/loss table across spot prices.
4. **Should I stop trading today?** — a daily loss limit check that
   tells you your remaining risk budget, and says stop when the
   limit is hit.

5. **Is the reward worth the risk?** — a risk:reward check comparing
   your target premium with your stop, and the win rate you need just
   to break even.

Most beginner losses in options buying come from position size, not from
being wrong about direction. This tool makes the risk numbers impossible
to ignore: your risk budget, your maximum loss at the stop, and the full
premium you lose if the option expires worthless.

> **Disclaimer:** This is an educational tool, not financial advice.
> Options buying is risky — a bought option can lose its **entire
> premium**, and most bought options expire worthless. The calculations
> ignore brokerage, taxes, slippage and other charges. Do your own
> research and never trade money you cannot afford to lose.

## Requirements

- Python 3.10 or newer
- No third-party packages — standard library only

## Install

```sh
git clone https://github.com/singhsharad2001-beep/nifty-options-risk-calculator.git
cd nifty-options-risk-calculator
python3 -m nifty_risk --help
```

Optionally, install it as a `nifty-risk` command:

```sh
pip install .
nifty-risk --help
```

## Usage

### 1. Position sizing — how many lots?

You have ₹20,000 capital and will risk at most 5% (₹1,000) on one trade.
The option premium is ₹120, the lot size is 25, and you will exit if the
premium falls 40 points against you:

```sh
python3 -m nifty_risk size --capital 20000 --risk-percent 5 \
    --premium 120 --lot-size 25 --stop-loss 40
```

```text
Risk budget (5% of ₹20,000.00): ₹1,000.00
Risk per lot (40 points x 25): ₹1,000.00

Lots to buy:     1
Quantity:        25 shares
Premium outlay:  ₹3,000.00
Max loss (stop): ₹1,000.00

Remember: if the option goes to zero you lose the full premium outlay of ₹3,000.00. The stop-loss only protects you if you actually exit.
```

If even one lot risks more than your budget, the tool says so plainly
and tells you to skip the trade.

> **Note on lot size:** exchange lot sizes change from time to time.
> Always enter the current lot size shown by your broker — do not copy
> the `25` from this example blindly.

### 2. Breakeven

```sh
python3 -m nifty_risk breakeven call --strike 26000 --premium 120
python3 -m nifty_risk breakeven put  --strike 26000 --premium 120
```

```text
Bought call: strike 26000 + premium 120
Breakeven at expiry: 26120
The underlying must close above 26120 at expiry for this trade to make money (before charges).
```

### 3. Expiry payoff table

```sh
python3 -m nifty_risk payoff call --strike 26000 --premium 120 \
    --quantity 25 --spots 25600 25800 26000 26200 26400
```

```text
Bought call: strike 26000, premium 120, quantity 25, breakeven 26120

Spot at expiry  Option value  P/L per share       Total P/L
-----------------------------------------------------------
         25600             0           -120      -₹3,000.00
         25800             0           -120      -₹3,000.00
         26000             0           -120      -₹3,000.00
         26200           200             80       ₹2,000.00
         26400           400            280       ₹7,000.00

Before brokerage, taxes and other charges.
```

Without `--spots`, the table covers spot prices around the strike;
`--step` controls the gap between rows. Ready-made commands are also in
[`examples/examples.sh`](examples/examples.sh).

### 4. Daily loss limit — should you stop trading today?

Set a hard maximum loss for the day before the market opens. Say your
daily limit is ₹2,000, your per-trade cap is ₹1,000, and you have
already lost ₹1,000 in one trade:

```sh
python3 -m nifty_risk daily-limit --daily-max-loss 2000 \
    --losses-so-far 1000 --trades-taken 1 --per-trade-max-loss 1000
```

```text
Daily max loss:  ₹2,000.00
Losses so far:   ₹1,000.00 (50% of the limit, 1 trade(s) taken)
Remaining today: ₹1,000.00

You have room for 1 more full-risk trade(s) at ₹1,000.00 max loss each.
You may continue, but the next trade must risk at most ₹1,000.00 — and less if your per-trade cap is smaller.
```

When losses reach the limit, it says so plainly:

```text
STOP TRADING FOR TODAY. Your daily loss limit is hit.
Close the terminal. No revenge trade, no averaging down — protect tomorrow's capital.
```

`--losses-so-far`, `--trades-taken` and `--per-trade-max-loss` are
optional. If the remaining budget is smaller than your per-trade cap,
the tool warns you to risk at most the remaining amount — or stop —
instead of quietly raising the daily limit.

### 5. Risk:reward — is the target worth the stop?

You buy at premium ₹120, will exit if it falls 40 points (to ₹80),
and your target premium is ₹200:

```
python3 -m nifty_risk risk-reward --premium 120 --stop-loss 40 \
    --target 200 --lot-size 25
```

```
Entry premium: 120  Stop: 80  Target: 200
Risk:   40 points (₹1,000.00 per lot)
Reward: 80 points (₹2,000.00 per lot)

Risk:reward = 1:2
Your target must hit about 33% of the time just to break even (before charges).
```

If the ratio is worse than 1:1 — you risk more than you stand to
make — the tool says so plainly.

## The formulas, in plain words

- **Risk budget** = capital × risk % ÷ 100.
  ₹20,000 × 5% = ₹1,000 you may lose on this trade.
- **Risk per lot** = stop-loss points × lot size.
  40 points × 25 = ₹1,000 risk for one lot.
- **Lots** = risk budget ÷ risk per lot, rounded **down** to whole lots.
  Rounding down is the point: you never risk more than your budget.
- **Premium outlay** = premium × quantity. This is the most you can
  lose, because a bought option cannot go below zero.
- **Breakeven (call)** = strike + premium. **Breakeven (put)** =
  strike − premium.
- **Payoff at expiry (call)** = max(spot − strike, 0) − premium, per
  share. **Payoff (put)** = max(strike − spot, 0) − premium.
- **Risk:reward** = (target premium − entry premium) ÷ stop-loss
  points. Breakeven win rate = 100 ÷ (1 + ratio). At 1:2 you must
  win about 33% of the time just to break even, before charges.

- **Remaining daily budget** = daily max loss − losses so far today.
  When it reaches zero, trading stops for the day. Full-risk trades
  left = remaining budget ÷ per-trade cap, rounded **down**.

## Use it as a library

```python
from nifty_risk import position_size, breakeven, payoff_table, daily_limit, risk_reward

size = position_size(capital=20000, risk_percent=5, premium=120,
                     lot_size=25, stop_loss_points=40)
print(size.lots, size.max_loss)          # 1 1000.0

print(breakeven("call", strike=26000, premium=120))   # 26120.0

for row in payoff_table("put", strike=26000, premium=120,
                        spots=[25600, 26000, 26400], quantity=25):
    print(row.spot, row.total_pnl)

today = daily_limit(daily_max_loss=2000, losses_so_far=1000,
                    trades_taken=1, per_trade_max_loss=1000)
print(today.remaining_budget, today.limit_hit)   # 1000.0 False

rr = risk_reward(entry_premium=120, stop_loss_points=40,
                 target_premium=200, lot_size=25)
print(rr.ratio, rr.breakeven_win_rate_percent)   # 2.0 33.33...
```

## Tests

```sh
python3 -m unittest discover -s tests -v
```

## Roadmap

- [x] Daily loss limit helper (stop trading after a set daily loss) — added in v1.1
- [ ] Risk:reward check with a target premium
- [ ] Charges estimator (brokerage, STT, exchange fees) — clearly
      labelled as an estimate
- [ ] Spreads: bull call / bear put payoff and max loss
- [ ] Hindi language option for CLI messages
- [ ] A simple web version for phone use

## Contributing

Issues and pull requests are welcome — especially from other Indian
options traders. Good first contributions: a test case, a clearer error
message, or one roadmap item.

1. Fork the repository and create a branch.
2. Make your change, keeping the code standard-library only.
3. Add or update tests, and run
   `python3 -m unittest discover -s tests -v`.
4. Open a pull request describing what changed and why.

Please keep the educational tone: this project teaches risk management,
it does not give trade tips or recommendations.

## License

[MIT](LICENSE) © 2026 Sharad Singh
