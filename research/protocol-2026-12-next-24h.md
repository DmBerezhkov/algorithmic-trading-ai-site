# Next 24 hours: how the range forecast on the Market page is built and checked (December 2026)

Written and committed on 26 Dec 2026 **before the percentages below were calculated**.

**What the page will say.** For each coin: the range the price is likely to cover in the next 24 hours (true on 8 days of
10), and how far it moves against a long or a short on one day in ten. Volatility only, never direction.

## Forecast

- Input: confirmed hourly candles. Variance of a 24-hour block is the sum of squared hourly log returns.
- HAR regression in logs on the last block, the mean of the last 5 and of the last 22 blocks, one set of weights for all
  coins. Blocks end at the last confirmed hour, so the forecast can be made at any time of day.
- One hour is skipped for publishing. The window is the 24 hours after it. Reference price: the open of the window.
- Range = (high - low) / reference. Against a long = (reference - low) / reference. Against a short = (high - reference) /
  reference. Each is divided by the square root of the forecast variance, and quantiles of that ratio give the
  numbers on the page: 10 %, 50 % and 90 % for the range, 90 % for the other two.
- Weights and quantiles come from 2021 to 2023 only and stay fixed. One window per coin and day, the start hour rotates
  through the day (7 hours later each day).

## Check on 2024-01-01 to 2026-12-19, 63 coins

The page is built only if all of these hold:

1. The range lands in the band in 77 to 83 % of windows, and in 75 to 85 % in each year.
2. The one-in-ten distances are reached in 8 to 12 % of windows, for longs and for shorts.
3. By fifth of the forecast level (calm to wild, relative to the coin's own median) the one-in-ten distances are reached
   in 6 to 14 % of windows.
4. The same holds for rule 1 (overall) and rule 2 on the coins of the Market page that are in the data.

The same numbers with ATR(14 days) instead of the forecast are reported for comparison.

## Known limits

HAR was picked after the 2024 to 2026 period had been used in the particle filter study, so this is a check of the
percentages, not a fresh proof that HAR is the best model. Only coins that still trade are included. The real test is the
live record on the page.
