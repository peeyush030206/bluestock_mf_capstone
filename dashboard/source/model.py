"""Build the embedded Power BI data model. No live credentials or local source paths."""
import json, io, zipfile
from pathlib import Path
from prepare import load, records
from pbix_mcp.builder import PBIXBuilder
from pbix_mcp.formats.model_reader import ModelReader
from pbix_mcp.dax.engine import DAXEngine,DAXContext
from pandas.api.types import is_integer_dtype,is_float_dtype

def model():
    tables,keys=load('data/db/bluestock_mf.db','fund_scorecard.csv','industry.csv')
    pb=PBIXBuilder()
    for name,df in tables.items():
        cols=[dict(name=c,data_type='DateTime' if c=='Date' else 'Int64' if is_integer_dtype(df[c]) else 'Double' if is_float_dtype(df[c]) else 'String') for c in df]
        pb.add_table(name,cols,records(df))
    for edge in keys:
        pb.add_relationship(*edge,auto_orient=False)
    def m(t,k,x,fmt='#,0.00',typ="Double"):
        pb.add_measure(t,k,x,format_string=fmt,data_type=typ)
    def latest(t,c,name,fmt='#,0.00'):
        m(t,name,f"VAR lastStamp = MAX('{t}'[Date]) RETURN CALCULATE(MAX('{t}'[{c}]), '{t}'[Date] = lastStamp)",fmt)
    for col,lab,fmt in [('Assets','Industry AUM','"₹"#,0.00'),('SipCr','Monthly SIP','"₹"#,0'),('CourseFolios','Folios','0.00'),('Schemes','Scheme count','#,0'),('Accounts','Active accounts','0.00'),('AccountGrowth','Account growth','0.0"%"'),('Nifty50','Nifty close','#,0.00')]:
        if col in ('Assets','SipCr','CourseFolios','Schemes'):
            m('Industry',lab,f"""CALCULATE(MAX('Industry'[{col}]), ALL('Industry'), 'Industry'[Month]="2025-12")""",fmt)
        else:
            latest('Industry',col,lab,fmt)
    m('Industry','Month AUM',"MAX('Industry'[Assets])")
    m('Industry','Inflow',"SUM('Industry'[SipCr])",'#,0')
    m('Industry','Nifty 50',"MAX('Industry'[Nifty50])")
    m('Industry','SIP accounts',"MAX('Industry'[Accounts])")
    latest('Houses','Assets','AMC assets')
    latest('Houses','Plans','AMC schemes','#,0')
    m('Funds','Fund count',"COUNTROWS('Funds')",'#,0','Int64')
    m('Funds','Score',"MAX('Funds'[Points])")
    m('Funds','CAGR 3Y',"AVERAGE('Funds'[CAGR3])",'0.00"%"')
    m('Funds','Risk',"AVERAGE('Funds'[RiskPct])",'0.00"%"')
    m('Funds','AUM cr',"SUM('Funds'[AumCr])",'#,0')
    m('Funds','Sharpe',"AVERAGE('Funds'[SharpeValue])",'0.000')
    m('Funds','Alpha',"AVERAGE('Funds'[AlphaPct])",'0.00"%"')
    m('Funds','Expense',"AVERAGE('Funds'[ExpensePct])",'0.00"%"')
    m('Funds','Max DD',"AVERAGE('Funds'[DrawdownPct])",'0.00"%"')
    m('Funds','Selected plan',"""VAR pickRow = MIN('Funds'[Position]) RETURN CALCULATE(SELECTEDVALUE('Funds'[Fund]), 'Funds'[Position] = pickRow)""",None,'String')
    m('Funds','AMFI code',"""VAR pickRow = MIN('Funds'[Position]) RETURN CALCULATE(SELECTEDVALUE('Funds'[amfi_code]), 'Funds'[Position] = pickRow)""",None,'String')
    for nm,col in [('Plan CAGR','CAGR3'),('Plan risk','RiskPct'),('Plan score','Points')]:
        m('Funds',nm,f"VAR pickRow = MIN('Funds'[Position]) RETURN CALCULATE(MAX('Funds'[{col}]), 'Funds'[Position] = pickRow)",'0.00"%"' if col!='Points' else '0.00')
    m('Prices','Fund path',"""VAR pickRow = MIN('Funds'[Position]) RETURN CALCULATE(MAX('Prices'[FundIndex]), 'Funds'[Position] = pickRow, 'Prices'[MonthEnd] = 1)""")
    m('Prices','Nifty 100',"""CALCULATE(MAX('Prices'[Index100]), 'Prices'[MonthEnd] = 1)""")
    m('Prices','Unit NAV',"""VAR pickRow = MIN('Funds'[Position]) RETURN CALCULATE(MAX('Prices'[UnitNAV]), 'Funds'[Position] = pickRow, 'Prices'[MonthEnd] = 1)""",'"₹"0.0000')
    m('Prices','Daily path',"""VAR pickRow = MIN('Funds'[Position]) RETURN CALCULATE(MAX('Prices'[FundIndex]), 'Funds'[Position] = pickRow)""")
    m('Prices','Daily benchmark',"MAX('Prices'[Index100])")
    m('Prices','Daily NAV',"""VAR pickRow = MIN('Funds'[Position]) RETURN CALCULATE(MAX('Prices'[UnitNAV]), 'Funds'[Position] = pickRow)""",'"₹"0.0000')
    m('Prices','Index close',"MAX('Prices'[NiftyClose])")
    m('Activity','Transactions',"COUNTROWS('Activity')",'#,0','Int64')
    m('Activity','Gross cr',"DIVIDE(SUM('Activity'[Rupees]), 10000000)",'"₹"#,0.00')
    m('Activity','Net cr',"DIVIDE(SUM('Activity'[Net]), 10000000)",'"₹"#,0.00')
    m('Activity','Mean SIP',"""CALCULATE(AVERAGE('Activity'[Rupees]), 'Activity'[Kind]="SIP")""",'"₹"#,0')
    m('Activity','SIP payments',"""CALCULATE(COUNTROWS('Activity'), 'Activity'[Kind]="SIP")""",'#,0','Int64')
    m('Flows','Net flow',"SUM('Flows'[FlowCr])",'#,0')
    m('Flows','Leaders',"""VAR currentRank = RANKX(ALLSELECTED('Flows'[Category]), [Net flow], , DESC, DENSE) RETURN IF(HASONEVALUE('Flows'[Category]) && currentRank <= 5, [Net flow], BLANK())""",'#,0')
    m('Flows','Flow shade',"""SWITCH(TRUE(), [Net flow] >= 30000, "#5D92E7", [Net flow] >= 7000, "#82B5EE", [Net flow] >= 4500, "#A5D1F5", [Net flow] >= 3000, "#C9E3FB", [Net flow] >= 1500, "#DFEDFF", "#F1F6FE")""", None, 'String')
    m('Industry','SIP endpoint',"""VAR lastStamp = MAX('Industry'[Date]) RETURN CALCULATE(MAX('Industry'[SipCr]), 'Industry'[Date] = lastStamp)""",'"₹"#,0')
    m('Industry','Accounts change',"""IF(ISBLANK([Account growth]), "No prior year", FORMAT([Account growth], "0.0") & "%")""",None,"String")
    return pb,tables,keys

if __name__=='__main__':
    pb,tables,keys=model()
    file='build/model.pbix'
    pb.save(file)
    print('Validated',pb.build_warnings,flush=True)
    r=ModelReader(file)
    print(len(r.relationships),len(r.dax_measures),r.relationships[0])
    print(r.dax_measures[0])
    print(r.get_table('Calendar',max_rows=1))
    print([len(x.get('Expression','')) for x in r.power_query])
