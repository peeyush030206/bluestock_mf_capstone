from model import *
from pbixray import PBIXRay
import sys,pandas as pd,numpy as np
path=sys.argv[1] if len(sys.argv)>1 else "native/bluestock_mf_dashboard.pbix"
reader=ModelReader(path)
other=PBIXRay(path)
print(other.tables)
b,tables,keys=model()
assert len(reader.relationships)==len(keys)==9 and len(reader.power_query)==8
assert len(other.relationships)==9
assert len(other.dax_measures)==len(reader.dax_measures)
for label,df in tables.items():
    before=df.reset_index(drop=True)
    after=other.get_table(label).reset_index(drop=True)
    assert set(after.columns)==set(before.columns)
    assert len(after)==len(before)
    for c in df:
        try:
            if c=='Date':
                assert pd.to_datetime(before[c]).equals(pd.to_datetime(after[c]).astype('datetime64[ns]'))
            elif df[c].dtype==object:
                assert before[c].tolist()==after[c].tolist()
            else:
                np.testing.assert_allclose(after[c].astype(float),before[c].astype(float),equal_nan=True,rtol=0,atol=1e-7)
        except Exception as e:
            print(label,c,repr(e)[:300],before[c].iloc[:3].tolist(),after[c].iloc[:3].tolist());raise
    print(label,len(after),'all fields verified')
def get(t):
    m=reader.get_table(t)
    return {'columns':m['columns'],'rows':m['rows']}
rt={n:get(n) for n in tables}
measures={m['Name']:m['Expression'] for m in reader.dax_measures}
edges=[{k.replace("Name",""):v for k,v in m.items()} for m in reader.relationships]
engine=DAXEngine()
def calc(filters,names):
    ctx=DAXContext(rt,measures,date_table='Calendar',date_column='Date',filter_context={k:[v] for k,v in filters.items()},relationships=edges)
    values={k:engine.evaluate_measure(k,ctx,propagate=True) for k in names}
    print(filters,values)
    assert not engine.eval_errors and not engine.unsupported_by_measure
    return values
if __name__=="__main__":
    a=calc({},['Industry AUM','Monthly SIP','Folios','Scheme count','SIP accounts','Active accounts','Account growth','Nifty close','Fund count','Transactions','Mean SIP','SIP payments','Gross cr','Net cr','Selected plan','AMFI code','Plan risk','Plan score','Plan CAGR'])
    assert a['Transactions']==32778 and round(a['Industry AUM'],2)==80.23 and a['Fund count']==40 and a['Monthly SIP']==31002 and a['Scheme count']==1908 and a['Folios']==26.12 and a['SIP payments']==19716 and a['Account growth']==10
    assert calc({'Houses.House':'SBI'},['AMC assets','AMC schemes'])['AMC assets']==12.5
    q=calc({'Prices.Month':'2026-05'},['Fund path','Nifty 100','Unit NAV'])
    assert round(q['Fund path'],3)==327.781 and q['Nifty 100']>110
    q=calc({'Funds.Fund':'HDFC Top 100 · R','Prices.Month':'2026-05'},['Fund path','Nifty 100','Unit NAV','Selected plan','CAGR 3Y','Risk','AUM cr','Alpha','Sharpe','Max DD','Score','Expense'])
    print('direct',tables['Prices'].query('amfi_code=="100016"').iloc[-1].to_dict())
    assert abs(q['Unit NAV']-tables['Prices'].query('amfi_code=="100016"').iloc[-1].UnitNAV)<.0001
    assert calc({'Activity.Tier':'T30'},['Gross cr','SIP payments','Mean SIP','Transactions'])['SIP payments']==13123
    assert calc({'Flows.Category':'Liquid'},['Leaders','Net flow'])['Leaders']==451275
    calc({'Flows.Category':'Mid Cap','Flows.Month':'2024-05'},['Flow shade','Net flow'])
    q=calc({'Industry.Year':'2024'},['SIP endpoint','Nifty close','Active accounts','Account growth'])
    assert q['SIP endpoint']==26459 and q['Active accounts']==8.5 and abs(q['Nifty close']-22040.14)<0.01
    q=calc({'Activity.State':'Punjab'},['Transactions','Gross cr','Mean SIP'])
    assert round(q['Gross cr'],2)==31.58
    print('PASS')
