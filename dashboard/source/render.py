from pathlib import Path
import fitz,sys,os
from playwright.sync_api import sync_playwright
from PIL import Image
def snap(name,i):
    im=Image.open(name)
    im.thumbnail((1080,675))
    im.save('check/p'+str(i+1)+'.png')
def browser_opts():
    opts = {'args':['--disable-gpu']}
    if os.environ.get('CHROMIUM_PATH'):opts['executable_path']=os.environ['CHROMIUM_PATH']
    return opts
def render():
    d=fitz.open()
    toc=[]
    Path('check').mkdir(exist_ok=True)
    with sync_playwright() as p:
        b=p.chromium.launch(**browser_opts())
        page=b.new_page(viewport=dict(width=1600,height=1000),device_scale_factor=2,offline=True)
        errors=[]
        def onerror(x):
            print(x);errors.append(str(x))
        page.on('pageerror',onerror)
        page.on('console',lambda m:print(m.text[:350]) if m.type=='error' else None)
        page.set_default_timeout(5000)
        page.goto(Path('site/Dashboard.html').resolve().as_uri())
        page.evaluate('document.fonts.ready')
        page.mouse.move(0,0)
        for i in range(4):
            page.evaluate('init('+str(i)+')')
            page.wait_for_timeout(100)
            title=page.title()
            n=page.locator('#title').inner_text()
            print(i,n,page.locator('#stats .big').all_inner_texts())
            print(page.evaluate('[...document.querySelectorAll(".chart")].map(h=>[h.parentElement.id,h.clientWidth,h.clientHeight, h.firstChild.clientHeight])'))
            file='site/Page_'+str(i+1)+'.png'
            page.screenshot(path=file)
            snap(file,i)
            pdf=page.pdf(print_background=True,prefer_css_page_size=True,margin={'top':'0px','bottom':'0px','left':'0px','right':'0px'})
            tmp=fitz.open(stream=pdf,filetype='pdf')
            assert len(tmp)==1
            toc.append([1,n,i+1])
            d.insert_pdf(tmp)
        page.evaluate("init(1);showDetail(selected)")
        page.mouse.move(2,2)
        page.screenshot(path='check/zoom.png',scale='css')
        im=Image.open('check/zoom.png')
        im.thumbnail((920,575));im.save('check/nav.png')
        assert not errors
        b.close()
    d.set_toc(toc)
    d.set_metadata({'title':'Mutual fund analytics | Bluestock','author':'Peeyush Kandale','subject':'Four-page companion report from the Power BI data model','creator':'Bluestock capstone · offline dashboard view'})
    d.save('site/Dashboard.pdf',garbage=4,deflate=True)
    d.close()
    doc=fitz.open('site/Dashboard.pdf')
    for k,p in enumerate(doc):
        p.get_pixmap(matrix=fitz.Matrix(.75,.75)).save('check/pdf'+str(k+1)+'.png')
        assert toc[k][1] in p.get_text()
        print(k+1,len(p.get_text()),p.rect)
if __name__=='__main__':render()
