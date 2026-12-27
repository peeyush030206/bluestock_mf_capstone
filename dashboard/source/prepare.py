"""Day 5. Assemble an eight-table import model from the ten cleaned CSVs, course database and scorecard."""
from pathlib import Path
import sqlite3
import re
import json
import pandas as pd
import numpy as np

def short(s):
    return s.replace(' Mutual Fund','').replace(' MF','').replace('Aditya Birla Sun Life','ABSL').replace('ICICI Prudential','ICICI Pru').replace('Kotak Mahindra','Kotak').replace('Mirae Asset','Mirae')

def label(s):
    return (re.sub(r' Fund(?= - |$)','',s).replace(' - Growth','').replace(' - Regular Plan',' · R')
            .replace(' - Direct Plan',' · D').replace(' - Regular',' · R').replace(' - Direct',' · D')
            .replace('Opportunities','Opp.').replace('Nippon India','Nippon').replace('Emerging Bluechip','Emerg. Bluechip'))

def load(dbfile, scores, industry):
    db=sqlite3.connect(Path(dbfile).resolve().as_uri()+'?mode=ro',uri=True)
    assert db.execute("pragma integrity_check").fetchone()==('ok',) and not db.execute('pragma foreign_key_check').fetchall()
    src={}
    expected={'dim_fund':40,'fact_performance':40,'fact_nav':46000,'fact_transactions':32778,'fact_aum':90,'fact_sip_industry':48,
              'fact_category':144,'fact_folio':21,'fact_portfolio':322,'fact_benchmark':8050,'dim_date':1610,'dim_fund_house':10}
    for table,size in expected.items():
        src[table]=pd.read_sql_query('SELECT * FROM '+table,db)
        assert len(src[table])==size
    db.close()
    # Match all ten cleaned files to their SQLite counterparts before import.
    # The database supplies the complete date dimension and the list of fund houses.
    processed=Path(dbfile).parent.parent/'processed'
    csv_tables={'dim_fund':'fund_master','fact_performance':'performance','fact_nav':'nav',
                'fact_transactions':'transactions','fact_aum':'aum','fact_sip_industry':'sip',
                'fact_category':'category','fact_folio':'folios','fact_portfolio':'holdings',
                'fact_benchmark':'benchmarks'}
    for table,stem in csv_tables.items():
        items=pd.read_csv(processed/('clean_'+stem+'.csv'),dtype={'amfi_code':str},float_precision='round_trip')
        if stem=='nav':
            items=items.rename(columns={'date':'nav_date'})
        stored=src[table]
        pd.testing.assert_frame_equal(items,stored,check_dtype=False,atol=1e-7,rtol=1e-12)
        src[table]=items
    f=src['dim_fund']
    score=pd.read_csv(scores,dtype={'amfi_code':'str'})
    perf=src['fact_performance']
    f=f.merge(perf[['amfi_code','aum_crore']],on='amfi_code',validate='1:1').merge(score[['amfi_code','score','position','cagr_3yr_pct','annual_volatility_pct','sharpe_ratio','max_drawdown_pct','alpha_pct','as_of_date']],on='amfi_code',validate='1:1')
    assert len(f)==40 and f.as_of_date.eq("2026-05-29").all()
    f=f.sort_values('position').reset_index(drop=True)
    funds=pd.DataFrame(dict(amfi_code=f.amfi_code,Fund=f.scheme_name.map(label),Scheme=f.scheme_name,House=f.fund_house.map(short),
                Category=f.category,Segment=f.sub_category,Plan=f.plan,Position=f.position,Points=f.score.round(5),
                CAGR3=f.cagr_3yr_pct.round(6),RiskPct=f.annual_volatility_pct.round(6),AumCr=f.aum_crore,
                SharpeValue=f.sharpe_ratio.round(5),AlphaPct=f.alpha_pct.round(5),ExpensePct=f.expense_ratio_pct,DrawdownPct=f.max_drawdown_pct.round(6)))
    assert funds.Fund.nunique()==40
    dates=src['dim_date'].copy()
    calendar=pd.DataFrame(dict(Date=dates.date,Month=dates.date.str[:7],Year=dates.date.str[:4]))
    b=src['fact_benchmark'].pivot(index='date',columns='index_name',values='close_value').sort_index()
    n=src['fact_nav'].sort_values(['amfi_code','nav_date'])
    assert n.is_filled.eq(0).all() and n.groupby('amfi_code').size().eq(1150).all()
    n=n.merge(b[['NIFTY100']],left_on='nav_date',right_index=True,validate='m:1',how='left')
    prices=pd.DataFrame(dict(amfi_code=n.amfi_code,Date=n.nav_date,Month=n.nav_date.str[:7],UnitNAV=n.nav,
                FundIndex=(100*n.nav/n.groupby('amfi_code').nav.transform('first')).round(6),Index100=(100*n.NIFTY100/b.NIFTY100.iloc[0]).round(6),NiftyClose=n.NIFTY100))
    # A month-end mark uses the last common observed trading date. Daily observations remain in the model.
    prices['MonthEnd']=np.where(prices.Date.eq(prices.groupby('Month').Date.transform('max')),1,0)
    assert len(prices)==46000 and prices.MonthEnd.sum()==53*40
    t=src['fact_transactions']
    activity=pd.DataFrame(dict(amfi_code=t.amfi_code,Date=t.transaction_date,Month=t.transaction_date.str[:7],State=t.state,Age=t.age_group,Tier=t.city_tier,
        Kind=t.transaction_type.replace({'Lumpsum':'Lump sum'}),Rupees=t.amount_inr,Net=t.net_inr))
    assert activity.Rupees.gt(0).all() and activity.loc[activity.Kind=='SIP','Rupees'].sum()==217233491
    a=src['fact_aum']
    houses=pd.DataFrame(dict(Date=a.date,House=a.fund_house.map(short),Snapshot=a.date.str[:7],Assets=a.aum_lakh_crore,Plans=a.num_schemes))
    assert set(a.fund_house)==set(src['dim_fund_house'].fund_house)
    k=src['fact_portfolio']
    holdings=pd.DataFrame(dict(Date=k.portfolio_date,amfi_code=k.amfi_code,Stock=k.stock_symbol,Sector=k.sector,WeightPct=k.weight_pct))
    c=src['fact_category']
    totals=c.groupby('category').net_inflow_crore.sum().sort_values(ascending=False)
    flows=pd.DataFrame(dict(Date=c.month_start,Month=c.month,Category=c.category,FlowCr=c.net_inflow_crore.astype(int),
                    FYRank=c.category.map({s:i+1 for i,s in enumerate(totals.index)})))
    # Preserve all 48 industry months, even where course folio observations are absent.
    x=pd.read_csv(industry).sort_values('month')
    assert x.month.tolist()==pd.period_range('2022-01','2025-12',freq='M').astype(str).tolist()
    month=b.NIFTY50.groupby(b.index.str[:7]).last()
    x=x.merge(src['fact_sip_industry'],on='month',validate='1:1').merge(src['fact_folio'][['month','total_folios_crore']],on='month',how='left',validate='1:1')
    sector=pd.DataFrame(dict(Date=x.month_start,Month=x.month,Year=x.month.str[:4],Assets=x.aum_lakh_crore.round(6),Schemes=x.schemes,
                CourseFolios=x.total_folios_crore,SipCr=x.sip_inflow_crore,Accounts=x.active_sip_accounts_crore,AccountGrowth=(100*x.active_sip_accounts_crore.pct_change(12,fill_method=None)).round(6),Nifty50=x.month.map(month)))
    assert len(sector)==48 and sector.CourseFolios.count()==21 and sector.AccountGrowth.count()==36
    assert round(sector.Assets.iloc[-1],2)==80.23 and sector.Schemes.iloc[-1]==1908 and sector.SipCr.iloc[-1]==31002 and sector.CourseFolios.iloc[-1]==26.12
    tables={'Calendar':calendar,'Funds':funds,'Prices':prices,'Activity':activity,'Houses':houses,'Industry':sector,'Flows':flows,'Holdings':holdings}
    keys=[]
    for name,df in tables.items():
        for col,target in [('Date','Calendar'),('amfi_code','Funds')]:
            if col not in df:continue
            if name==target:assert df[col].is_unique
            else:
                assert df[col].isin(tables[target][col]).all()
                keys.append((name,col,target,col))
        assert not df.drop(columns=['AccountGrowth','CourseFolios'],errors='ignore').isna().any().any()
    return tables,keys
def records(df):
    return json.loads(df.to_json(orient='records',double_precision=9))
def webdata(tables):
    a=tables['Activity'].groupby(['State','Age','Tier','Month','Kind']).agg(value=('Rupees','sum'),events=('Rupees','size')).reset_index()
    q=tables['Prices'].query('MonthEnd==1')
    bp=q.pivot(index='Month',columns='amfi_code',values='FundIndex')
    bp['N100']=q.groupby('Month').Index100.first()
    nv=q.pivot(index='Month',columns='amfi_code',values='UnitNAV')
    return dict(ind=records(tables['Industry']),houses=records(tables['Houses']),funds=records(tables['Funds']),flows=records(tables['Flows']),
                tx=a.values.tolist(),hist=bp.round(3).to_dict(orient='list'),nav=nv.to_dict(orient='list'),months=bp.index.to_list())
if __name__=='__main__':
    tables,keys=load('data/db/bluestock_mf.db','fund_scorecard.csv','industry.csv')
    print({k:len(v) for k,v in tables.items()},keys)
    print(tables['Industry'].iloc[-1].to_dict())
    print(tables['Activity'].groupby('Kind').Rupees.agg(['size','sum']))
    print(tables['Funds'].iloc[0].to_dict())
    Path('build/data.json').write_text(json.dumps(webdata(tables),ensure_ascii=False,separators=(',',':')))
