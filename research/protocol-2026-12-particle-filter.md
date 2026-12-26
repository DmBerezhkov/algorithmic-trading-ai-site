# Volatility forecast protocol: particle filter (December 2026)

Written and committed on 25 Dec 2026 (UTC) **before any model in it was run**. The result will be reported
whatever it is. The question comes from a viral list of "10 mathematical models" for a trading engine.

**Question.** Does a particle filter forecast the next day's volatility better than ATR, EWMA and GARCH?
Price direction and profit are not tested.

## Data

- 63 OKX USDT perpetual swaps listed before 2022 (universe U22), hourly candles from 2021-01-01 to 2026-12-19.
- Daily candles are built from the hourly ones (00:00 to 24:00 UTC). Days without 24 candles are not scored.
- Target: realised variance of the next day, the sum of its 24 squared hourly log returns. Zero-variance days are dropped.
- A coin is scored from its 121st day.
- Tuning: days up to 2023-12-31. Test: 2024-01-01 to 2026-12-19, looked at once.

## Models (all forecasts made at the daily close, from past data only)

- **ATR**: (simple mean of the true range over 14 days / close) squared.
- **EWMA** of squared daily returns, lambda from {0.90, 0.94, 0.97}, chosen on tuning.
- **GARCH(1,1)**, zero mean, Gaussian quasi-likelihood, per coin, refitted on the first of each month on all past days.
- **Particle filter** for stochastic volatility: h' = mu + phi (h - mu) + s * noise, r = exp(h/2) * e. 2,000 particles,
  systematic resampling every day. Forecast: the particle mean of exp(h'). mu per coin from past returns, refitted
  monthly. phi from {0.95, 0.97, 0.99}, s from {0.1, 0.2, 0.3, 0.4}, shared by all coins.
  Four variants: e Gaussian or Student-t with 5 degrees of freedom; daily return only, or also the daily log range,
  ln(range) ~ Normal(0.43 + h/2, 0.29). Grid point and variant are chosen on tuning.
- Every model gets one multiplicative constant, the mean of realised / forecast over all tuning coin-days.

## Loss and tests

- QLIKE: x - ln x - 1 with x = realised / forecast. Mean over coins for each day, then over days.
- Daily loss differences, one-sided t-test with Newey-West errors (10 lags), Holm-corrected for three comparisons.
- "Strongest control" is the control with the lowest loss on the test period.

## The filter passes only if all four hold on the test period

1. Loss at least 3 % lower than each control, each difference significant at 5 % after Holm.
2. Loss lower than each control in 2024, in 2025 and in 2026.
3. Loss lower than the strongest control on at least 42 of 63 coins.
4. Without the 10 days that help it most against the strongest control, the advantage over that control stays
   positive and significant at 5 %.

Also reported: all four variants, five random seeds.

## Known limits

Only coins still trading are included. The 2024 to 2026 period was already used to test trading strategies, but not
volatility forecasts. A pass would improve stop distance and position size, not create an edge.
