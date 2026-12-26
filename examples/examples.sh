#!/bin/sh
# Example commands for the Nifty Options Risk Calculator.
# Run from the project root:  sh examples/examples.sh

set -e

echo "=== 1. Position sizing: Rs 20,000 capital, 5% risk per trade ==="
python3 -m nifty_risk size --capital 20000 --risk-percent 5 \
    --premium 120 --lot-size 25 --stop-loss 40

echo
echo "=== 2. Breakeven for a bought call ==="
python3 -m nifty_risk breakeven call --strike 26000 --premium 120

echo
echo "=== 3. Breakeven for a bought put ==="
python3 -m nifty_risk breakeven put --strike 26000 --premium 120

echo
echo "=== 4. Expiry payoff table for 1 lot (25 quantity) of the call ==="
python3 -m nifty_risk payoff call --strike 26000 --premium 120 \
    --quantity 25 --step 200

echo
echo "=== 5. Daily loss limit: Rs 2,000 day cap, Rs 1,000 lost so far ==="
python3 -m nifty_risk daily-limit --daily-max-loss 2000 \
    --losses-so-far 1000 --trades-taken 1 --per-trade-max-loss 1000

echo
echo "=== 6. Daily loss limit hit: time to stop ==="
python3 -m nifty_risk daily-limit --daily-max-loss 2000 \
    --losses-so-far 2000 --trades-taken 2 --per-trade-max-loss 1000

echo
echo "=== 7. Risk:reward: buy 120, stop 40 points, target 200 ==="
python3 -m nifty_risk risk-reward --premium 120 --stop-loss 40 \
    --target 200 --lot-size 25
