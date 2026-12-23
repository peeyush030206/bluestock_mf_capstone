"""Cross-check the exported performance tables from the Day 2 cleaned prices."""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/processed"
RESULT = ROOT / "reports/local/performance"


def read(file):
    return pd.read_csv(file, dtype={"amfi_code": str}, float_precision="round_trip")


def check(actual, expected):
    np.testing.assert_allclose(actual, expected, rtol=1e-9, atol=1e-10)


def validate():
    score = read(RESULT / "fund_scorecard.csv").set_index(
        "amfi_code", verify_integrity=True
    )
    models = read(RESULT / "alpha_beta.csv").set_index(
        "amfi_code", verify_integrity=True
    )
    nav = read(SOURCE / "clean_nav.csv")
    fund = read(SOURCE / "clean_fund_master.csv").set_index("amfi_code")
    snapshot = read(SOURCE / "clean_performance.csv").set_index("amfi_code")
    indexes = (
        read(SOURCE / "clean_benchmarks.csv")
        .pivot(index="date", columns="index_name", values="close_value")
        .sort_index()
    )
    pct = np.diff(indexes.to_numpy(), axis=0) / indexes.to_numpy()[:-1]
    market = pct[:, indexes.columns.get_loc("NIFTY100")]
    design = np.column_stack([np.ones_like(market), market])
    logged = read(RESULT / "supporting/returns_computed.csv").pivot(
        index="date", columns="amfi_code", values="daily_return"
    )
    assert set(fund.index) == set(score.index) == set(models.index) and len(score) == 40
    assert score.cagr_5yr_pct.isna().all() and score.supplied_5yr_pct.notna().all()
    assert logged.shape == (1149, 40) and logged.index.equals(indexes.index[1:])
    for code, row in score.iterrows():
        path = (
            nav.loc[(nav.amfi_code == code) & (nav.is_filled == 0)]
            .sort_values("date")
            .set_index("date")
        )
        assert path.index.equals(indexes.index)
        price = path.nav.to_numpy()
        returns = np.diff(price) / price[:-1]
        check(logged[code].to_numpy(), returns)
        check(row.cagr_1yr_pct, 100 * (np.prod(1 + returns[-252:]) - 1))
        check(row.cagr_3yr_pct, 100 * np.expm1(np.log1p(returns[-756:]).sum() / 3))
        check(row.supplied_5yr_pct, snapshot.at[code, "return_5yr_pct"])
        check(row.annual_return_pct, 100 * np.expm1(np.log1p(returns).mean() * 252))
        annual_excess = 252 * returns.mean() - 0.065
        check(row.sharpe_ratio, annual_excess / np.sqrt(252 * np.var(returns, ddof=1)))
        check(
            row.sortino_ratio,
            annual_excess / np.sqrt(252 * np.var(returns[returns < 0], ddof=1)),
        )
        check(row.expense_ratio_pct, fund.at[code, "expense_ratio_pct"])
        # Use a separate linear algebra solver to verify SciPy's regression.
        intercept, beta = np.linalg.lstsq(design, returns, rcond=None)[0]
        residual = returns - design @ [intercept, beta]
        r2 = 1 - (residual @ residual) / np.sum((returns - returns.mean()) ** 2)
        model = models.loc[code]
        check(
            [
                model.intercept_daily,
                model.annual_alpha,
                model.alpha_pct,
                model.beta,
                model.r_squared,
            ],
            [intercept, intercept * 252, intercept * 25200, beta, r2],
        )
        check([row.alpha_pct, row.beta, row.r_squared], [intercept * 25200, beta, r2])
        assert model.benchmark == "NIFTY100" and model.n_returns == len(returns)
        # Walk prices once to find the worst decline and the peak that preceded it.
        peak = peak_at_loss = bottom = 0
        worst = 0.0
        for j, level in enumerate(price):
            if level >= price[peak]:
                peak = j
            change = (level - price[peak]) / price[peak]
            if change < worst:
                peak_at_loss, bottom, worst = peak, j, change
        check(row.max_drawdown_pct, 100 * worst)
        assert (
            row.peak_date == path.index[peak_at_loss]
            and row.trough_date == path.index[bottom]
        )
        regained = np.flatnonzero(price[bottom:] >= price[peak_at_loss])
        if len(regained):
            assert row.recovered_date == path.index[bottom + regained[0]]
        else:
            assert pd.isna(row.recovered_date)
        for idx in ("NIFTY50", "NIFTY100"):
            active = (returns - pct[:, indexes.columns.get_loc(idx)])[-756:]
            check(
                row["tracking_error_" + idx.lower() + "_pct"],
                100 * np.sqrt(252 * active.var(ddof=1)),
            )
    # Larger signed drawdowns are closer to zero. Reverse the ordering only for cost.
    factors = [
        score.cagr_3yr_pct,
        score.sharpe_ratio,
        score.alpha_pct,
        -score.expense_ratio_pct,
        score.max_drawdown_pct,
    ]
    ranks = np.array([rankdata(v, method="average") for v in factors])
    expected = np.array([30, 25, 20, 15, 10]) @ ((ranks - 1) / (len(score) - 1))
    check(score.score, expected)
    check(score.score_rank, rankdata(-np.round(expected, 10), method="min"))
    check(score.sharpe_rank, rankdata(-score.sharpe_ratio, method="min"))
    check(score.sortino_rank, rankdata(-score.sortino_ratio, method="min"))
    assert score.score.is_monotonic_decreasing
    paths = read(RESULT / "supporting/benchmark_comparison.csv").set_index("date")
    assert paths.columns.tolist() == list(score.index[:5]) + ["NIFTY50", "NIFTY100"]
    assert paths.index.equals(indexes.index[-757:])
    for symbol in paths:
        raw = (
            indexes[symbol]
            if symbol in indexes
            else nav[nav.amfi_code == symbol].set_index("date").nav
        )
        check(paths[symbol], 100 * raw.loc[paths.index] / raw.loc[paths.index[0]])
    print(
        "Verified every daily return, all 40 plans, OLS, downside risk, drawdowns, ranks, both tracking errors and all 7 chart paths."
    )


if __name__ == "__main__":
    validate()
