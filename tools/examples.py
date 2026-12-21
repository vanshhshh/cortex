"""Check documentation against an installed wheel in an isolated temporary project."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as directory:
    work=Path(directory)
    (work/"cortex").mkdir()
    for name in ("runtime","workspace"):
        file=f"cortex/{name}.py"
        (work/file).write_bytes((root/file).read_bytes())
    for doc in ("README.md","docs/sdk.md"):
        source=(root/doc).read_text(encoding="utf8")
        for code in re.findall(r"^~~~python\n(.*?)^~~~",source.replace(chr(96)*3,"~~~"),re.S|re.M):
            subprocess.run([sys.executable,"-I","-c",code],cwd=work,check=True)

    def cli(*args):
        result=subprocess.run([sys.executable,"-I","-m","cortex",*args],cwd=work,
                              text=True,capture_output=True,check=True)
        return json.loads(result.stdout)

    cli("init")
    cli("ingest",".")
    cli("sync")
    answer=cli("ask","find class Runtime")
    assert cli("explain",answer["id"])==answer and answer["evidence"]
    assert cli("ask","changes")["route"]=="changes"
    assert cli("stats")["files"]==2 and cli("benchmark")["matches"]
    cli("discover")
    for agent in ("codex","claude","gemini"):
        assert not cli("connect",agent,"--dry-run")["registered"]
        assert cli("connect",agent,"--yes")["matching"]
        assert cli("doctor")["legacy"]["integrity"]=="ok"
        assert not cli("disconnect",agent,"--yes")["registered"]
