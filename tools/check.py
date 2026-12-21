"""Validate tracked docs, local anchors, artwork, workflow forms, metadata and recorded measurements."""
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import tomllib
from urllib.request import urlopen
from xml.etree import ElementTree as ET

import jsonschema
import yaml

if not __debug__:
    raise RuntimeError("Enable assertions")

paths=set(subprocess.check_output(["git","ls-files","-z"]).decode().strip("\0").split("\0"))
docs={p:Path(p).read_text(encoding="utf-8-sig") for p in paths if p.endswith(".md")}
anchors={p:{re.sub(r"[^\w -]","",h.lower()).replace(" ","-") for h in re.findall(
    r"^#+ (.+)$",doc,re.M)} for p,doc in docs.items()}
links=0
for name,doc in docs.items():
    for link in re.findall(r'(?:\]\(|(?:href|src|srcset)=")([^")]+)',doc):
        if link.startswith("https://"):
            continue
        file,_,anchor=link.partition("#")
        target=(Path(name).parent/file).resolve().relative_to(Path.cwd()).as_posix() if file else name
        assert target in paths, (name,link)
        if anchor:
            assert anchor in anchors[target],(name,link)
        links+=1

assets=Path(".github/assets")
for file in assets.glob("*.svg"):
    tree=ET.parse(file).getroot()
    assert tree.attrib["viewBox"] and tree.attrib["aria-label"]
    for tag in tree.iter():
        assert tag.tag.split("}")[-1] not in ("script","foreignObject","image","a")
        for k,v in tag.attrib.items():
            assert not k.startswith("on") and "href" not in k and "javascript:" not in v
    assert file.stat().st_size<50000
png=(assets/"cortex-social-preview.png").read_bytes()
assert struct.unpack(">II",png[16:24])==(1280,640) and len(png)<1000000
forms=list(Path(".github/ISSUE_TEMPLATE").glob("*.yml"))
assert len(forms)==6
for path in forms:
    form=yaml.safe_load(path.read_bytes())
    assert form["name"] and form["description"] and len(form["body"])>=2
workflow=yaml.load(Path(".github/workflows/validate.yml").read_bytes(),Loader=yaml.BaseLoader)
assert workflow["permissions"]=={"contents":"read"} and "pull_request_target" not in workflow["on"]
# Setuptools automatically includes root AUTHORS files as license metadata.
assert not list(Path(".").glob("AUTHORS*")), "Keep author credits under docs/ to preserve wheel metadata"
meta=tomllib.loads(Path("pyproject.toml").read_text())["project"]
assert meta["dependencies"]==Path("tools/runtime-audit.txt").read_text().splitlines()
citation=yaml.safe_load(Path("CITATION.cff").read_bytes())
assert citation["version"]==meta["version"]
assert meta["version"] in (assets/"version.svg").read_text(encoding="utf8")
schema=urlopen("https://raw.githubusercontent.com/citation-file-format/citation-file-format/1.2.0/schema.json",timeout=20).read()
assert hashlib.sha256(schema).hexdigest()=="0b8d22140da702d766df318dcff3a91af2f39521298dcf36d76315fd99cc169b"
jsonschema.validate(citation,json.loads(schema),format_checker=jsonschema.FormatChecker())
for value in ("1298.511","297.658","26.959","5.650","86019","24576"):
    assert value in docs["M9_REPORT.md"] and value in docs["benchmarks/README.md"]
    assert ">"+value+"<" in (assets/"benchmark-overview.svg").read_text(encoding="utf8")
print(len(docs),"documents,",links,"local links,",len(list(assets.glob("*.svg"))),"SVGs. CFF 1.2.0 and controls passed.")
