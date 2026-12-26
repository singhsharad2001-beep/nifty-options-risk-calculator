# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/),
and versions follow [Semantic Versioning](https://semver.org/).

## [1.2.0] - Unreleased

### Added

- `risk-reward` command: compare reward at a target premium with
  risk at your stop. Shows the 1:x ratio, rupee risk/reward per lot
  (with `--lot-size`), and the win rate needed just to break even.
  Warns plainly when you risk more than you stand to make.
- `risk_reward()` library function and `RiskReward` result type.

## [1.1.0] - 2026-12-26

### Added

- `daily-limit` command: check today's losses against a daily loss
  limit. Shows remaining risk budget, percentage of the limit used,
  and how many full-risk trades are left at your per-trade cap.
  Says "STOP TRADING FOR TODAY" plainly when the limit is hit, and
  warns when the remaining budget is below your per-trade cap.
- `daily_limit()` library function and `DailyLimit` result type.
- Examples 5 and 6 in `examples/examples.sh`.
- This changelog.

## [0.1.0] - 2026-12-25

### Added

- `size` command: position sizing from capital, risk percent,
  premium, lot size and stop-loss points.
- `breakeven` command for bought calls and puts (CE/PE accepted).
- `payoff` command: expiry profit/loss table across spot prices.
- Indian digit grouping for rupee amounts (₹1,00,000.00).
- Test suite (unittest, standard library only) and examples script.
- README with plain-words formulas, roadmap and contributing guide.
- MIT licence.
