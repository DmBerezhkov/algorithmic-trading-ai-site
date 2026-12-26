"""python3 -m unittest tests/test_margin_tiers.py"""
import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import margin_tiers as m


class Steps(unittest.TestCase):
    ROWS = [{"tier": "2", "maxSz": "3000", "mmr": "0.005", "maxLever": "100"}, {"tier": "1", "maxSz": "500", "mmr": "0.004", "maxLever": "125"}]

    def test_contracts_become_coins_and_steps_are_sorted(self):
        self.assertEqual(m.steps(self.ROWS, 0.01), [[5.0, 0.4, 125.0], [30.0, 0.5, 100.0]])

    def test_coin_reads_the_contract_and_its_steps(self):
        answers = {"public/instruments": [{"ctVal": "0.01", "ctMult": "1", "ctValCcy": "BTC", "lotSz": "0.01", "minSz": "0.01"}], "public/position-tiers": self.ROWS}
        old, m.get = m.get, lambda path, q: answers[path]
        try:
            self.assertEqual(m.coin("BTC"), {"step": 0.0001, "min": 0.0001, "tiers": [[5.0, 0.4, 125.0], [30.0, 0.5, 100.0]]})
            answers["public/instruments"][0]["ctValCcy"] = "USD"
            with self.assertRaises(ValueError):
                m.coin("BTC")
        finally:
            m.get = old

    def test_strange_answers_are_refused(self):
        for bad in ([], [{"maxSz": "5", "mmr": "0", "maxLever": "10"}], [{"maxSz": "5", "mmr": "0.02", "maxLever": "10"}, {"maxSz": "9", "mmr": "0.01", "maxLever": "10"}]):
            with self.assertRaises(ValueError):
                m.steps(bad, 1)


if __name__ == "__main__":
    unittest.main()
