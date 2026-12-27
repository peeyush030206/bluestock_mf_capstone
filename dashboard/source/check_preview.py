from render import browser_opts
from playwright.sync_api import sync_playwright
from pathlib import Path
import re
with sync_playwright() as p:
    b=p.chromium.launch(**browser_opts())
    pg=b.new_page(viewport=dict(width=1600,height=1000),offline=True)
    javascript_errors=[]
    pg.on('pageerror',lambda x:javascript_errors.append(str(x)))
    pg.on('console',lambda m:javascript_errors.append(m.text[:180]) if m.type=='error' else None)
    pg.set_default_timeout(3600)
    pg.goto(Path('site/Dashboard.html').resolve().as_uri())
    loc=pg.locator
    ev=pg.evaluate
    txt=lambda k:loc(k).inner_text()
    count=lambda k:loc(k).count()
    inspect=lambda k:ev('''(s)=>Array.from(document.querySelectorAll(s)).map(n=>n.textContent.trim())''',k)
    tabs=lambda k:loc('nav button').nth(k).click()
    reset=lambda:loc('.reset').click()
    sel=lambda k,v:loc('#'+k).select_option(v)
    assert count('#industry .hpoint')==48 and count('#amc [data-tip]')==10
    assert '80.23' in txt('#stats') and '12.50' in txt('#amc')
    sel('trend','2023')
    assert count('#industry .hpoint')==12 and 'Jan 2023' in txt('#industry')
    sel('snapshot','2022-03')
    assert 'Mar 2022' in txt('#amc')
    reset()
    loc('#industry .hpoint rect').nth(17).hover()
    assert 'Jun 2023' in txt('#tip')
    print('Industry filters and tooltip passed')
    tabs(1)
    assert count('#risk [data-click]')==40 and count('tbody tr')==40
    assert '84.36' in txt('#stats') and count('#idx .hpoint')==53
    loc('thead button').nth(2).click()
    assert '10.64' in loc('tbody tr').first.inner_text()
    loc('tbody tr button').first.click()
    assert 'HDFC Top 100' in txt('#detail') and count('#daily .hpoint')==1150
    sel('dy','2022')
    assert 240<count('#daily .hpoint')<270
    pg.keyboard.press('Escape')
    assert not loc('#detail').is_visible()
    reset()
    loc('#risk [data-click]').last.click()
    assert '148567' in txt('#stats')
    loc('tbody tr').nth(3).click()
    assert 'Kotak' in txt('#stats')
    loc('.open').click()
    assert 'Kotak' in txt('#detail') and count('#daily .hpoint')==1150
    loc('.close').click()
    sel('House','HDFC');sel('Category','Equity');sel('Plan','Direct')
    assert 0<count('tbody tr')<10
    for name in inspect('tbody tr td:first-child'):assert 'HDFC' in name and '· D' in name,name
    sel('Segment','Liquid')
    assert count('tbody tr')==0 and 'Reset' in txt('#stats')
    reset()
    print('Plan filtering, sorting, row and bubble selection, NAV detail, NAV period and reset passed')
    tabs(2)
    assert count('#states [data-tip]')==12 and count('#mix [data-tip]')==3 and count('#volume .hpoint')==17 and count('#ages [data-tip]')==5
    assert '32,778' in txt('#stats') and '103.25' in txt('#stats') and '11,018' in txt('#stats')
    sel('s2','T30')
    assert '21,719' in txt('#stats') and '11,044' in txt('#stats')
    sel('s0','Punjab');sel('s1','26-35')
    assert count('#states [data-tip]')==1 and count('#ages [data-tip]')==1
    reset()
    print('Investor totals and multi-filter interactions passed')
    tabs(3)
    assert count('#combo .hpoint')==48 and count('#heat [data-tip]')==144 and count('#leaders [data-tip]')==5
    assert '4,51,275' in txt('#leaders') and '+10.0%' in txt('#stats')
    sel('market','2022');assert count('#combo .hpoint')==12 and 'Prior year' in txt('#stats')
    sel('flowcat','Gilt')
    assert count('#heat [data-tip]')==12 and count('#leaders [data-tip]')==1 and 'Gilt' in txt('#leaders')
    reset()
    loc('#heat [data-tip] rect').first.hover()
    assert 'Liquid' in txt('#tip') and 'Apr 2024' in txt('#tip')
    print('Time and category filters, FY25 ranking, cell hover and YoY availability passed')
    for width in (1600,1366,1024):
        pg.set_viewport_size(dict(width=width,height=1000))
        for i in range(4):
            tabs(i)
            assert ev('Array.from(document.querySelectorAll("section")).every(p=>p.querySelector("[data-tip]"))')
            assert ev('document.documentElement.scrollWidth')<=width+1
            issues=ev('''Array.from(document.querySelectorAll("svg text")).filter(n=>{let b=n.getBoundingClientRect(),c=n.closest("section").getBoundingClientRect();return b.x<c.x-1 || b.right>c.right+1 || b.y<c.y || b.bottom>c.bottom}).map(n=>n.textContent)''')
            assert not issues,(width,i,issues)
    assert not javascript_errors,javascript_errors
    b.close()
    print('12 viewport/page checks passed offline, no JavaScript errors')
