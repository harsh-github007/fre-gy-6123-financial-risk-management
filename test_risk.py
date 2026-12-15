"""Offline regression checks for the credit model and derivative identities."""
from pathlib import Path
import math
import runpy
import unittest

ROOT = Path(__file__).resolve().parent / "assignments"
cw = runpy.run_path(str(ROOT / "07-coreweave/coreweave.py"))
derivatives = runpy.run_path(str(ROOT / "04-derivatives/derivatives.py"))


class RiskChecks(unittest.TestCase):
    def test_dilution_floor_by_tranche(self):
        c = cw["COMMON"]
        floor = c["basic"] + c["rsu"]
        for p in [0.50, c["warK"], 1.70, c["optK"], c["price"]]:
            extra = sum(count * max(p - strike, 0) / p for count, strike in
                        [(c["opt"], c["optK"]), (c["war"], c["warK"])])
            self.assertAlmostEqual(cw["diluted_shares"](dict(c, price=p)), floor + extra)
        for p in [0, -1, math.nan, math.inf]:
            with self.assertRaises(ValueError):
                cw["diluted_shares"](dict(c, price=p))

    def test_break_even_endpoints_and_directions(self):
        for sign in [-1, 1]:
            for x in [0, .23, .5, 1]:
                self.assertAlmostEqual(cw["bisect"](lambda y: sign * (x-y), 0, 1), x)

    def test_invalid_break_even(self):
        for f in [lambda x: x*x+1, lambda x: math.nan, lambda x: math.inf if x == 0 else x]:
            with self.assertRaises(ValueError):
                cw["bisect"](f, -1, 1)

    def test_credit_break_even(self):
        k = cw["credit_check"]()
        for key, disc in [("pdbe", False), ("pdbd", True)]:
            self.assertAlmostEqual(cw["el_gap"](k[key], disc=disc), 0, places=12)
            self.assertAlmostEqual(k[key+"5"], 1-math.exp(-5*k[key]))

    def test_user_assumptions_reach_recoveries_and_multiples(self):
        c = dict(cw["COMMON"], price=45, cash=2500)
        base = cw["run"](cw["BASE"], c)
        expected = (base["E"] + c["D"] - c["cash"]) / base["rows"][0]["ebitda"]
        self.assertAlmostEqual(cw["market_multiple"](c), expected)
        k = cw["CREDIT"]
        hazard = -math.log1p(-k["pd5_bm"]) / 5
        check = cw["credit_check"](c)
        for key, scenario in [("elUb", "BASE"), ("elUd", "DOWN")]:
            recovery = cw["run"](cw[scenario], c)["recU"]
            self.assertAlmostEqual(check[key], hazard * (1 - recovery))

    def test_put_call_parity_and_forward_cash_flows(self):
        self.assertAlmostEqual(derivatives["q1"](premium=0)["profit_T"], 0)
        self.assertAlmostEqual(derivatives["q2"](t=0, St=100)["V_long"], 0)
        d = derivatives["q3"]()
        self.assertAlmostEqual(derivatives["q3"](p=d["implied_p"])["gap"], 0)
        for row in d["rows"]:
            self.assertAlmostEqual(row[-1], 0)


if __name__ == "__main__":
    unittest.main()
