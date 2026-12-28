# Submission package — ForecastLeague (Builder, Intelligent Contracts, 0–500 PTS)

Status: publish + deploy 28 Des 2026 dari Rabby pengguna; belum submit Portal.
Contribution date: 28/12/2026
Contract: 0x9d65ed803a969Eb0501193bB9d9338A4540B920a
Deploy tx: 0x91dc1a41b95a862ca7995556951e7f204ac70747ee8a1d2f9f7ffc67dff80d74

Title: ForecastLeague — multi-round LLM-settled forecasting league

Notes (756/1.000 karakter):
ForecastLeague is a multi-round, no-stakes forecasting league for GenLayer: anyone creates a yes/no round with explicit resolution criteria, players lock one pick per round before the entry deadline (late entries rejected, picks unchangeable), and after the resolution time anyone settles the round with an evidence URL judged by LLM validator consensus. The verdict is enumerable and consistency-checked (Boolean resolved flag must match the yes/no/unresolved code; malformed or inconsistent verdicts revert before scoring). Correct picks earn 10 points and per-player accuracy totals accumulate permanently across rounds. No GEN is held. 11 direct tests pass, genvm-lint clean. Distinct from my PredictionPot (single two-sided pot) and escrow primitives.

Evidence:
1. GitHub Repository — https://github.com/District-X/genlayer-forecast-league
2. GenLayer Explorer Contract — https://explorer-studio.genlayer.com/address/0x9d65ed803a969Eb0501193bB9d9338A4540B920a
