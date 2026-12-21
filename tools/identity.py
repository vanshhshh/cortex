"""Original Cortex vector artwork. Run from the project root."""
from pathlib import Path
from html import escape

A = Path(".github/assets")
A.mkdir(parents=True, exist_ok=True)
ink, sky, ice, muted = "#080e19", "#67e8f9", "#f4f8ff", "#abc0d8"


def save(name,w,h,title,body):
    data = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">'
            f'<title>{escape(title)}</title>{body}</svg>\n')
    (A/(name+".svg")).write_text(data,encoding="utf8",newline="\n")


def text(x,y,label,size=20,color=ice,weight=400,mono=False,space=0):
    family = "Consolas,monospace" if mono else "Arial,Helvetica,sans-serif"
    return (f'<text x="{x}" y="{y}" fill="{color}" font-family="{family}" '
            f'font-size="{size}" font-weight="{weight}" letter-spacing="{space}">{escape(label)}</text>')


def rect(x,y,w,h,fill,r=0):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}"/>'


def line(d,c=sky,t=2,extra=""):
    return f'<path d="{d}" stroke="{c}" stroke-width="{t}" fill="none" {extra}/>'


def node(x,y,r=4,c=sky):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>'


def mark(x,y,s,c=ice,a=sky):
    return (f'<g transform="translate({x} {y}) scale({s/100:g})">'
            +line("M89 26 50 4 10 27V73L50 96 89 74",c,9)
            +line("M74 39 50 25 28 38V62L50 75 74 61",a,8)
            +f'<path d="M46 44H83V38L95 50 83 62V56H46Z" fill="{c}"/></g>')


def word(x,y,s,c=ice):
    paths=["M50 12Q45 3 28 3Q4 3 4 31Q4 59 28 59Q45 59 50 50",
           "M28 3Q4 3 4 31Q4 59 28 59Q52 59 52 31Q52 3 28 3Z",
           "M6 62V5H32Q51 5 51 21Q51 37 32 37H7M31 37L52 61",
           "M1 5H55M28 5V62","M52 5H6V57H52M6 31H44","M3 3L53 59M53 3L3 59"]
    return f'<g transform="translate({x} {y}) scale({s})">'+''.join(
        line(d,c,9,f'transform="translate({i*73} 0)"') for i,d in enumerate(paths))+"</g>"


def logos():
    for suffix,c,a,bg in [("logo",ice,sky,ink),("icon",ink,"#087cae",None),
                          ("mono",ink,ink,None),("logo-light",ink,"#087cae","#eff6ff"),
                          ("logo-dark",ice,sky,ink),("avatar",ice,sky,ink)]:
        save("cortex-"+suffix,128,128,"Cortex",(rect(0,0,128,128,bg,0 if suffix=="avatar" else 24)
             if bg else "")+mark(14,14,100,c,a))
    save("cortex-wordmark",610,132,"Cortex",rect(0,0,610,132,ink,16)+mark(24,16,100)+word(156,35,1))
    alternatives = line("M94 76 134 52 174 76 134 100Z M94 95 134 119 174 95 M94 114 134 138 174 114",sky,7)
    alternatives += line("M341 95Q300 48 300 95T341 95Q382 48 382 95T341 95",ice,8)+node(341,95,8)
    save("concepts",680,220,"Strata, Loop and Relay",rect(0,0,680,220,ink,16)+alternatives+
         mark(500,48,98)+text(84,188,"01  Strata")+text(300,188,"02  Loop")+text(501,188,"03  Relay",20,sky))


def hero(light=False,motion=False,social=False):
    h=640 if social else 416
    c,a,m,b=("#0c203a","#04668e","#395579","#eff6ff") if light else (ice,sky,muted,ink)
    grid="#9db7d6" if light else "#2c4767"
    out=rect(0,0,1280,h,b,0 if social else 18)
    out+=f'''<defs><pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse">
    <circle cx="2" cy="2" r="1.2" fill="{grid}"/></pattern>
    <radialGradient id="halo"><stop stop-color="#277cff" stop-opacity=".23"/>
    <stop offset="1" stop-color="#277cff" stop-opacity="0"/></radialGradient></defs>'''
    if motion:
        out+='<style>@keyframes trace{to{stroke-dashoffset:-420}}@media(prefers-reduced-motion:no-preference){.pulse{animation:trace 9s linear infinite}}</style>'
    y=(h-416)//2
    out+=f'<g transform="translate(0 {y})">'
    out+=rect(640,-y,640,h,"url(#dots)")+rect(580,-150,820,720,"url(#halo)")
    for i in range(8):
        yy=96+i*32
        d=f"M{684+(i%3)*34} {yy}h{70+12*(i%3)}l75 {35 if i<4 else -35}H935"
        out+=line(d,grid,1.6)
        if i%2:
            out+=line(d,a,2,'class="pulse" stroke-dasharray="14 406" stroke-dashoffset="-76"')
        out+=line(f"M1030 {yy}h110l50 {-36 if i<4 else 36}h90",grid,1.5)
    for i in range(3):
        off=260-i*52
        base=["#102548","#143565","#173f77"][i] if not light else ["#b9d6fb","#d2e5ff","#f5faff"][i]
        edge=["#3469bd","#458aef",a][i]
        out+=f'<g transform="translate(965 {off})"><path d="M-200 0 0 -106 200 0 0 106Z" fill="{base}" stroke="{edge}" stroke-width="2"/>'
        out+=line("M-200 0v11L0 117 200 11V0",edge,2)
        for j in range(-3,4):
            out+=line(f"M{-100+j*25} {-53-j*13.25}l200 106 M{100+j*25} {-53+j*13.25}l-200 106",edge,1,'opacity=".21"')
        out+=line("M-154 0 0 81 154 0",edge,2,'class="pulse" stroke-dasharray="36 384"')
        for x,dy in [(-200,0),(200,0),(0,106)]:
            out+=node(x,dy,4.5,edge)
        out+="</g>"
    out+='<g transform="matrix(1.75 .92 -1.75 .92 965 64)">'+mark(0,0,100,c,a)+'</g>'
    for x,yy in [(765,156),(1165,156),(965,262)]:
        out+=line(f"M{x} {yy}v104",a,1.5,'stroke-dasharray="4 5"')
        out+=node(x,yy,5,c)
    out+=mark(57,76,103,c,a)+word(190,91,1.14,c)
    out+=text(64,250,"Persistent intelligence infrastructure.",34,c,600)
    out+=text(64,298,"Context. Computation. Continuity. Correctness.",25,m)
    out+=line("M65 345h34",a,3)+text(114,351,"GEN I   /   RESEARCH PREVIEW",17,a,600,True,2)
    out+="</g>"
    title="CORTEX · Persistent intelligence infrastructure. Context. Computation. Continuity. Correctness."
    name="social" if social else "banner-light" if light else "banner" if motion else "banner-static"
    save("cortex-"+name,1280,h,title,out)


if __name__=="__main__":
    for file,label,width in [("version","v0.2.0",70),("python","Python 3.11+",116),
                             ("preview","Research preview",154),("mcp","MCP / stdio",108),("ci","CI status",88)]:
        save(file,width,26,label,rect(0,0,width,26,"#152b45",6)+node(10,13,3,sky)+text(19,18,label,13,ice,600))
    logos()
    mobile = rect(0,0,660,235,ink,18)+mark(28,24,96)+word(151,39,1.06)
    mobile += text(32,164,"Persistent intelligence infrastructure.",30,ice,600)
    mobile += text(32,206,"Context. Computation. Continuity. Correctness.",25,sky)
    save("cortex-banner-mobile",660,235,"Cortex research preview",mobile)
    hero()
    hero(motion=True)
    hero(light=True)
    hero(social=True)
