"""Approximate GitHub Markdown with local CSS and Chromium. No remote asset requests."""
from pathlib import Path
from markdown_it import MarkdownIt
from playwright.sync_api import sync_playwright
import sys
import re

root=Path.cwd()
folder=Path(sys.argv[1]).resolve()
folder.mkdir(parents=True,exist_ok=True)
css=Path(sys.argv[2]).read_text(encoding="utf8")
md=MarkdownIt("gfm-like",{"html":True})
source=Path("README.md").read_text(encoding="utf8")
# Remote count badges are not rendered in this private, offline preview.
source=re.sub(r"\[!\[([^\]]+)\]\(https://img\.shields\.io/[^)]+\)\]","[\\1]",source)
html=md.render(source)
preview=folder/"preview.html"
preview.write_text('<!doctype html><meta charset=utf-8><base href="'+root.as_uri()+'/"><style>'+css+
    'body{margin:0} article{max-width:900px;padding:24px;margin:auto}picture img{display:block} '
    '@media(max-width:600px){article{padding:12px}}@media(prefers-color-scheme:dark){body{background:#0d1117}}</style>'
    +'<article class="markdown-body">'+html+'</article>',encoding="utf8")

with sync_playwright() as pw:
    browser=pw.chromium.launch(channel="chrome")
    print("Chrome",browser.version)
    for mode in ("light","dark"):
        for w in (1040,390):
            page=browser.new_page(viewport={"width":w,"height":900},color_scheme=mode)
            page.route("https://**/*",lambda r:r.abort())
            page.goto(preview.as_uri())
            page.wait_for_timeout(300)
            page.evaluate("document.querySelector('details').open=true")
            page.wait_for_timeout(500)
            bad=page.evaluate("Array.from(document.images).filter(e=>!e.naturalWidth).map(e=>e.src)")
            assert not bad,bad
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            print(mode,w,page.locator("picture img").evaluate("e=>e.currentSrc.split('/').pop()"))
            page.screenshot(path=str(folder/f"{mode}-{w}.png"),full_page=True)
            page.screenshot(path=str(folder/f"top-{mode}-{w}.png"))
            if mode=="dark" and w==1040:
                page.emulate_media(reduced_motion="reduce")
                page.wait_for_timeout(250)
                assert "static" in page.locator("picture img").evaluate("e=>e.currentSrc")
            page.close()
    page=browser.new_page(viewport={"width":920,"height":720})
    for file in sorted(Path(".github/assets").glob("*.svg")):
        page.goto(file.resolve().as_uri())
        bad=page.evaluate("""Array.from(document.querySelectorAll("text")).filter(e=>{
        const b=e.getBoundingClientRect(),r=e.ownerSVGElement.getBoundingClientRect();
        return b.right>r.right+1||b.bottom>r.bottom+1||b.left<r.left-1}).map(e=>e.textContent)""")
        if bad:
            raise ValueError((str(file),bad))
        if file.stem=="cortex-banner":
            page.screenshot(path=str(folder/"motion-a.png"))
            page.wait_for_timeout(700)
            page.screenshot(path=str(folder/"motion-b.png"))
            assert (folder/"motion-a.png").read_bytes()!=(folder/"motion-b.png").read_bytes()
        if file.stem in ("concepts","benchmark-overview","architecture-detail","terminal-demo","objectives"):
            page.locator("svg").screenshot(path=str(folder/(file.stem+".png")))
    browser.close()
