# ForecastLeague — multi-round forecasting league for GenLayer

A season-long accuracy leaderboard without money: anyone creates a
yes/no round with explicit resolution criteria, players lock one pick
per round before the entry deadline, and after the resolution time
anyone submits an evidence URL that GenLayer validators settle by LLM
consensus. Correct picks earn 10 points; per-player totals (points,
correct, wrong, rounds played) accumulate permanently across rounds.

Lifecycle: `create_round` → `enter_round` (one locked pick, entries
after the deadline rejected) → `resolve_round` (evidence URL, LLM
verdict). The verdict payload is enumerable and consistency-checked:
a Boolean `resolved` flag plus a code (`yes` / `no` / `unresolved`),
where resolved must be true exactly when the code is `yes` or `no`;
malformed or inconsistent verdicts revert before any score moves.
An unresolved round scores nobody.

No GEN is held — distinct from PredictionPot (single two-sided pot)
and the escrow primitives (paid work). The only asset is a trustworthy
score.

Tests: `PYTHONPATH=. pytest tests/direct/ -v` — 11 direct-mode tests.
Lint: `genvm-lint check contracts/forecast_league.py` — passed, 8 methods.

Author: Malaka (District-X), Dec 2026. Network: GenLayer Studio (61999).

Deployment: not yet deployed — pending author approval (deploy from
author wallet via CLI `--wallet browser`).

## Deployment

- Network: GenLayer Studio (studionet)
- Contract: `0x9d65ed803a969Eb0501193bB9d9338A4540B920a`
- Deploy tx: `0x91dc1a41b95a862ca7995556951e7f204ac70747ee8a1d2f9f7ffc67dff80d74`
- Explorer: https://explorer-studio.genlayer.com/address/0x9d65ed803a969Eb0501193bB9d9338A4540B920a
