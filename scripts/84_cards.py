"""Generate exact-data 1200 x 630 social cards with bundled fonts and Chrome."""
import base64
import html
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

WEB=Path(__file__).resolve().parents[1]/"web"
DATA=WEB/"public/data"
OUT=WEB/"public/cards"


def fonts():
    for family,path in [("Inter","@fontsource-variable/inter/files/inter-latin-wght-normal.woff2"),
                        ("Mono","@fontsource/ibm-plex-mono/files/ibm-plex-mono-latin-400-normal.woff2")]:
        encoded=base64.b64encode((WEB/"node_modules"/path).read_bytes()).decode()
        yield f"@font-face{{font-family:{family};src:url(data:font/woff2;base64,{encoded})}}"


def usd(n):
    for unit,k in (("T",1e12),("B",1e9),("M",1e6)):
        if abs(n)>=k:
            return f"{'-' if n<0 else ''}${abs(n)/k:.3f}{unit}"
    return f"${n:,}"


def render(page,t):
    c=json.loads((DATA/(t+".json")).read_bytes())
    i,prev=c["focus"]
    if t=="JNJ":
        i=next(i for i,l in enumerate(c["lines"]) if c["tags"][l[0]]["label"]=="Revenue"
               and l[2:4]==["2022-01-03","2023-01-01"])
        prev=c["lines"][i][4][0][0]
    tag,unit,start,end,versions=c["lines"][i]
    assert unit=="USD"
    pos=next(j for j,v in enumerate(versions) if v[0]==prev)
    (_,a),(later,b)=versions[pos:pos+2]
    f,g=c["filings"][prev],c["filings"][later]
    title=html.escape(c["tags"][tag]["label"])
    name=html.escape(c["meta"]["name"])
    period=f"{start} to {end}" if start else f"As of {end}"
    source=lambda v: f"{v['form']} / {v['date']}<br>{v['accn']}"
    page.locator("main").evaluate("""(node,markup)=>node.innerHTML=markup""",f"""
      <header><b><i>///</i> Restated</b><span>SEC FILING HISTORY &nbsp; / &nbsp; {t}</span></header>
      <article>{name}</article>
      <h1>{title}</h1><p>{period} &nbsp; / &nbsp; USD</p>
      <section><div>{usd(a)}<p>{source(f)}</p></div><i>→</i><div>{usd(b)}<p>{source(g)}</p></div></section>
      <footer><strong>{100*(b-a)/abs(a):+.2f}%</strong> <span>restated-filings.vercel.app/c/{t}</span></footer>""")
    page.evaluate("""async()=>{await document.fonts.ready;
      for(const el of document.querySelectorAll('article,h1,section div')){
        while(el.scrollWidth>el.clientWidth && parseFloat(getComputedStyle(el).fontSize)>22)
          el.style.fontSize=(parseFloat(getComputedStyle(el).fontSize)-1)+'px'
      }}""")
    assert page.evaluate("document.body.scrollWidth===1200 && document.body.scrollHeight===630"),t
    page.screenshot(path=str(OUT/(t+".png")))


if __name__=="__main__":
    OUT.mkdir(exist_ok=True,parents=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True)
        page=browser.new_page(viewport=dict(width=1200,height=630))
        page.set_content("<style>"+"".join(fonts())+"""
        *{box-sizing:border-box;margin:0}body{background:#101112;color:#f7f6f3;font-family:Inter}
        main{height:630px;padding:44px 64px}header,footer,section{display:flex;justify-content:space-between;align-items:center}
        header{border-bottom:1px solid #383839;padding-bottom:24px}b{font-size:32px;letter-spacing:-1.6px}
        i,strong,section div:last-child{color:#ff6159;font-style:normal}p,span,article{font:20px/1.45 Mono;letter-spacing:0;color:#b9b9b9}
        article{margin-top:32px;white-space:nowrap;height:34px}h1{font-size:60px;letter-spacing:-3px;font-weight:570;white-space:nowrap;height:78px}
        section{margin:35px 0 30px;font-size:74px;font-weight:570;letter-spacing:-4px}section div{width:46%;white-space:nowrap}
        section div:last-child{text-align:right}section i{font-weight:400;font-size:52px}section p{margin-top:8px;font-size:17px}
        footer{border-top:1px solid #383839;padding-top:24px}strong{font:30px Mono}
        </style><main></main>""")
        for meta in json.loads((DATA/"index.json").read_bytes()):
            render(page,meta["ticker"])
        browser.close()
    print(len(list(OUT.glob("*.png"))),"cards")
