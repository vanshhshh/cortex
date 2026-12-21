"""Render the public M9 measurements and the supported runtime boundary."""
from identity import save,rect,text,line,node,sky,ice,muted,ink
from pathlib import Path

blue="#80aaff"


def panel(w,h,title):
    return rect(0,0,w,h,ink,14)+text(30,39,title,18,sky,600,True,2)


def arrow(x,y,w):
    return line(f"M{x} {y}h{w}m-7 -6 7 6 -7 6",sky,2)


def box(x,y,w,label,detail):
    return (rect(x,y,w,82,"#13263f",9)+rect(x,y+12,3,58,blue)+
            text(x+16,y+33,label,21,ice,600)+text(x+16,y+61,detail,17,muted))


def flow(file,title,rows):
    body=panel(900,178,title)
    for i,(head,sub) in enumerate(rows):
        x=30+294*i
        body+=box(x,66,250,head,sub)
        if i<2:
            body+=arrow(x+256,107,30)
    save(file,900,178,title,body)


def architecture():
    flow("architecture","01   /   FROM FILES TO EVIDENCE",
         [("Python workspace","Observe file changes"),("SQLite revisions","Update import supports"),("SDK or MCP","Return cited facts")])
    flow("memory-lifecycle","02   /   A DECLARED DEPENDENCY",
         [("Record a decision","Bind to api.py"),("Change api.py","Digest differs"),("Read the decision","Status becomes stale")])
    flow("context-pipeline","03   /   CONTEXT RETRIEVAL",
         [("Task words","Match names and paths"),("Collect evidence","Include matching notes"),("Bounded packet","Report any truncation")])
    flow("differential-execution","04   /   A NEGATIVE DEPENDENCY",
         [("Two JSON imports","No pickle imports"),("Replace one import","One JSON, one pickle"),("Rule contradicted","JSON still has support")])
    out=panel(900,500,"RUNTIME   /   ONE WORKSPACE")
    for i,(head,sub) in enumerate([("MCP client","stdio · tools/call"),("Python program","Runtime.invoke")]):
        out+=box(32+i*435,65,400,head,sub)
    out+=line("M232 147v23h436v-23M450 170v30m-6 -7 6 7 6 -7")
    for i,(label,detail) in enumerate([("Observe","Manifest · hash · parse"),("Commit","Deltas and supports"),("Answer","Verify or retrieve")]):
        out+=box(32+293*i,202,250,label,detail)
        if i<2:
            out+=arrow(288+293*i,243,30)
    out+=line("M450 284v36m-6 -6 6 6 6 -6M742 322v-36m-6 6 6 -6 6 6")
    out+=rect(32,323,835,88,"#163567",9)+text(54,358,"Project SQLite store",24,ice,600)
    out+=text(54,386,"Source revisions    /    Import evidence    /    Attributed notes    /    Write approvals",18)
    out+=text(32,462,"Callers receive revision, evidence and status. No model call is required.",20,muted)
    save("architecture-detail",900,500,"MCP and SDK share one transactional workspace",out)
    out=panel(900,334,"CLIENTS   /   VALIDATION BOUNDARY")
    for i,(left,right) in enumerate([("Codex CLI app-server","Discovery and tool calls"),("Python MCP client","Read, write and invalidate"),
                                   ("Claude Code","Discovery pending approval"),("Gemini CLI","Configuration only"),("Codex in VS Code","Interactive check pending")]):
        y=90+i*50
        out+=text(34,y,left,21)+line(f"M300 {y-7}h145","#315079",2)+node(445,y-7,5,sky if i<2 else muted)
        out+=text(472,y,right,21,sky if i<2 else muted)
    save("integration-map",900,334,"Integration validation by client",out)


def chart():
    out=panel(940,400,"M9   /   COST PER ENGINE     ·     LOWER IS BETTER")
    out+=rect(30,64,14,14,sky,3)+text(55,77,"Cortex",19)
    out+=rect(228,64,14,14,blue,3)+text(253,77,"Persistent cache",19)
    out+=text(580,77,"Both matched 720 / 720 checks",19,muted)
    for i,(label,unit,a,b,limit) in enumerate([
        ("Median sequence","ms","1298.511","297.658",1500),
        ("Total timed wall","s","26.959","5.650",30),
        ("Median retained","bytes","86019","24576",100000)]):
        y=115+i*93
        out+=text(30,y+18,label,21,ice,600)+text(30,y+44,unit,18,muted)
        for j in range(5):
            out+=line(f"M{266+j*123} {y-6}v52","#40516b",1)
        for j,v in enumerate([a,b]):
            out+=rect(266,y+24*j,round(492*float(v)/limit,2),16,[sky,blue][j],3)
            out+=text(778,y+15+j*24,v,20,ice,600,True)
        out+=text(263,y+65,"0",15,muted)+text(758-len(str(limit))*9,y+65,str(limit),15,muted)
    save("benchmark-overview",940,400,"Zero-based axes. Cortex used more time and storage on M9.",out)


def objectives():
    shapes=["M0 14V0H14M34 0H48V14M48 34V48H34M14 48H0V34M8 24H40M24 8V40",
            "M0 4H14L34 24H48M0 24H48M0 44H14L34 24",
            "M39 12A19 19 0 1 0 43 30M39 1V13H27M24 11V25L33 31",
            "M24 0 45 9V24Q44 40 24 48Q4 40 3 24V9ZM13 24 21 32 35 16"]
    out=panel(900,318,"GENERATION I   /   FOUR RESEARCH QUESTIONS")
    for i,(title,sub) in enumerate([("Capacity","What fits in a packet?"),("Efficiency","What can be reused?"),
                                    ("Continuity","What survives restart?"),("Correctness","Which claims went stale?")]):
        x,y=32+i%2*430,70+i//2*118
        out+=rect(x,y,405,100,"#102036",10)
        out+=line(shapes[i],sky,3,f'transform="translate({x+22} {y+26})"')
        out+=text(x+96,y+40,"0"+str(i+1)+"  "+title,23,ice,600)+text(x+96,y+72,sub,20,muted)
    save("objectives",900,318,"Capacity, efficiency, continuity and correctness",out)
    out=panel(920,174,"RESEARCH GENERATIONS   /   ONLY I IS AVAILABLE")
    for i,(title,stage) in enumerate([("Foundation","I   PREVIEW"),("Algorithms","II   PLANNED"),("Validation","III   FUTURE"),("Infrastructure","IV   VISION")]):
        x=32+220*i
        out+=line(f"M{x} 70h190",sky if not i else "#455b75",2)+node(x,70,5,sky if not i else muted)
        out+=text(x,108,title,21,ice,600)+text(x,140,stage,17,sky if not i else muted,400,True)
    save("research-roadmap",920,174,"Research roadmap",out)


if __name__=="__main__":
    architecture()
    objectives()
    chart()
