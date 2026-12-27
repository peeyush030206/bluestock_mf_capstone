"""Cross-check report structure, visuals and embedded Power Query data."""
from pathlib import Path
import json, zipfile, sys, re, base64, zlib
from pbix_mcp.formats.model_reader import ModelReader
from pbixray import PBIXRay
from collections import Counter
import numpy as np,pandas as pd
path=sys.argv[1] if len(sys.argv)>1 else 'native/bluestock_mf_dashboard.pbix'
r=ModelReader(path)
reader=PBIXRay(path)
refs=set()
for q in r.power_query:
    txt=q['Expression']
    assert 'File.Contents' not in txt and 'Web.Contents' not in txt
    data=base64.b64decode(re.search(r'Binary.FromText\("([^"]+)"',txt).group(1))
    records=json.loads(zlib.decompress(data,-15))
    cols=re.findall(r'(\w+) = _t',txt)
    df=pd.DataFrame(records,columns=cols)
    stored=reader.get_table(q['TableName'])
    assert set(df.columns)==set(stored.columns)
    for col in cols:
        refs.add(q['TableName']+'.'+col)
        if col=='Date':
            assert (pd.to_datetime(df[col]).dt.strftime('%Y-%m-%d')==pd.to_datetime(stored[col]).dt.strftime('%Y-%m-%d')).all()
        elif stored[col].dtype.kind in 'if':
            np.testing.assert_allclose(pd.to_numeric(df[col]).to_numpy(float),stored[col].to_numpy(float),equal_nan=True,rtol=1e-10,atol=1e-8)
        else:assert list(stored[col])==list(df[col])
    print(q['TableName'],len(records),'rows matched between embedded query and VertiPaq')
refs.update([m['TableName']+'.'+m['Name'] for m in r.dax_measures])
assert len(r.dax_measures)==44 and all(e['IsActive']==1 and e['FromCardinality']==2 and e['ToCardinality']==1 for e in r.relationships)
active={f"{e['FromTableName']}.{e['FromColumnName']}" for e in r.relationships}
assert len(active)==9
with zipfile.ZipFile(path) as file:
    assert file.testzip() is None
    report=json.loads(file.read('Report/Layout').decode('utf-16-le'))
    assert len(report['sections'])==5
    registered=set(file.namelist())
    assert all('Report/StaticResources/RegisteredResources/'+z['path'] in registered for z in report['resourcePackages'][0]['resourcePackage']['items'])
    schemes=set()
    for i,page in enumerate(report['sections']):
        assert json.loads(page['config']).get('visibility',0)==int(i==4)
        if i==4:
            fl=json.loads(page['filters'])[0]
            cfg=json.loads(page['config'])['pageBinding']['parameters'][0]
            assert cfg['boundFilter']==fl['name'] and cfg['fieldExpr']==fl['expression'] and cfg['fieldExpr']['Column']['Property']=='Fund'
        types=Counter()
        spots=[]
        for v in page['visualContainers']:
            conf=json.loads(v['config'])
            assert conf['name'] not in schemes
            schemes.add(conf['name'])
            sv=conf['singleVisual']
            types[sv['visualType']]+=1
            x,y=v['x'],v['y'];xx,yy=x+v['width'],y+v['height']
            assert x>=0 and y>=0 and xx<=page['width'] and yy<=page['height']
            assert not any(x<b and xx>a and y<d and yy>c for a,b,c,d in spots)
            spots.append((x,xx,y,yy))
            if sv['visualType'] in ('textbox','image','actionButton'):continue
            assert sv['vcObjects']['visualTooltip'][0]['properties']['show']['expr']['Literal']['Value']=='true'
            names={c['Name'] for c in sv['prototypeQuery']['Select']}
            entries={a['queryRef'] for items in sv['projections'].values() for a in items}
            assert entries==names and not entries-refs, (entries,names,entries-refs)
            assert json.loads(v['query'])['Commands'][0]['SemanticQueryDataShapeCommand']
            assert json.loads(v['dataTransforms'])
        print(page['displayName'],dict(types))
        assert types['slicer']>=2 and types['card']==4
    assert len(schemes)==58
    print('All visual bindings resolve. The four main pages and the drill-through page fit the 1600 by 1000 canvas.')
