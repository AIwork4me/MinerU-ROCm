# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 AIwork4me
"""AS03 typed-oracle unit tests. Red lines:

  T1 cross-currency NEVER equal (¥5 vs $5 -> CURRENCY_MISMATCH)
  T2 amount equality + format tolerance (commas, full-width, trailing zeros)
  T3 sign handling (（…）, -, 负)
  T4 unit dimension (万元 vs bare -> recorded, mismatch when both assert)
  T5 bare canonical + currency-marked extraction -> FORMAT_EQ (amount exact,
     single asserted currency)
  T6 percent is a unit, not money-equal to the bare number with % dropped...
     (both-side assert required; single-side % is a unit note)
  T7 text fields strict (NFKC + ws collapse only)
  T8 non-scalar strings are not money
"""
import sys
import unittest

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1] / "missions" / "FIN012" / "lib"))

from typed_oracle import parse_money, typed_compare, compare_money  # noqa: E402


class TypedOracleTests(unittest.TestCase):
    def test_t1_cross_currency_never_equal(self):
        v = typed_compare("$5,875,665.93", "¥5,875,665.93", "total")
        self.assertEqual(v["verdict"], "CURRENCY_MISMATCH")
        v2 = typed_compare("€100.00", "$100.00", "total")
        self.assertEqual(v2["verdict"], "CURRENCY_MISMATCH")

    def test_t2_amount_format_tolerance(self):
        for exp, got in [("5,875,665.93", "¥5,875,665.93"),
                         ("5875665.93", "5,875,665.93"),
                         ("１２３４．５６", "1,234.56")]:
            v = typed_compare(exp, got, "total")
            self.assertIn(v["verdict"], ("FORMAT_EQ", "EXACT"), (exp, got, v))

    def test_t3_signs(self):
        self.assertEqual(parse_money("（1,234.56）").sign, -1)
        self.assertEqual(parse_money("-1,234.56").sign, -1)
        v = typed_compare("1,234.56", "(1,234.56)", "total")
        self.assertEqual(v["verdict"], "SIGN_MISMATCH")
        v2 = typed_compare("负500.00", "-500", "total")
        self.assertIn(v2["verdict"], ("FORMAT_EQ", "EXACT"))

    def test_t4_units(self):
        a = parse_money("500万元")
        self.assertEqual(a.unit, "万元")
        v = typed_compare("500万元", "500亿元", "total")
        self.assertEqual(v["verdict"], "UNIT_MISMATCH")
        v2 = typed_compare("500", "500万元", "total")
        self.assertIn(v2["verdict"], ("FORMAT_EQ", "EXACT"))  # unit asserted once

    def test_t5_bare_canonical_vs_marked(self):
        v = typed_compare("5,875,665.93", "¥5,875,665.93", "total")
        self.assertEqual(v["verdict"], "FORMAT_EQ")
        self.assertEqual(v["expected"]["currency"], None)
        self.assertEqual(v["extracted"]["currency"], "CNY")

    def test_t6_percent(self):
        v = typed_compare("13%", "13")
        self.assertIn(v["verdict"], ("FORMAT_EQ", "EXACT"))
        v2 = typed_compare("13%", "13%")
        self.assertEqual(v2["verdict"], "EXACT")

    def test_t7_text_strict(self):
        self.assertEqual(typed_compare("241284351733", "241284351733",
                                       "inv_no")["verdict"], "EXACT")
        self.assertEqual(typed_compare("2026-05-16", "2026-5-16",
                                       "date")["verdict"], "TEXT_MISMATCH")
        self.assertEqual(typed_compare("样例设备（苏州）虚构厂",
                                       "样例设备(苏州)虚构厂",
                                       "seller")["verdict"], "EXACT")

    def test_t8_not_money(self):
        self.assertIsNone(parse_money("样例设备"))
        self.assertIsNone(parse_money("2026-05-16"))  # date is not a scalar
        self.assertIsNone(parse_money(""))


if __name__ == "__main__":
    unittest.main(verbosity=2)
