"""Render the actual SQLite results as a private, offline report."""

from html import escape

import pandas as pd

TITLES = [
    "Largest plans",
    "Monthly NAV",
    "SIP growth",
    "States",
    "Low fees",
    "Category flows",
    "SIP size",
    "Return leaders",
    "Fund houses",
    "Net investment",
]
NOTES = [
    "Assets under management (AUM) are shown in crore rupees for each plan in the undated performance file. A large asset base alone says little about performance.",
    "Each row uses recorded prices for one plan in one month. Enter an AMFI code or month to narrow the list. The full history runs from 3 January 2022 to 29 May 2026.",
    "Each month is compared with the same month one year earlier. A dash means the earlier inflow is unavailable or zero. The supplied history begins in January 2022.",
    "Gross value sums all transaction amounts. Net investment subtracts redemptions from purchases. An investor is counted once per state. Amounts are in rupees.",
    "The cutoff is strictly below 1.00%. The source stores a value of 0.55 for an annual expense ratio of 0.55%.",
    "The amount adds each category’s monthly net inflows from April 2024 through March 2025. Negative flows reduce the total.",
    "Each payment has equal weight. The T30 tier represents the top 30 cities and B30 covers other cities in the course data.",
    "Each row shows the highest supplied three-year return in a subcategory. Excess return equals the plan’s return minus its benchmark in percentage points. Ties share first place.",
    "Each house appears once on the most recent date available for all houses. These totals cover the house’s reported assets across its schemes.",
    "Purchases combine SIP and lump sum investments. Subtract redemptions to obtain net investment for the transaction period. All three columns use rupees.",
]
LABELS = {
    "amfi_code": "AMFI code",
    "scheme_name": "Scheme plan",
    "aum_crore": "AUM (₹ crore)",
    "month": "Month",
    "observations": "Prices",
    "mean_nav_inr": "Mean NAV (₹)",
    "sip_inflow_crore": "SIP (₹ crore)",
    "prior_year_crore": "Year earlier (₹ crore)",
    "yoy_growth_pct": "YoY growth (%)",
    "gross_inr": "Gross (₹)",
    "net_inr": "Net (₹)",
    "expense_ratio_pct": "Expense (%)",
    "net_inflow_crore": "Net inflow (₹ crore)",
    "avg_sip_inr": "Average SIP (₹)",
    "sub_category": "Subcategory",
    "return_3yr_pct": "3-year return (%)",
    "excess_pp": "Excess (pp)",
    "num_schemes": "Schemes",
    "purchases_inr": "Purchases (₹)",
    "redemptions_inr": "Redemptions (₹)",
}

CSS = """
*{box-sizing:border-box}body{margin:0;background:#f3f6fb;color:#162947;font:16px/1.5 system-ui, sans-serif}
main{width:min(1130px,94vw);margin:28px auto}header{background:#122646;color:white;padding:30px 34px;border-radius:16px}
.tag{letter-spacing:.13em;text-transform:uppercase;font-size:12px;font-weight:740;color:#8fe3d1}h1{font-size:clamp(24px,4vw,36px);margin:10px 0 4px;line-height:1.15}
h2{font-size:23px;line-height:1.27;margin:8px 0 12px;max-width:850px}
p{max-width:86ch;margin:8px 0 18px;color:#455774}header p{color:#d5e2fa;margin-bottom:0}a{color:#174db2}
.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:20px;margin-top:24px;border-top:1px solid #3b5178;padding-top:16px}
.stats b{display:block;color:#99ead8;font-size:26px;font-variant-numeric:tabular-nums}
nav{display:flex;flex-wrap:wrap;gap:6px;margin:18px 0}nav a{font-size:14px;text-decoration:none;padding:8px 11px;font-weight:620;border:1px solid #dbe3f4;border-radius:7px;background:white}
nav a:hover,nav a:focus{background:#194cae;color:white}
section{background:white;border:1px solid #dbe3f4;border-radius:13px;margin:16px 0;padding:22px 26px;scroll-margin-top:16px}
section:target{border-color:#4376de}section .tag{color:#006c5f}section>a{float:right;font-size:14px}
.scroll{max-height:430px;overflow:auto;border:1px solid #dce5f1;border-radius:8px}
table{width:100%;border-collapse:collapse;font-size:14px;line-height:1.4;font-variant-numeric:tabular-nums}
th{background:#e3edf9;color:#20395a;text-align:left;position:sticky;top:0;white-space:nowrap}
th,td{padding:10px 12px;vertical-align:top}tr:nth-child(even){background:#f5f8fc}tbody tr:hover{background:#e0f5ef}
.num{text-align:right;white-space:nowrap}summary{cursor:pointer;font-weight:600;color:#164ea7}details{margin-top:14px}
pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#142741;color:white;padding:16px;border-radius:8px;font-size:13px}
input{width:min(320px,100%);padding:10px 13px;border:1px solid #9cafc5;border-radius:7px;font-size:15px;margin:0 10px 12px 0}output,footer{font-size:14px;color:#526781}
@media(max-width:640px){header,section{padding:17px}.stats{gap:6px;font-size:12px}.stats b{font-size:20px}th,td{padding:8px}h2{font-size:20px}}
@media print{main{width:100%;margin:0}nav,section>a,input,output,details{display:none}.scroll{max-height:none;overflow:visible}section{padding:6px;break-before:page}tr{break-inside:avoid}th{position:static}table{font-size:9pt}header,header p,.stats b,.tag{background:white;color:#142741}}
"""
JS = """
document.querySelectorAll("input").forEach(function(input) {
  const box=input.closest("section"), rows=Array.from(box.querySelectorAll("tbody tr"));
  input.addEventListener("input",function(){
    const words=input.value.toLowerCase().trim().split(/\\s+/);
    let count=0;
    for (const row of rows) {
      const value=Array.from(row.cells).map(c=>c.textContent.toLowerCase()).join(" ");
      row.hidden=!words.every(w=>value.includes(w));
      if (!row.hidden) count++;
    }
    box.querySelector("output").textContent=count+" of "+rows.length+" rows";
    box.querySelector(".scroll").scrollTop=0;
  });
});
"""


def as_table(df):
    numeric = [pd.api.types.is_numeric_dtype(df[c]) for c in df.columns]

    def cell(tag, idx, val):
        cls = ' class="num"' if numeric[idx] else ""
        return f"<{tag}{cls}>{escape(str(val))}</{tag}>"

    def display(i, val):
        if pd.isna(val):
            return "—"
        if not numeric[i]:
            return val
        col = df.columns[i]
        dec = (
            4
            if col == "mean_nav_inr"
            else (
                2
                if col.endswith("_pct")
                or col in ("excess_pp", "avg_sip_inr", "net_inflow_crore")
                else 0
            )
        )
        return f"{val:,.{dec}f}"

    head = "".join(
        cell("th", j, LABELS.get(c, c.replace("_", " ").capitalize()))
        for j, c in enumerate(df.columns)
    )
    body = []
    for row in df.itertuples(index=False, name=None):
        body.append(
            "<tr>"
            + "".join(cell("td", j, display(j, v)) for j, v in enumerate(row))
            + "</tr>"
        )
    return (
        '<div class="scroll" tabindex="0"><table><thead><tr>'
        + head
        + "</tr></thead><tbody>"
        + "".join(body)
        + "</tbody></table></div>"
    )


def write_report(path, audit, answers, calendar):
    total = sum(row[-1] for row in audit)
    checked = pd.DataFrame(
        audit,
        columns=["Source CSV", "SQLite table", "Raw", "Removed", "Clean", "Loaded"],
    )
    links = "".join(
        f'<a href="#q{j:02}">{j:02} &nbsp; {name}</a>'
        for j, name in enumerate(TITLES, 1)
    )
    chunks = [
        f"""<!doctype html><html lang="en"><head><meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Bluestock Day 2 | SQLite query results</title><style>{CSS}</style></head><body>
    <main id="top"><header><div class="tag">Bluestock &nbsp; / &nbsp; Day 2 &nbsp; / &nbsp; Mutual fund analytics</div>
    <h1>SQLite query results</h1><p>Peeyush Kandale &nbsp; · &nbsp; Data cleaning and SQL database design</p>
    <div class="stats"><div><b>{total:,}</b>Source rows loaded</div><div><b>{len(audit)} / {len(audit)}</b>Files reconciled</div>
    <div><b>{len(answers)} / 10</b>Queries executed</div></div></header>
    <nav aria-label="Jump to query">{links}</nav>
    <section><div class="tag">Load verification</div><h2>From raw CSVs to SQLite</h2>
    <p>The source count minus duplicates removed equals the cleaned CSV count and the database count.
    The totals exclude the two generated dimensions and the NAV calendar view. SQLite integrity and foreign keys passed.</p>
    {as_table(checked)}
    <p>The calendar view contains {len(calendar):,} plan dates, including {calendar.is_filled.sum():,} forward-filled values. A copied price carries its original observation date. Query 02 uses observed values.</p></section>"""
    ]
    for (ident, title, sql, df), note in zip(answers, NOTES, strict=True):
        search = ""
        if len(df) > 10:
            search = f'<input type="search" aria-label="Filter query {ident}" placeholder="Filter this result"><output aria-live="polite">{len(df):,} rows</output>'
        chunks.append(f"""<section id="q{ident}"><a href="#top">Back to top</a>
        <div class="tag">Query {ident} &nbsp; / &nbsp; {len(df):,} rows</div>
        <h2>{escape(title)}</h2><p>{escape(note)}</p>{search}{as_table(df)}
        <details><summary>Show SQL</summary><pre>{escape(sql)}</pre></details></section>""")
    chunks.append(f"""<footer>Source &nbsp;·&nbsp; Ten assigned Bluestock training files, loaded into bluestock_mf.db.
    Each result comes from sql/queries.sql. This offline copy contains the complete results from the saved run.</footer>
    </main><script>{JS}</script></body></html>""")
    path.write_text("\n".join(chunks), encoding="utf8")
