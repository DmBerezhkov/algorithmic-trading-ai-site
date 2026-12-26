# Next 24 hours: result of the check (26 December 2026)

Protocol: [protocol-2026-12-next-24h.md](protocol-2026-12-next-24h.md), committed as df56521 before the percentages were
calculated. Code: [code/next-24h/calibrate.py](code/next-24h/calibrate.py).

**All four rules hold, so the forecast goes on the Market page.** It is about the size of the move, not its direction, and
it is not a trading edge.

68,229 windows of 24 hours, 63 coins, 2024-01-01 to 2026-12-19. Settings come from 2021 to 2023.

| | Aim | All | 2024 | 2025 | 2026 | Calm to wild, by fifth | 10 page coins |
|---|---|---|---|---|---|---|---|
| Range inside the band | 80 % | 80.6 % | 79.3 % | 81.8 % | 80.7 % | 81.8, 80.6, 81.6, 79.9, 79.0 % | 78.6 % |
| 1-in-10 distance reached, against a long | 10 % | 11.0 % | 12.4 % | 10.7 % | 9.9 % | 13.3, 12.6, 10.9, 9.7, 8.6 % | 11.4 % |
| 1-in-10 distance reached, against a short | 10 % | 8.5 % | 8.8 % | 7.7 % | 9.2 % | 10.6, 9.2, 7.4, 6.9, 8.4 % | 9.1 % |

The same construction on ATR(14 days) also reaches 80.6 % overall, but its band is wider (9.3 % of the price instead of
8.3 %), its typical miss is larger (38 % instead of 33 %), and its 1-in-10 distance for longs is reached on 15.7 % of the
calmest and 5.8 % of the wildest windows.

## Weak points

- The percentages are an average over coins. Per coin the band held in 75 % (BTC) to 82.5 % (NEAR) of windows.
- BNB and SUI were not in the data. A check after the fact on Binance candles for 2024 to 2026 gave 77.6 % and 82.3 %.
- 68,229 windows are not 68,229 independent tests: coins move together, and neighbouring windows can overlap by some hours.
  The open record of new forecasts has to confirm the result.
- For the same reason a stormy or unusually quiet week can push many coins out of the band at once.
