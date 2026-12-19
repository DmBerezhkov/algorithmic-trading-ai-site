# Strategy search protocol, round 2: hourly data (December 2026)

Written and committed on 19 Dec 2026, after round 1 (daily data, no strategy passed) and
**before the hourly data for this round was downloaded**. Every variant listed here will be
reported, whatever the result.

## Data, periods, costs

- Universe U22 from round 1: the 63 OKX USDT perpetual swaps with daily candles on or before
  2022-01-01. Hourly candles from 2021-01-01, OKX public API.
- Tuning 2021-01-01 to 2023-12-31; test 2024-01-01 to the end of the data, looked at once.
- Taker fee 0.05 % and slippage 0.05 % per side; funding 0.03 % per day pro rata for the hours
  a position is open. Stress test: all costs doubled.
- A coin trades only from 60 days after its first hourly candle.

## Families and variants (15 in total)

**E. Intraday momentum** (per coin, one trade per day at most). At hour H UTC, if the return
since 00:00 UTC is positive, buy at the open of the next hour; if negative, sell short
(long-and-short variants only). Close at 00:00 UTC. H ∈ {6, 12, 18} × {long and short, long only} = 6.

**F. Volatility breakout** (per coin, one trade per day at most). Enter when the price crosses
today's 00:00 UTC open plus (long) or minus (short) k × yesterday's high–low range, filled at that
level plus slippage; close at 00:00 UTC. k ∈ {0.3, 0.5, 0.8} × {long only, long and short} = 6.

**G. Time-of-day and day-of-week seasonality** (equal-weight basket of all tradable U22 coins).
Ranks are taken on the tuning period only.
1. Long the basket during the 4 hours of the day with the highest mean basket return.
2. Long during those 4 hours and short during the 4 hours with the lowest.
3. Long the basket on the 2 weekdays with the highest mean return.
= 3.

## Selection, testing and the bar

- Per family, the variant with the highest t-statistic on the tuning period is chosen
  (per trade for E and F; per day for G).
- The three chosen variants are tested out of sample with a one-sided t-test, Holm-corrected
  for three tests at 5 %. All 15 out-of-sample results are published.
- Same bar as round 1: significant after Holm; every test year positive; positive with doubled
  costs; positive without the two best-contributing coins (E, F); yearly return at least equal to
  the maximum drawdown; at least 180 trades (E, F).
