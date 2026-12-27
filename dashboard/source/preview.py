"""Generate the self-contained copy from the saved, embedded VertiPaq columns."""
from prepare import webdata
from pathlib import Path
import pandas as pd, base64, json
from pbixray import PBIXRay

def build(path='native/bluestock_mf_dashboard.pbix'):
    reader=PBIXRay(str(path))
    tables={str(t):reader.get_table(str(t)) for t in reader.tables}
    assert len(tables)==8
    for t,frame in tables.items():
        if 'Date' in frame:
            frame['Date']=pd.to_datetime(frame.Date).dt.strftime('%Y-%m-%d')
        if 'amfi_code' in frame:
            frame['amfi_code']=frame['amfi_code'].astype(str)
    data=webdata(tables)
    p=tables['Prices'].sort_values('Date')
    daily=p.pivot(index='Date',columns='amfi_code',values='UnitNAV')
    daily['N100']=p.groupby('Date').NiftyClose.first()
    assert daily.shape==(1150,41) and not daily.isna().any().any()
    data['dates']=daily.index.tolist()
    data['daily']=daily.to_dict(orient='list')
    site=Path('site')
    site.mkdir(exist_ok=True)
    assert sum(t[-1] for t in data['tx'])==32778
    print(data['dates'][0],data['dates'][-1],data['ind'][-1],data['funds'][0]['Fund'])
    html=Path('layout.html').read_text(encoding='utf-8')
    icon=base64.b64encode(Path('bluestock-icon.webp').read_bytes()).decode()
    payload=json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('</','<\\/')
    (site/'Dashboard.html').write_text(html.replace('@@ICON@@',icon).replace('@@JSON@@',payload),encoding='utf-8')
if __name__=='__main__':
    build()
