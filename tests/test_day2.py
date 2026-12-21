"""Run with python -m unittest discover -s tests after the Day 2 build."""

import sqlite3
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import etl_pipeline as etl


class RuleTests(unittest.TestCase):
    def test_nav_calendar(self):
        # Friday, an explicit missing Monday, and Tuesday. Other funds cannot supply a price.
        df = pd.DataFrame(
            {
                "amfi_code": ["000002", "000001", "000001", "000001", "000001"],
                "date": pd.to_datetime(
                    [
                        "2024-01-05",
                        "2024-01-09",
                        "2024-01-05",
                        "2024-01-08",
                        "2024-01-05",
                    ]
                ),
                "nav": [91.0, 12.0, 10.0, np.nan, 10.0],
            }
        )
        clean, cal = etl.clean_nav(df)
        self.assertEqual(clean.nav.tolist(), [10, 10, 12, 91])
        self.assertEqual(cal.nav.tolist(), [10, 10, 10, 10, 12, 91])
        self.assertEqual(cal.is_filled.tolist(), [0, 1, 1, 1, 0, 0])
        self.assertEqual(clean.daily_return.isna().sum(), 2)
        for bad in [0, -1, np.nan]:
            with self.assertRaises(ValueError):
                etl.clean_nav(df.assign(nav=[bad, 12.0, 10.0, np.nan, 10.0]))
        with self.assertRaises(ValueError):
            etl.clean_nav(df.assign(nav=[91.0, 12.0, 10.0, np.nan, 11.0]))

    def test_transactions(self):
        df = pd.DataFrame(
            {
                "transaction_type": [" sIp ", "Lump-Sum", "REDEMPTION"],
                "kyc_status": ["Verified", " pending ", "VERIFIED"],
                "amount_inr": [5, 8, 11],
            }
        )
        out = etl.clean_transactions(df)
        self.assertEqual(
            out.transaction_type.tolist(), ["SIP", "Lumpsum", "Redemption"]
        )
        self.assertEqual(out.net_inr.tolist(), [5, 8, -11])
        for name, bad in [
            ("amount_inr", 0),
            ("amount_inr", -1),
            ("kyc_status", "New"),
            ("transaction_type", "Swap"),
        ]:
            with self.assertRaises(ValueError):
                etl.clean_transactions(df.assign(**{name: bad}))
        dates = etl.parse_date(pd.Series(["21/12/2025", "2025-03-04", "04-03-2025"]))
        self.assertEqual(
            dates.dt.strftime("%Y-%m-%d").tolist(),
            ["2025-12-21", "2025-03-04", "2025-03-04"],
        )
        with self.assertRaises(ValueError):
            etl.parse_date(pd.Series(["31/02/2025"]))

    def test_performance(self):
        df = pd.DataFrame({k: [5.0, 5.0, 5.0, 5.0, 80.0] for k in etl.RETURNS})
        df["expense_ratio_pct"] = [0.09, 0.10, 1.0, 2.5, 2.51]
        df["sharpe_ratio"] = [-0.1, 0, 1, 2, 3]
        out = etl.clean_performance(df)
        self.assertEqual(out.expense_flag.tolist(), [1, 0, 0, 0, 1])
        self.assertEqual(out.negative_sharpe.tolist(), [1, 0, 0, 0, 0])
        self.assertEqual(out.return_flag.tolist(), [0, 0, 0, 0, 1])
        for bad in ["unknown", np.inf, np.nan]:
            with self.assertRaises(ValueError):
                etl.clean_performance(df.assign(return_1yr_pct=bad))


class CourseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(
            (ROOT / "data/db/bluestock_mf.db").as_uri() + "?mode=ro", uri=True
        )
        cls.raw = {
            table: pd.read_csv(
                ROOT / "data/raw" / (name + ".csv"), dtype={"amfi_code": str}
            )
            for name, _, table, _ in etl.FILES
        }

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_load(self):
        self.assertEqual(
            self.db.execute("PRAGMA integrity_check").fetchall(), [("ok",)]
        )
        self.assertEqual(self.db.execute("PRAGMA foreign_key_check").fetchall(), [])
        self.assertEqual(sum(len(z) for z in self.raw.values()), 87533)
        for _, clean, table, order in etl.FILES:
            df = pd.read_csv(
                ROOT / "data/processed" / (clean + ".csv"),
                dtype={"amfi_code": str},
                float_precision="round_trip",
            )
            stored = pd.read_sql_query(f'SELECT * FROM "{table}"', self.db)
            if table == "fact_nav":
                stored = stored.rename(columns={"nav_date": "date"})
            keys = order.split()
            self.assertEqual(len(df), len(self.raw[table]))
            pd.testing.assert_frame_equal(
                df,
                stored.sort_values(keys).reset_index(drop=True),
                check_dtype=False,
                check_exact=True,
            )
        self.assertEqual(
            self.db.execute(
                "SELECT COUNT(*), SUM(is_filled) FROM v_nav_calendar"
            ).fetchone(),
            (64320, 18320),
        )
        self.assertEqual(
            self.db.execute(
                "SELECT COUNT(*) FROM v_nav_calendar WHERE source_date > nav_date"
            ).fetchone()[0],
            0,
        )

    def test_answers_against_raw_inputs(self):
        # Recompute the business answers outside SQLite with the original course inputs.
        a, n, u, s, c, _, p, t, _, _ = self.raw.values()
        t = t.copy()
        t["net_inr"] = np.where(
            t.transaction_type == "Redemption", -t.amount_inr, t.amount_inr
        )
        t["purchases_inr"] = t.net_inr.clip(lower=0)
        t["redemptions_inr"] = -t.net_inr.clip(upper=0)
        first = p.nlargest(5, "aum_crore")[["amfi_code", "scheme_name", "aum_crore"]]
        second = (
            n.assign(month=n.date.str[:7])
            .groupby(["amfi_code", "month"])
            .nav.agg(observations="size", mean_nav_inr="mean")
            .reset_index()
        )
        third = s[["month", "sip_inflow_crore"]].copy()
        third["prior_year_crore"] = third.sip_inflow_crore.shift(12)
        third["yoy_growth_pct"] = s.yoy_growth_pct
        fourth = (
            t.groupby("state", as_index=False)
            .agg(
                transactions=("amount_inr", "size"),
                investors=("investor_id", "nunique"),
                gross_inr=("amount_inr", "sum"),
                net_inr=("net_inr", "sum"),
            )
            .sort_values(["transactions", "state"], ascending=[False, True])
        )
        fifth = a.loc[
            a.expense_ratio_pct < 1, ["amfi_code", "scheme_name", "expense_ratio_pct"]
        ].sort_values(["expense_ratio_pct", "amfi_code"])
        sixth = (
            c.loc[c.month.between("2024-04", "2025-03")]
            .groupby("category", as_index=False)
            .net_inflow_crore.sum()
            .nlargest(3, "net_inflow_crore")
        )
        seventh = (
            t.loc[t.transaction_type == "SIP"]
            .groupby(["age_group", "city_tier"])
            .amount_inr.agg(instalments="size", avg_sip_inr="mean")
            .reset_index()
        )
        top = p[
            p.return_3yr_pct.eq(p.groupby("category").return_3yr_pct.transform("max"))
        ].copy()
        top["excess_pp"] = top.return_3yr_pct - top.benchmark_3yr_pct
        eighth = top.rename(columns={"category": "sub_category"}).sort_values(
            ["sub_category", "amfi_code"]
        )[["sub_category", "amfi_code", "scheme_name", "return_3yr_pct", "excess_pp"]]
        ninth = u.loc[
            u.date == u.date.max(), ["date", "fund_house", "aum_crore", "num_schemes"]
        ].sort_values("aum_crore", ascending=False)
        tenth = (
            t.merge(
                a[["amfi_code", "category"]], on="amfi_code", validate="many_to_one"
            )
            .groupby("category", as_index=False)[
                ["purchases_inr", "redemptions_inr", "net_inr"]
            ]
            .sum()
        )
        expected = [
            first,
            second,
            third,
            fourth,
            fifth,
            sixth,
            seventh,
            eighth,
            ninth,
            tenth,
        ]
        queries = etl.query_list((ROOT / "sql/queries.sql").read_text(encoding="utf8"))
        for (ident, _, sql), ref in zip(queries, expected, strict=True):
            result = pd.read_sql_query(sql, self.db)
            tol = {"02": 0.00005001, "07": 0.005001}.get(ident, 1e-7)
            pd.testing.assert_frame_equal(
                result,
                ref.reset_index(drop=True),
                check_dtype=False,
                check_exact=False,
                rtol=0,
                atol=tol,
                obj="Query " + ident,
            )


if __name__ == "__main__":
    unittest.main()
