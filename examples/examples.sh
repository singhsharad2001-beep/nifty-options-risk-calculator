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
