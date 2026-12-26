"""python3 -m unittest tests/test_next24h.py"""
import copy, math, random, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import next24h as n

H, NOW = n.HOUR, 1_798_243_560_000 // n.HOUR * n.HOUR + 43 * 60_000      # an hour and 43 minutes


def series(seed, last, hours=1400):
    r, p, k = random.Random(seed), 100.0, {}
    for i in range(hours, 0, -1):
        o = p
        p *= math.exp(r.gauss(0, 0.008))
        k[last - i * H] = (o, max(o, p) * 1.002, min(o, p) * 0.998, p)
    return k


def world(now, extra=0):
    last = now // H * H
    return {c: {t: v for t, v in series(c, NOW // H * H + 100 * H, 1500).items() if t < last} for c in n.COINS}


class Next24h(unittest.TestCase):
    def test_window_opens_after_publishing(self):
        for m in range(0, 60):
            now = NOW // H * H + m * 60_000
            self.assertGreaterEqual(n.window_start(now) - now, 10 * 60_000)
            self.assertLess(n.window_start(now) - now, 70 * 60_000 + 1)

    def test_future_candles_do_not_change_a_forecast(self):
        k = series(1, NOW // H * H)
        end = max(k) - 100 * H
        cut = {t: v for t, v in k.items() if t < end}
        self.assertEqual(n.forecast(k, end), n.forecast(cut, end))
        self.assertIsNotNone(n.forecast(cut, end))

    def test_missing_hour_gives_no_forecast(self):
        k = series(1, NOW // H * H)
        end = max(k) + H
        del k[end - 50 * H]
        self.assertIsNone(n.forecast(k, end))

    def test_log_keeps_forecasts_and_adds_outcomes_once(self):
        page, log = n.build(world(NOW), NOW, [])
        self.assertEqual(len(log), 1)
        self.assertEqual(page["record"]["scored"], 0)
        first = copy.deepcopy(log[0])
        page, log = n.build(world(NOW + 4 * H), NOW + 4 * H, log)
        self.assertEqual(len([e for e in log if e["made"][:10] == first["made"][:10]]), 1)
        later = NOW + 30 * H
        page, log = n.build(world(later), later, log)
        self.assertEqual(page["record"]["scored"], len(n.COINS))
        for c, f in first["coins"].items():
            for key, v in f.items():
                self.assertEqual(log[0]["coins"][c][key], v)
            self.assertIn("range", log[0]["coins"][c])
        self.assertEqual(sum(x["record"]["scored"] for x in page["coins"]), page["record"]["scored"])
        live = [p for p in page["coins"][0]["past"] if p["live"]]
        self.assertEqual(len(live), 1)
        self.assertEqual(live[0]["range"], log[0]["coins"][page["coins"][0]["coin"]]["range"])

    def test_late_candles_are_reported(self):
        data = world(NOW)
        c = n.COINS[0]
        data[c] = {t: v for t, v in data[c].items() if t < NOW - 6 * H}
        page, _ = n.build(data, NOW, [])
        self.assertNotIn(c, [x["coin"] for x in page["coins"]])
        self.assertTrue(any(e.startswith(c + ":") for e in page["errors"]))


if __name__ == "__main__":
    unittest.main()
