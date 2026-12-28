# Submission package — ForecastLeague (Builder, Intelligent Contracts, 0–500 PTS)

Status: DRAFT terbangun lokal 28 Des 2026 — belum publish GitHub, belum
deploy, belum submit Portal. Menunggu persetujuan pengguna.
Contribution date: (diisi saat deploy, format dd/mm/yyyy — sebutkan ke
pengguna sebelum form disentuh)

Title: ForecastLeague — multi-round LLM-settled forecasting league

Notes (756/1.000 karakter):
ForecastLeague is a multi-round, no-stakes forecasting league for GenLayer: anyone creates a yes/no round with explicit resolution criteria, players lock one pick per round before the entry deadline (late entries rejected, picks unchangeable), and after the resolution time anyone settles the round with an evidence URL judged by LLM validator consensus. The verdict is enumerable and consistency-checked (Boolean resolved flag must match the yes/no/unresolved code; malformed or inconsistent verdicts revert before scoring). Correct picks earn 10 points and per-player accuracy totals accumulate permanently across rounds. No GEN is held. 11 direct tests pass, genvm-lint clean. Distinct from my PredictionPot (single two-sided pot) and escrow primitives.

Evidence (akan dipakai sesudah publish + deploy):
1. GitHub Repository — https://github.com/District-X/genlayer-forecast-league (belum dibuat)
2. GenLayer Explorer Contract — https://explorer-studio.genlayer.com/address/<alamat kontrak sesudah deploy dari Rabby pengguna>
