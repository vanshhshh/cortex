"""Render original SVG artwork and a shortened transcript. Requires local Chrome."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from identity import A, ink, muted, ice, sky, text, rect, node
from xml.etree import ElementTree as ET


def capture(browser, source, target):
    tag=ET.parse(source).getroot()
    size={k:int(tag.attrib[k]) for k in ("width","height")}
    page=browser.new_page(viewport=size,reduced_motion="reduce")
    page.goto(source.resolve().as_uri())
    page.screenshot(path=str(target))
    page.close()


def terminal():
    lines=(A/"terminal.txt").read_text().splitlines()
    assert len(lines)==13
    base=rect(0,0,900,392,ink,14)+text(36,40,"CORTEX   /   LOCAL SESSION",18,muted,600,True,2)
    base+=node(844,34,5,sky)+rect(32,61,836,1,"#304464")
    groups=(lines[:3],lines[3:7],lines[7:11],lines[11:])
    scenes=[]
    for i,section in enumerate(groups):
        body=text(36,114,["Reinstall package","Resolve evidence","Edit a dependency","Read across revisions"][i],28,ice,600)
        for j,s in enumerate(section):
            body+=text(36,168+41*j,s.replace(" ","\u00a0"),22,sky if not s.startswith(" ") else muted,400,True)
        for j in range(4):
            body+=rect(36+j*209,348,194,4,sky if i==j else "#223853",2)
        scenes.append(body)
    # A complete last frame remains visible in renderers that disable animation.
    animation="".join(f'<g opacity="0">{s}<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.01;0.99;1" begin="{i*4}s" dur="4s"/></g>'
                      for i,s in enumerate(scenes[:3]))
    card=f'<g>{scenes[3]}<animate attributeName="opacity" values="0;0;1" keyTimes="0;0.999;1" dur="12s" fill="freeze"/></g>'
    from identity import save
    save("terminal-demo",900,392,"Recorded terminal output. Full transcript in terminal.txt",base+card+animation)


if __name__=="__main__":
    terminal()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome")
        for src,dst in [("social","social-preview"),("avatar","avatar"),("banner-static","banner-static")]:
            capture(browser,A/f"cortex-{src}.svg",A/f"cortex-{dst}.png")
        browser.close()
