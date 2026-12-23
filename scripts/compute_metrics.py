"""Bluestock • Fund performance analytics. Run this script or the stand-alone notebook."""

import re
from pathlib import Path
from zipfile import ZipFile

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import linregress

YEAR = 252
RF = 0.065
WINDOW = 3 * YEAR
INDICES = ["NIFTY50", "NIFTY100"]
FILES = {
    "master": ("clean_fund_master.csv", "01_fund_master.csv"),
    "nav": ("clean_nav.csv", "02_nav_history.csv"),
    "snapshot": ("clean_performance.csv", "07_scheme_performance.csv"),
    "index": ("clean_benchmarks.csv", "10_benchmark_indices.csv"),
}


def load_inputs(base):
    """Use one complete set of four inputs. Never mix versions."""
    roots = [base, base.parent] if base.name in {"notebooks", "scripts"} else [base]
    for root in roots:
        for folder in [root / "data/processed", root]:
            if all((folder / names[0]).is_file() for names in FILES.values()):
                return (
                    {
                        k: pd.read_csv(folder / v[0], dtype={"amfi_code": str})
                        for k, v in FILES.items()
                    },
                    "Day 2 CSV files",
                    root,
                )
        for n, archive in enumerate(["Bluestock_Day2_Submission.zip", "Datasets.zip"]):
            if not (root / archive).is_file():
                continue
            data = {}
            with ZipFile(root / archive) as z:
                for key, names in FILES.items():
                    matches = [p for p in z.namelist() if p.endswith(names[n])]
                    if len(matches) != 1:
                        raise ValueError(f"Expected one copy of {names[n]} in {archive}")
                    with z.open(matches[0]) as f:
                        data[key] = pd.read_csv(f, dtype={"amfi_code": str})
            return data, archive, root
    raise FileNotFoundError(
        "Place Bluestock_Day2_Submission.zip or Datasets.zip beside the notebook, or use the Day 2 project folder."
    )


def series_matrix(frame, id_col, value_col):
    table = frame.copy()
    table["date"] = pd.to_datetime(table["date"], format="%Y-%m-%d", errors="raise")
    wide = table.pivot(index="date", columns=id_col, values=value_col).sort_index().astype(float)
    if wide.index.hasnans or not np.isfinite(wide.to_numpy()).all() or (wide <= 0).any().any():
        raise ValueError(f"Invalid dates, gaps or non-positive {value_col} values")
    return wide


def verify_inputs(data):
    funds = data["master"].set_index("amfi_code", verify_integrity=True).sort_index()
    snapshot = data["snapshot"].set_index("amfi_code", verify_integrity=True).sort_index()
    history = data["nav"]
    if "is_filled" in history:
        history = history.loc[history["is_filled"] == 0]
    prices = series_matrix(history, "amfi_code", "nav")
    bench = series_matrix(data["index"], "index_name", "close_value")[INDICES]
    if not (
        funds.index.equals(prices.columns)
        and funds.index.equals(snapshot.index)
        and funds.scheme_name.equals(snapshot.scheme_name)
        and len(funds) == 40
    ):
        raise ValueError("The scheme identities do not match across all 40 plans.")
    if not prices.index.equals(bench.index) or len(prices) <= WINDOW:
        raise ValueError("Check benchmark alignment and three-year price coverage.")
    if not np.isfinite(funds.expense_ratio_pct).all():
        raise ValueError("Missing expense ratio")
    return funds, prices, bench, snapshot


def main():
    base = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
    data, source, root = load_inputs(base)
    funds, prices, bench, snapshot = verify_inputs(data)
    out = root / "reports/local/performance" if (root / "notebooks").is_dir() else root
    extra = out / "supporting"
    extra.mkdir(exist_ok=True, parents=True)
    print(f"Source • {source}")
    print(f"{len(funds)} plans | {prices.size:,} NAVs | {len(prices):,} shared dates")
    print(f"{prices.index.min():%d %b %Y} to {prices.index.max():%d %b %Y}")

    daily = prices.div(prices.shift(1)).sub(1).iloc[1:]
    market = bench.div(bench.shift(1)).sub(1).iloc[1:]
    n = len(daily)
    assert np.isfinite(daily.to_numpy()).all() and daily.gt(-1).all().all()
    np.testing.assert_allclose((1 + daily).prod(), prices.iloc[-1] / prices.iloc[0], rtol=1e-11)
    annual = (1 + daily).prod() ** (YEAR / n) - 1

    dist = daily.describe(percentiles=[0.01, 0.5, 0.99]).T
    dist["negative_days"] = daily.lt(0).sum()
    dist["abs_move_above_10pct"] = daily.abs().gt(0.10).sum()
    assert dist["count"].eq(n).all() and dist["std"].gt(0).all()
    all_r = daily.to_numpy().ravel()
    print(
        f"{daily.size:,} returns | {n:,} per plan | {np.sum(np.abs(all_r) > 0.10):,} moves above 10% in magnitude"
    )
    print(
        f"Median {np.median(all_r):.3%} | 1st to 99th percentile {np.percentile(all_r, 1):.2%} to {np.percentile(all_r, 99):.2%}"
    )
    print(f"Daily range {all_r.min():.2%} to {all_r.max():.2%}")

    def trailing_cagr(levels, years):
        steps = years * YEAR
        if len(levels) <= steps:
            return pd.Series(np.nan, index=levels.columns)
        return (levels.iloc[-1] / levels.iloc[-steps - 1]) ** (1 / years) - 1

    growth = pd.DataFrame({f"cagr_{y}yr_pct": 100 * trailing_cagr(prices, y) for y in [1, 3, 5]})
    growth["supplied_5yr_pct"] = snapshot.return_5yr_pct
    growth["five_year_status"] = (
        "Computed" if n >= 5 * YEAR else f"Insufficient history ({n} of {5 * YEAR} returns)"
    )
    growth["annual_return_pct"] = 100 * annual
    for years in (1, 3, 5):
        steps = YEAR * years
        period = (
            f"{prices.index[-steps - 1]:%d %b %Y} to {prices.index[-1]:%d %b %Y}"
            if n >= steps
            else f"short by {steps - n} daily returns"
        )
        print(f"{years}Y | {steps:,} changes | {period}")

    sigma = daily.std(ddof=1)
    negative = daily.where(daily < 0)
    downside = negative.std(ddof=1)
    assert (negative.count() > 1).all() and (downside > 0).all()
    excess = daily.mean() - RF / YEAR
    risk = pd.DataFrame(
        {
            "annual_volatility_pct": 100 * sigma * np.sqrt(YEAR),
            "negative_days": negative.count(),
            "negative_day_std_pct": 100 * downside,
            "sharpe_ratio": excess / sigma * np.sqrt(YEAR),
            "sortino_ratio": excess / downside * np.sqrt(YEAR),
        }
    )
    for metric in ("sharpe", "sortino"):
        risk[metric + "_rank"] = (
            risk[metric + "_ratio"].rank(ascending=False, method="min").astype(int)
        )
    print(
        f"{(risk.sharpe_ratio < 0).sum()} plans have a negative Sharpe ratio in the NAV history."
    )
    print(
        f"The supplied performance snapshot has {(snapshot.sharpe_ratio < 0).sum()} negative values."
    )

    def regression(code):
        fit = linregress(market["NIFTY100"], daily[code])
        return {
            "amfi_code": code,
            "benchmark": "NIFTY100",
            "n_returns": n,
            "first_return_date": daily.index[0],
            "as_of_date": daily.index[-1],
            "intercept_daily": fit.intercept,
            "annual_alpha": fit.intercept * YEAR,
            "alpha_pct": fit.intercept * YEAR * 100,
            "beta": fit.slope,
            "r_squared": fit.rvalue**2,
            "slope_p_value": fit.pvalue,
            "slope_std_error": fit.stderr,
        }

    ols = pd.DataFrame([regression(code) for code in daily]).set_index("amfi_code")
    ols.insert(0, "scheme_name", funds.scheme_name)
    ols["alpha_rank"] = ols.alpha_pct.rank(method="min", ascending=False).astype(int)
    print(
        f"Highest R² = {ols.r_squared.max():.6f}, explaining {ols.r_squared.max():.3%} of daily variation."
    )
    print(f"Betas range from {ols.beta.min():.4f} to {ols.beta.max():.4f}.")

    underwater = prices.div(prices.cummax()).sub(1)

    def worst_period(code):
        series = prices[code]
        trough = underwater[code].idxmin()
        high = series.loc[:trough].max()
        peak = series.loc[:trough][series.loc[:trough] == high].index[-1]
        recovery = series.loc[trough:][series.loc[trough:] >= high].first_valid_index()
        return {
            "amfi_code": code,
            "max_drawdown_pct": 100 * underwater.at[trough, code],
            "peak_date": peak,
            "trough_date": trough,
            "recovered_date": recovery,
        }

    draw = pd.DataFrame([worst_period(code) for code in prices]).set_index("amfi_code")
    worst = draw.max_drawdown_pct.idxmin()
    print(
        f"Largest decline • {funds.at[worst, 'scheme_name']} | {draw.at[worst, 'max_drawdown_pct']:.2f}%"
    )
    print(f"{draw.at[worst, 'peak_date']:%d %b %Y} to {draw.at[worst, 'trough_date']:%d %b %Y}")
    print(
        f"{draw.recovered_date.isna().sum()} plans had not regained their peak by the final date."
    )

    weights = {
        "cagr_3yr_pct": 30,
        "sharpe_ratio": 25,
        "alpha_pct": 20,
        "expense_ratio_pct": 15,
        "max_drawdown_pct": 10,
    }
    identity = [
        "scheme_name",
        "fund_house",
        "category",
        "sub_category",
        "plan",
        "expense_ratio_pct",
    ]
    score = (
        funds[identity]
        .join(growth)
        .join(risk)
        .join(ols[["alpha_pct", "beta", "r_squared"]])
        .join(draw)
    )
    assert sum(weights.values()) == 100 and np.isfinite(score[list(weights)].to_numpy()).all()
    points = []
    for name, weight in weights.items():
        values = score[name].abs() if name == "max_drawdown_pct" else score[name]
        smaller_is_better = name in {"expense_ratio_pct", "max_drawdown_pct"}
        rank = values.rank(ascending=smaller_is_better, method="average")
        key = "points_" + name
        score[key] = weight * (len(score) - rank) / (len(score) - 1)
        points.append(key)

    score["score"] = score[points].sum(axis=1).round(10)
    score["score_rank"] = score.score.rank(method="min", ascending=False).astype(int)
    score = score.sort_values(["score", "amfi_code"], ascending=[False, True])
    score.insert(0, "position", np.arange(1, len(score) + 1))
    score["as_of_date"] = prices.index[-1]
    score["n_returns"] = n
    top = score.index[:5].tolist()
    print(f"Highest score • {score.iloc[0].scheme_name} | {score.iloc[0].score:.2f} points")
    print(
        f"Highest 3Y CAGR • {funds.loc[growth.cagr_3yr_pct.idxmax(), 'scheme_name']} | {growth.cagr_3yr_pct.max():.2f}%"
    )

    def extremes(group_col):
        by = score.groupby(group_col, sort=True)
        return pd.DataFrame(
            {
                "plans": by.size(),
                "highest_plan": by.scheme_name.first(),
                "high_score": by.score.first(),
                "lowest_plan": by.scheme_name.last(),
                "low_score": by.score.last(),
            }
        )

    category_pairs = extremes("category")
    sub_pairs = extremes("sub_category")

    levels = prices[top].join(bench[INDICES]).iloc[-(WINDOW + 1) :]
    indexed = levels.div(levels.iloc[0]).mul(100)
    te_fields = []
    for idx in INDICES:
        active = daily.iloc[-WINDOW:].sub(market[idx].iloc[-WINDOW:], axis=0)
        key = "tracking_error_" + idx.lower() + "_pct"
        te_fields.append(key)
        score[key] = active.std(ddof=1) * np.sqrt(YEAR) * 100
    score["tracking_start_date"] = indexed.index[0]
    score["tracking_n_returns"] = WINDOW
    print(
        f"Benchmark window • {indexed.index[0]:%d %b %Y} to {indexed.index[-1]:%d %b %Y} | {WINDOW} daily changes"
    )

    def chart(lines, funds, target):
        """Direct labels identify each series while keeping the time paths readable."""
        ink, slate = "#122C47", "#465D74"
        colors = ["#007C74", "#4059C4", "#A63677", "#AC6400", "#0087BE", "#4C596A", "#202B44"]
        styles = ["-"] * 5 + [(0, (2, 2)), (0, (6, 2))]
        fig = plt.figure(figsize=(15.6, 8.5), facecolor="white")
        ax = fig.add_axes([0.061, 0.186, 0.61, 0.615])
        fig.text(
            0.966,
            0.932,
            "DAY 4    /    BENCHMARK COMPARISON",
            ha="right",
            fontsize=10.5,
            weight="bold",
            color=slate,
        )
        fig.text(
            0.061,
            0.932,
            "BLUESTOCK    /    FUND PERFORMANCE",
            fontsize=11,
            weight="bold",
            color="#00756D",
        )
        fig.text(
            0.061,
            0.862,
            "Growth of 100 over three trading years",
            size=26,
            weight="bold",
            color=ink,
        )
        fig.text(
            0.061,
            0.814,
            f"Five highest-scoring plans and two Nifty indices    |    {lines.index[0]:%d %b %Y} to {lines.index[-1]:%d %b %Y}",
            color=slate,
            size=13,
        )
        ax.set_xlim(lines.index[0], lines.index[-1])
        lo = np.floor((lines.min().min() - 8) / 20) * 20
        hi = np.ceil((lines.max().max() + 12) / 20) * 20
        ax.set_ylim(lo, hi)
        ax.set_yticks(np.arange(np.ceil(lo / 25) * 25, hi, 25))
        ax.set_xticks([lines.index[0] + pd.DateOffset(months=i) for i in range(0, 31, 6)])
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
        ax.tick_params(axis="both", labelsize=10.5, length=0, pad=9, colors=slate)
        ax.spines[:].set_visible(False)
        ax.grid(axis="y", color="#DBE4ED", lw=0.8)
        ax.axhline(100, ls="--", color="#7F95A9", lw=1)
        ax.set_axisbelow(True)
        end = lines.iloc[-1].sort_values(ascending=False)
        label_y = {}
        previous = hi + 10
        for col, value in end.items():
            label_y[col] = min(value, previous - 13.2)
            previous = label_y[col]
        for i, col in enumerate(lines):
            c = colors[i]
            ax.plot(
                lines.index,
                lines[col],
                lw=1.65 if i < 5 else 1.9,
                color=c,
                ls=styles[i],
                alpha=0.97,
            )
            ax.scatter(
                lines.index[-1],
                end[col],
                s=39,
                c=c,
                zorder=6,
                clip_on=False,
                edgecolors="white",
                linewidths=0.8,
            )
            name = {"NIFTY50": "Nifty 50", "NIFTY100": "Nifty 100"}.get(col)
            if name is None:
                name = re.split(r" - (?:Regular|Direct)", funds.at[col, "scheme_name"])[
                    0
                ].removesuffix(" Fund")
            trans = ax.get_yaxis_transform()
            ax.plot(
                [1.005, 1.036, 1.05],
                [end[col], label_y[col], label_y[col]],
                color=c,
                lw=1.15,
                clip_on=False,
                transform=trans,
            )
            ax.text(
                1.060,
                label_y[col],
                name,
                transform=trans,
                color=c,
                weight="bold",
                va="center",
                size=10.2,
            )
            ax.text(
                1.485,
                label_y[col],
                f"{end[col]:.2f}",
                transform=trans,
                ha="right",
                va="center",
                size=11,
                weight="bold",
                color=ink,
            )
        fig.text(0.708, 0.785, "SERIES", color=slate, weight="bold", size=9.5)
        fig.text(0.967, 0.785, "END VALUE", ha="right", color=slate, weight="bold", size=9.5)
        fig.add_artist(plt.Line2D([0.061, 0.966], [0.116, 0.116], lw=1.1, color="#CDD9E5"))
        fig.text(
            0.061,
            0.074,
            "Each series starts at 100. The five selected funds are regular growth plans. Index lines are dashed.",
            color=ink,
            size=11.2,
        )
        fig.text(
            0.061,
            0.036,
            "Peeyush Kandale    /    756 daily changes    /    Bluestock training data with simulated price paths",
            color=slate,
            size=10,
        )
        fig.savefig(target, dpi=175, facecolor="white")
        plt.close(fig)

    chart(indexed, funds, out / "benchmark_chart.png")

    assert len(score) == len(ols) == 40 and score.index.is_unique
    assert score.score.between(0, 100).all() and score.score.is_monotonic_decreasing
    np.testing.assert_allclose(score[points].sum(axis=1), score.score, atol=1e-9)
    np.testing.assert_allclose(indexed.iloc[0], 100)
    np.testing.assert_allclose(
        indexed.iloc[-1][top] / 100, (1 + score.loc[top, "cagr_3yr_pct"] / 100) ** 3
    )
    assert (draw.peak_date <= draw.trough_date).all()
    assert (draw.recovered_date.isna() | (draw.recovered_date >= draw.trough_date)).all()
    assert np.isfinite(score[te_fields].to_numpy()).all()
    if n < YEAR * 5:
        assert score.cagr_5yr_pct.isna().all()
    x = market.NIFTY100
    manual_slope = (
        daily.sub(daily.mean()).mul(x - x.mean(), axis=0).sum() / ((x - x.mean()) ** 2).sum()
    )
    np.testing.assert_allclose(manual_slope, ols.beta, atol=1e-12)
    np.testing.assert_allclose(
        (daily.mean() - manual_slope * x.mean()) * YEAR * 100, ols.alpha_pct, atol=1e-10
    )

    def export(df, path):
        df.reset_index().to_csv(path, index=False, float_format="%.12g", date_format="%Y-%m-%d")

    first = [
        "position",
        "score_rank",
        "amfi_code",
        "scheme_name",
        "plan",
        "category",
        "sub_category",
        "score",
        "cagr_1yr_pct",
        "cagr_3yr_pct",
        "cagr_5yr_pct",
        "supplied_5yr_pct",
        "five_year_status",
        "sharpe_rank",
        "sharpe_ratio",
        "sortino_rank",
        "sortino_ratio",
        "alpha_pct",
        "beta",
        "r_squared",
        "max_drawdown_pct",
        "peak_date",
        "trough_date",
        "recovered_date",
        "expense_ratio_pct",
    ] + te_fields
    report = score.reset_index()
    report = report[first + [c for c in report if c not in first]]
    report.to_csv(
        out / "fund_scorecard.csv", index=False, float_format="%.12g", date_format="%Y-%m-%d"
    )
    export(ols.sort_values("alpha_rank"), out / "alpha_beta.csv")

    # Save the intermediate CSVs specified in the task table separately.
    export(daily.stack().rename("daily_return").to_frame(), extra / "returns_computed.csv")
    cagr_report = funds[["scheme_name"]].join(growth)
    cagr_report["end_date"] = prices.index[-1]
    for years in (1, 3, 5):
        offset = years * YEAR
        cagr_report[f"start_{years}yr"] = prices.index[-offset - 1] if n >= offset else pd.NaT
    export(cagr_report, extra / "cagr_report.csv")
    export(dist, extra / "daily_distribution.csv")
    for filename, fields in {
        "sharpe_values": ["sharpe_rank", "sharpe_ratio", "annual_volatility_pct"],
        "sortino_values": [
            "sortino_rank",
            "sortino_ratio",
            "negative_days",
            "negative_day_std_pct",
        ],
        "max_drawdown": list(draw.columns),
        "tracking_error": ["tracking_start_date", "as_of_date", "tracking_n_returns"] + te_fields,
    }.items():
        frame = score[["scheme_name"] + fields]
        if fields[0].endswith("_rank"):
            frame = frame.sort_values(fields[0])
        export(frame, extra / (filename + ".csv"))
    export(category_pairs, extra / "category_extremes.csv")
    export(sub_pairs, extra / "subcategory_extremes.csv")
    export(indexed, extra / "benchmark_comparison.csv")
    print("All 40 plans passed. Saved fund_scorecard.csv, alpha_beta.csv and benchmark_chart.png.")
    print(
        "The supporting folder holds the daily changes, checks, intermediate tables and chart values."
    )


if __name__ == "__main__":
    main()
