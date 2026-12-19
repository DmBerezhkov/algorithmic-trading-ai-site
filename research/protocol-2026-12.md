# Strategy search protocol, December 2026

Written and committed on 19 Dec 2026, **before the data for this search was downloaded**.
The commit time on GitHub is the proof. Every variant listed here will be reported,
whatever the result.

## Why a new search

Earlier candidates (daily rotation R7, ROT14, the 1-hour breakout BRK55, a 30-day rotation)
were tested on six hand-picked coins and did not hold up when NEAR and SUI were removed or
when more coins were added. This search therefore starts from the whole market, not from six coins.

## Data

- Every OKX USDT-margined perpetual swap that is live when the data is downloaded,
  excluding stablecoins and tokenised stocks or commodities.
- Daily candles (UTC days), full history, from the OKX public API.
- Main universe **U22**: coins with daily candles on or before 2022-01-01.
  Results are also reported for **ALL** (every coin, from 60 days after its listing).
- Known bias: delisted coins are missing (survivorship). It flatters long-only results,
  so long-only variants need a larger margin to count.

## Periods

- Tuning: 2021-01-01 to 2023-12-31. Test (out of sample): 2024-01-01 to the end of the data.
- A variant is chosen on the tuning period only; the test period is looked at once.

## Costs

- Taker fee 0.05 % and slippage 0.05 % per side.
- Funding 0.03 % per day charged on every open position, long or short (conservative).
- Stress test: all costs doubled.

## Families and variants (21 in total)

**A. Daily channel trend** (per coin, trades in R). Enter on a close above the N-day high
(long) or below the N-day low (short); initial stop 2 × ATR(14); exit on a close beyond the
opposite N/2-day channel or at the stop. N ∈ {20, 55, 100} × {long only, long and short} = 6.

**B. Cross-sectional momentum** (portfolio). Every Monday 00:00 UTC rank coins by return over
L days, skipping the last day; weights inverse to ATR(14) %, gross exposure 1.
L ∈ {7, 30, 90} × {long top 20 % and short bottom 20 %, long top 20 % only} = 6.

**C. BTC regime + leaders** (portfolio). Every Monday hold the 5 coins with the best L-day
return, equal risk, only while BTC closes above its S-day average, otherwise cash.
L ∈ {14, 30} × S ∈ {50, 100, 200} = 6.

**D. Short-term reversal** (portfolio, market neutral). Long the bottom 20 % and short the top
20 % by L-day return. Daily rebalance with L ∈ {1, 3}; weekly rebalance with L = 7. = 3.

## Selection and testing

- In each family the variant with the highest t-statistic on the tuning period is chosen
  (mean R per trade for A; mean weekly net return for B, C, D).
- The four chosen variants are tested out of sample with a one-sided t-test (mean > 0),
  Holm-corrected for four tests at 5 %. All 21 out-of-sample results are published as well.

## What counts as a candidate worth showing and using

All of these, out of sample, on U22:

1. Significant after the Holm correction.
2. Every calendar year in the test period positive.
3. Still positive with doubled costs.
4. Still positive with the two coins that contributed most removed.
5. Annual return at least equal to the maximum drawdown (so it can be sized to a 5 %
   drawdown limit and still earn something).
6. For family A: at least 180 trades.

A candidate that passes goes to the public paper record for at least six months before any
real money. A family that fails is published as a negative result.
