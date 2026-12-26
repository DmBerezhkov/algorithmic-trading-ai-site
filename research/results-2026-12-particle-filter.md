# Particle filter: result (26 December 2026)

Protocol: [protocol-2026-12-particle-filter.md](protocol-2026-12-particle-filter.md), committed as 4a0c7e7 before any run.

**Verdict: passed all four rules.** It forecasts volatility, not direction. It is not a trading edge.

Chosen on 2021-2023: Gaussian noise, daily return plus daily range, phi 0.95, s 0.2; EWMA lambda 0.90.
Test: 68,229 coin-days, 63 coins, 1,083 days from 2024-01-01.

| Model | QLIKE | Filter better by | Holm p | 2024 | 2025 | 2026 | Coins where the filter is better |
|---|---|---|---|---|---|---|---|
| Particle filter | 0.391 | | | 0.384 | 0.410 | 0.379 | |
| ATR 14 | 0.520 | 24.8 % | < 0.0001 | 0.512 | 0.551 | 0.498 | 63 of 63 |
| EWMA (strongest control) | 0.471 | 16.9 % | < 0.0001 | 0.480 | 0.488 | 0.443 | 62 of 63 |
| GARCH(1,1) | 0.482 | 18.8 % | < 0.0001 | 0.531 | 0.484 | 0.428 | 58 of 63 |

Without the 10 most helpful days: 14.4 % better than EWMA, p < 0.0001. Five seeds: 0.3907 to 0.3918.
Other variants: return only 0.426, return only with Student-t 0.432, range with Student-t 0.393.

## After the test: exploratory, not part of the verdict

- Forecasts do not change when future data is removed. An independent Python version has a median ratio of 1.0007.
- Part of the gain comes from using the daily range. An EWMA of the range scores 0.440 (filter 11 % better), an EWMA of
  hourly variance 0.415 (6 % better).
- **A plain regression on hourly variance (HAR: last day, 5 days, 22 days) scores 0.379, 3 % better than the filter.**
  The difference is not significant (t 1.8), but the complex model does not beat the simple one with better data.
- Next-day stop with a 10 % touch rate set on 2021-2023: with ATR it is touched on 15 % of the calmest days and 5 % of the
  wildest; with the filter on 13 % and 8 %. The average stop is 7.6 % instead of 8.1 % at the same overall touch rate.

These checks used the test period after it was opened, so choosing between HAR and the filter needs new data.
