"""Check Day 6 outputs against the Day 2 SQLite tables without using the notebook code."""
from pathlib import Path
import csv, sqlite3, sys, math, statistics, collections
import io, tempfile, subprocess
from datetime import date
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parent
if ROOT.name=='tests': ROOT=ROOT.parent
D=ROOT/'day6_outputs'
db=sqlite3.connect((ROOT/'data/db/bluestock_mf.db').as_uri()+'?mode=ro', uri=True)
db.row_factory=sqlite3.Row
def report(stem):
    with (D/(stem+'.csv')).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))
def close(a,b):
    assert math.isclose(float(a),float(b),abs_tol=1e-9,rel_tol=1e-10), (a,b)

rpt={r['amfi_code']:r for r in report('var_cvar_report')}
roll=report('rolling_sharpe_90d')
assert len(rpt)==40 and len(roll)==1060
ns=0
for code in rpt:
    z=list(db.execute('select nav_date, nav from fact_nav where amfi_code=? order by nav_date',(code,)))
    rr=[b[1]/a[1]-1 for a,b in zip(z,z[1:])]
    ordered=sorted(rr)
    k=(len(ordered)-1)/20
    cut=ordered[int(k)]*(1-k%1)+ordered[int(k)+1]*(k%1)
    loss_days=[t for t in rr if t<cut]
    cvar=statistics.fmean(loss_days)
    v=rpt[code]
    assert int(v['n_returns'])==len(rr)==1149 and len(loss_days)==int(v['tail_count'])
    close(v['var_95'],cut);close(v['cvar_95'],cvar)
    close(v['var_loss_pct'],-cut*100);close(v['cvar_loss_pct'],-cvar*100)
    if code in roll[0]:
        for i,x in enumerate(roll):
            values=rr[i:i+90]
            assert x['date']==z[i+90][0]
            close(x[code],math.sqrt(252)*statistics.fmean(values)/statistics.stdev(values))
            ns+=1
assert ns==5300
print('40 VaR/CVaR pairs and 5,300 rolling values verified from daily NAVs')
rows=db.execute("""with base as (
  select *, min(substr(transaction_date,1,4)) over (partition by investor_id) as yr from fact_transactions
), buys as (
 select yr, amfi_code, count(*) as n, count(distinct investor_id) as users, sum(amount_inr) as total
 from base where transaction_type in ('SIP','Lumpsum') group by yr, amfi_code
) select yr,count(distinct investor_id) as investors, count(*) as transactions,
 avg(case when transaction_type='SIP' then amount_inr end) as avg_sip_inr,
 sum(case when transaction_type='Redemption' then 0 else amount_inr end) as total_invested_inr,
 sum(case when transaction_type='Redemption' then -amount_inr else amount_inr end) as net_invested_inr,
 (select amfi_code from buys b where b.yr=a.yr order by n desc,amfi_code limit 1) as top_fund_code,
 (select amfi_code from buys b where b.yr=a.yr order by users desc,amfi_code limit 1) as buyer_leader_code,
 (select amfi_code from buys b where b.yr=a.yr order by total desc,amfi_code limit 1) as amount_leader_code
 from base a group by yr""").fetchall()
co={r['cohort_year']:r for r in report('cohort_analysis')}
assert len(co)==len(rows)==2
for row in rows:
    for k in row.keys()[1:]:close(row[k],co[row['yr']][k])
checks=list(db.execute("""with steps as (
 select investor_id, julianday(transaction_date)-julianday(lag(transaction_date) over
 (partition by investor_id order by transaction_date,tx_id)) as gap from fact_transactions
 where transaction_type='SIP')
 select investor_id, count(*) as sip_count, avg(gap) as avg_gap_days, max(gap) as max_gap_days,
 sum(gap>35) as gaps_over_35 from steps group by investor_id having count(*)>=6"""))
g={r['investor_id']:r for r in report('sip_continuity')}
assert len(g)==len(checks)==1362
for row in checks:
    rec=g[row[0]]
    for k in row.keys()[1:]:close(row[k],rec[k])
    assert (rec['status']=='at-risk')==(row['max_gap_days']>35)
    assert (rec['avg_gap_status']=='at-risk')==(row['avg_gap_days']>35)
print('Both cohorts, each preference, all 1,362 investors and both 35-day gap flags verified')
h=report('sector_hhi')
eq=list(db.execute("""with sectors as (
  select a.amfi_code,sector,sum(weight_pct) as weight from fact_portfolio a
  join dim_fund b using(amfi_code) where b.category='Equity' group by a.amfi_code,sector)
  select amfi_code,sum(weight*weight)/10000.0 as hhi, max(weight),count(*) from sectors
  group by amfi_code order by hhi desc,amfi_code"""))
assert len(h)==len(eq)==34
for x,y in zip(h,eq):
    assert x['amfi_code']==y[0]
    for k,v in zip(['hhi','largest_sector_pct','n_sectors'],list(y)[1:]):close(x[k],v)
script=ROOT/'recommender.py'
if not script.exists():script=ROOT/'scripts/recommender.py'
sys.path.insert(0,str(script.parent))
import recommender as rec
p,_=rec.load_funds(ROOT/'data/processed/clean_performance.csv')
allr=report('recommendations')
for grade in ['Low','Moderate','High']:
    ranks=list(db.execute('select amfi_code,sharpe_ratio from fact_performance where risk_grade=? order by sharpe_ratio desc,amfi_code limit 3',(grade,)))
    for v in (rec.recommend(' '+grade.lower()+' ',p),[r for r in allr if r['risk_grade']==grade]):
        assert [r['amfi_code'] for r in v]==[k[0] for k in ranks]
        for r,t in zip(v,ranks):close(r['sharpe_ratio'],t[1])
for grade in ('Very High','Moderately High','Q',''):
    try:rec.recommend(grade,p)
    except ValueError:pass
    else:raise AssertionError(grade)
db.close()
print('34 sector-weighted HHIs, 9 ranked positions, tie order and invalid inputs verified')
