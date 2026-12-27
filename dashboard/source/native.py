"""Generate the four-page Bluestock report and a hidden NAV drill-through page."""
from model import *
from PIL import Image, ImageDraw, ImageFont
from xml.etree import ElementTree as ET
import os, sys, re, uuid

blue='#354AD1'; teal='#007E79'; ink='#152851'; slate='#445777';bg='#F2F5FB';white='#FFFFFF';edge='#DDE4F1';orange='#D56920';purple='#7544BA'
theme={'name':'Bluestock • Mutual Fund Analytics','dataColors':[blue,teal,orange,purple,'#138AC0','#AD4063','#828ADE','#30776C'],
    'background':white,'foreground':ink,'tableAccent':blue,'good':teal,'neutral':'#D58F27','bad':'#B73B59','maximum':blue,'center':'#9FB6FF','minimum':'#EDF3FF'}
titles=['Industry overview','Fund performance','Investor analytics','SIP & market trends','NAV detail']
subs=['December 2025 indicators   /   The two filters control the trend and the fund houses separately.',
      'Day 4 scorecard   /   Select a plan in the table or right-click the fund name for NAV detail.',
      '1 January 2024 – 30 May 2025   /   Gross value includes redemptions. Net value subtracts them.',
      'The year controls the market series. The category filter applies to FY25 flows, April 2024 – March 2025.',
      'Daily observations   /   Both series start at 100 on 3 January 2022. Return via the Fund performance tab.']
notes=['The brief quotes ₹81 lakh crore. The AMFI month-end series gives ₹80.23 lakh crore. The ten houses total ₹62.74 lakh crore in December 2025.',
       'The chart follows the highest-scoring plan in the current selection. R = Regular, D = Direct. Risk uses annualised daily volatility. NAVs run to 29 May 2026.',
       'Each row represents one transaction in the training sample. Amounts use crore rupees except the average SIP, which uses rupees. The last month ends on 30 May.',
       'Heatmap cells show net inflow in ₹ crore. Market values are the last Nifty 50 closes in each month of the training data. Account growth compares the same month a year earlier.',
       'NAV is the rupee value per unit. The year filter preserves the original base date. The supplied Nifty 100 closes provide the benchmark.']
pb,tables,keys=model()
static={}
def js(v):return json.dumps(v,separators=(',',':'),ensure_ascii=False)
def lit(v):
    if isinstance(v,dict):return v
    if isinstance(v,bool):v=str(v).lower()
    elif type(v) is float:v=('%g'%v)+'D'
    elif type(v) is int:v=str(v)+'L'
    else:v="'"+v.replace("'","''")+"'"
    return {'expr':{'Literal':{'Value':v}}}
def color(x):return {'solid':{'color':lit(x)}}
def props(**values):return [{'properties':{k:lit(v) for k,v in values.items()}}]
def font(size,bold=False):
    family='700Bold' if bold else '400Regular'
    options=[os.environ.get('MF_BOLD' if bold else 'MF_FONT',''),'/usr/share/fonts/truetype/artifacts/inter/Inter_'+family+'.ttf',
             'C:/Windows/Fonts/'+('segoeuib.ttf' if bold else 'segoeui.ttf'),'/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if bold else '')+'.ttf']
    return ImageFont.truetype(next(f for f in options if Path(f).is_file()),size*2)
def header(i):
    im=Image.new('RGB',(3200,214),white)
    draw=ImageDraw.Draw(im)
    draw.rectangle((0,0,3200,7),blue)
    logo=Image.open('bluestock-icon.webp').convert('RGBA');logo.thumbnail((113,99))
    im.paste(logo,(58,70),logo)
    def add(x,y,s,z,bold=False,col=ink,anchor='lm'):
        draw.text((2*x,2*y),s,font=font(z,bold),fill=col,anchor=anchor)
    add(96,46,'BLUESTOCK',20,True,ink)
    add(96,72,'MUTUAL FUNDS',13,True,blue)
    draw.line((530,52,530,170),fill=edge,width=3)
    add(298,43,titles[i],30,True)
    add(298,78,subs[i],15,False,slate)
    add(1568,43,'PEEYUSH KANDALE',15,True,ink,'rm')
    add(1568,74,f'0{i+1}   /   04' if i<4 else 'FUND DETAIL',15,True,blue,'rm')
    buf=io.BytesIO();im.save(buf,format='PNG');return buf.getvalue()
def identifier(s):return uuid.uuid5(uuid.NAMESPACE_URL,'bluestock.report.'+s).hex[:20]
spec={}
def vis(k,t,box,title='',cfg=None,objects=None,kind='chart'):
    n=identifier(str(i)+k)
    x,y,w,h=box
    assert x>=0 and x+w<=1600 and 0<=y and y+h<=1000
    row={'type':t,'name':n,'x':x,'y':y,'width':w,'height':h,'config':cfg or {},'objects':objects or {}}
    spec[n]=(kind,title)
    page.append(row)
    return n
def field(s):
    if '.' in s:
        t,c=s.split('.',1);return dict(table=t,column=c)
    return {'measure':s}
def chart(k,t,box,title,roles,sort=None,objs=None):
    cfg={'roles':{r:list(map(field,v.split('|'))) for r,v in roles.items()}}
    if sort:cfg['sort']=dict(by=sort[1:],direction='asc') if sort.startswith('+') else sort
    obj={}
    if t not in ('tableEx','pivotTable','donutChart'):
        obj={'categoryAxis':props(show=True,showAxisTitle=False,labelColor=color(slate),fontSize=11.0),
             'valueAxis':props(show=True,showAxisTitle=False,labelColor=color(slate),fontSize=10.0,gridlineShow=True,gridlineColor=color(edge),labelDisplayUnits=1.0),
             'legend':props(show=False)}
    obj.update(objs or {})
    return vis(k,t,box,title,cfg,obj)
def slicers(items,x=24,full=1552):
    count=len(items)
    for j,(title,source) in enumerate(items):
        w=(full-(count-1)*16)/count
        vis('slice'+str(j),'slicer',(x+j*(w+16),124,w,83),title,{'column':field(source)},
            {'data':props(mode='Dropdown'), 'header':props(show=False),
             'items':props(fontColor=color(ink),textSize=11.0),'selection':props(selectAllCheckboxEnabled=True,singleSelect=False)},'filter')
def cards(items):
    for j,(m,title) in enumerate(items):
        vis('kpi'+str(j),'card',(24+392*j,222,376,105),title,{'measure':m},{
          'categoryLabels':props(show=False),'labels':props(color=color([blue,teal,ink,purple][j]),fontSize=22.0 if m!='Selected plan' else 13.0,labelDisplayUnits=1.0,bold=True)},'card')
def label(dec=2):
    return props(show=True,color=color(ink),fontSize=10.0,labelDisplayUnits=1.0,labelPrecision=dec)
def legend():return props(show=True,position='Top',labelColor=color(slate),fontSize=10.0,showTitle=False)
def bar(k,box,title,group,metric,tip=None,dp=2,shade=blue):
    d={'Category':group,'Y':metric}
    if tip:d['Tooltips']=tip
    chart(k,'clusteredBarChart',box,title,d,metric,{'labels':label(dp),'dataPoint':props(defaultColor=color(shade))})
def matrix_format(heat=False):
    obj={'columnHeaders':props(fontColor=color(ink),backColor=color('#EAF0FF'),fontSize=10.0 if heat else 11.,bold=True,wordWrap=False),
        'values':props(fontSize=10.0 if heat else 11.,fontColorPrimary=color(ink),fontColorSecondary=color(ink),backColorPrimary=color(white),backColorSecondary=color('#F4F7FF'),wordWrap=False),
        'grid':props(gridVertical=False,gridHorizontal=True,gridHorizontalColor=color(edge),rowPadding=2.0 if heat else 4.0),
        'total':props(show=False)}
    if heat:
        obj['subTotals']=props(rowSubtotals=False,columnSubtotals=False)
        obj['rowHeaders']=props(fontColor=color(ink),fontSize=10.,wordWrap=False)
        obj['values'].append({'properties':{'backColor':{'solid':{'color':{'expr':{'Measure':{'Expression':{'SourceRef':{'Entity':'Flows'}},'Property':'Flow shade'}}}}}},
        'selector':{'data':[{'dataViewWildcard':{'matchingOption':1}}],'metadata':'Flows.Net flow'}})
    return obj
def navigation():
    return {'general':props(shapeType='leftArrow'),'icon':props(show=True,shapeType='leftArrow'),'text':props(show=True,text='Back to funds',fontSize=13.0,fontColor=color(blue))}
for i in range(5):
    page=[]
    headerName=f'Bluestock{i+1}.png'
    static[headerName]=header(i)
    res={'expr':{'ResourcePackageItem':{'PackageName':'RegisteredResources','PackageType':1,'ItemName':headerName}}}
    vis('header','image',(0,0,1600,107),'',{}, {'general':props(imageUrl=res),'imageScaling':props(imageScalingType='Fit')},'image')
    pars=[{'textRuns':[{'value':notes[i],'textStyle':{'fontFamily':'Segoe UI','fontSize':'10.5pt','color':slate}}]}]
    vis('note','textbox',(24,950,1552,44),'',{}, {'general':[{'properties':{'paragraphs':pars}}]},'note')
    if i==0:
        slicers([('Industry trend  /  Year','Industry.Year'),('Fund house comparison  /  Latest selected snapshot','Houses.Snapshot')])
        cards([('Industry AUM','Industry AUM  ·  lakh cr  (brief ₹81)'),('Monthly SIP','Monthly SIP  ·  cr'),('Folios','Folios  ·  crore'),('Scheme count','Schemes')])
        chart('aum','lineChart',(24,344,845,595),'Industry assets at month end  •  ₹ lakh crore',{'Category':'Industry.Month','Y':'Month AUM','Tooltips':'Inflow|SIP accounts'},'+Month',{'lineStyles':props(strokeWidth=3.)})
        bar('amc',(885,344,691,595),'Assets by fund house  •  ₹ lakh crore','Houses.House','AMC assets','AMC schemes')
    if i==1:
        slicers([('Fund house','Funds.House'),('Category','Funds.Category'),('Fund segment','Funds.Segment'),('Plan','Funds.Plan')])
        cards([('Fund count','Matching plans'),('Selected plan','Selected fund'),('Plan CAGR','Three-year CAGR'),('Plan score','Score  /  100')])
        chart('risk','scatterChart',(24,344,730,290),'Return vs risk  •  Bubble area reflects AUM',{'Category':'Funds.Fund','X':'CAGR 3Y','Y':'Risk','Size':'AUM cr','Tooltips':'Score|Sharpe'},None,
            {'categoryAxis':props(show=True,showAxisTitle=True,axisTitle='3-year CAGR (%)',fontSize=10.),'valueAxis':props(show=True,showAxisTitle=True,axisTitle='Annual volatility (%)',fontSize=10.)})
        chart('indexed','lineChart',(770,344,806,290),'Monthly NAV vs Nifty 100  •  3 Jan 2022 = 100',{'Category':'Prices.Month','Y':'Fund path|Nifty 100','Tooltips':'Unit NAV'},'+Month',{'legend':legend()})
        chart('ranking','tableEx',(24,650,1552,289),'Fund scorecard  •  Sort by a heading or right-click Fund for drill-through',
              {'Values':'Funds.Fund|Funds.amfi_code|Funds.Segment|Funds.Plan|Score|CAGR 3Y|Risk|Sharpe|Alpha|Max DD|Expense|AUM cr'},'Score',matrix_format())
    if i==2:
        slicers([('State or territory','Activity.State'),('Age group','Activity.Age'),('City tier','Activity.Tier')])
        cards([('Transactions','Transactions'),('Gross cr','Gross amount  ·  cr'),('Net cr','Net investment  ·  cr'),('Mean SIP','Mean SIP payment')])
        bar('states',(24,344,550,595),'Transaction amount by state  •  ₹ crore','Activity.State','Gross cr','Transactions|Net cr')
        chart('mix','donutChart',(590,344,442,290),'Transaction mix  •  by count',{'Category':'Activity.Kind','Y':'Transactions','Tooltips':'Gross cr'},'Transactions',
              {'legend':legend(),'labels':props(show=True,labelStyle='Percent of total',fontSize=10.)})
        bar('age',(1048,344,528,290),'Average SIP by age  •  ₹','Activity.Age','Mean SIP','SIP payments',0,teal)
        chart('volume','lineChart',(590,650,986,289),'Monthly transaction volume  •  count',{'Category':'Activity.Month','Y':'Transactions','Tooltips':'Gross cr|Net cr'},'+Month',{'lineStyles':props(strokeWidth=3.,showMarker=True)})
    if i==3:
        slicers([('Market year','Industry.Year'),('FY25 inflow category','Flows.Category')])
        cards([('SIP endpoint','Latest SIP inflow  ·  cr'),('Nifty close','Nifty 50  ·  points'),('Active accounts','Active SIP accounts  ·  cr'),('Accounts change','Accounts  ·  YoY growth')])
        chart('index','lineClusteredColumnComboChart',(24,344,1552,227),'Monthly SIP inflow (₹ crore, left) and Nifty 50 close (points, right)',
          {'Category':'Industry.Month','Y':'Inflow','Y2':'Nifty 50','Tooltips':'SIP accounts'},'+Month',
          {'valueAxis':props(show=True,secShow=True,secShowAxisTitle=True,secAxisTitle='Nifty 50',showAxisTitle=True,axisTitle='SIP inflow',labelDisplayUnits=1.,secLabelDisplayUnits=1.,fontSize=10.),'legend':legend()})
        chart('heat','pivotTable',(24,587,1035,352),'Monthly category inflows  •  FY25  /  ₹ crore',
              {'Rows':'Flows.Category','Columns':'Flows.Month','Values':'Net flow'},'+Month',matrix_format(True))
        bar('top',(1075,587,501,352),'Leading categories  •  FY25  /  ₹ crore','Flows.Category','Leaders',None,0,teal)
    if i==4:
        slicers([('Selected fund','Funds.Fund'),('Calendar year','Calendar.Year')],24,1290)
        vis('back','actionButton',(1330,124,246,83),'',{},navigation(),'back')
        cards([('Selected plan','Fund'),('AMFI code','AMFI code'),('Plan CAGR','Three-year CAGR'),('Plan risk','Annual volatility')])
        chart('path','lineChart',(24,344,1552,327),'Daily growth of 100  •  Selected fund and Nifty 100',{'Category':'Prices.Date','Y':'Daily path|Daily benchmark','Tooltips':'Daily NAV|Index close'},'+Date',{'legend':legend()})
        chart('prices','lineChart',(24,687,1552,252),'Daily NAV  •  ₹ per unit',{'Category':'Prices.Date','Y':'Daily NAV','Tooltips':'Daily path|Index close'},'+Date')
    pb.add_page(titles[i],page)
    pb._pages[-1].update(width=1600,height=1000)
out=Path('native');out.mkdir(exist_ok=True)
pbix=out/'bluestock_mf_dashboard.pbix'
static['Bluestock.json']=json.dumps(theme,indent=2,ensure_ascii=False).encode()
(out/'Bluestock.json').write_bytes(static['Bluestock.json'])
def style(layout):
    config=json.loads(layout['config'])
    config['themeCollection']['customTheme']={'name':'Bluestock.json','version':'5.63','type':1}
    layout['config']=js(config)
    layout['resourcePackages']=[{'resourcePackage':{'name':'RegisteredResources','type':1,'disabled':False,'items':[dict(type=201 if f.endswith('.json') else 100,path=f,name=f) for f in static]}}]
    layout['filters']='[]'
    for j,sec in enumerate(layout['sections']):
        sec['displayOption']=1
        pg={'objects':{'background':props(color=color(bg),transparency=0.)}}
        if j==4:
            col={'Column':{'Expression':{'SourceRef':{'Entity':'Funds'}},'Property':'Fund'}}
            fil=identifier('nav_filter')
            sec['filters']=js([dict(name=fil,expression=col,type='Categorical',howCreated=5)])
            pg.update(visibility=1,pageBinding={'name':'Pod','type':1,'parameters':[{'name':'Param1','boundFilter':fil,'asAggregation':False,'fieldExpr':col}]})
        sec['config']=js(pg)
        for vc in sec['visualContainers']:
            cfg=json.loads(vc['config'])
            k,title=spec[cfg['name']]
            cfg['layouts']=[{'id':0,'position':{name:vc[name] for name in ('x','y','z','width','height','tabOrder')}}]
            sv=cfg['singleVisual'];sv['drillFilterOtherVisuals']=True
            vc.setdefault('filters','[]')
            fmt={}
            if title:
                fmt['title']=props(show=True,text=title,fontColor=color(slate if k!='chart' else ink),fontSize=12. if k!='chart' else 13.0,bold=True,alignment='center' if k=='card' else 'left')
            if k not in ('note','image'):
                fmt['background']=props(show=True,color=color(white),transparency=0.)
                fmt['border']=props(show=True,color=color(edge),radius=11.)
                fmt['visualTooltip']=props(show=True)
            if k=='back':
                fmt['visualLink']=props(show=True,type='Back')
            if k=='image':
                cfg['howCreated']='InsertVisualButton'
                fmt['padding']=props(left=0.,right=0.,top=0.,bottom=0.)
            if k in ('image','note','back'):
                fmt['visualHeader']=props(show=False)
            sv['vcObjects']=fmt
            vc['config']=js(cfg)
    return layout
raw=pb.build()
with zipfile.ZipFile(io.BytesIO(raw)) as z:
    contents={k:z.read(k) for k in z.namelist()}
l=style(json.loads(contents['Report/Layout'].decode('utf-16-le')))
contents['Report/Layout']=js(l).encode('utf-16-le')
contents['[Content_Types].xml']=contents['[Content_Types].xml'].replace(b'</Types>',b'<Default Extension="png" ContentType="image/png" /></Types>')
for f,buf in static.items():contents['Report/StaticResources/RegisteredResources/'+f]=buf
with zipfile.ZipFile(pbix,'w',compression=zipfile.ZIP_DEFLATED) as z:
    for name,buf in contents.items():
        z.writestr(name,buf,compress_type=zipfile.ZIP_STORED if name=='DataModel' else zipfile.ZIP_DEFLATED)
issues=pb.validate(pbix.read_bytes())
print('Builder validation',issues,pb.build_warnings)
assert not issues
for s in l['sections']:
    print(s['displayName'],len(s['visualContainers']))
    for vc in s['visualContainers']:
        data=json.loads(vc['config'])['singleVisual']
        if data['visualType'] not in ('image','actionButton','textbox'):
            assert data['projections'] and vc['query'] and vc['dataTransforms']
print('Saved',pbix,pbix.stat().st_size)
