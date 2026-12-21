import concurrent.futures
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from cortex import Cortex, Runtime
from cortex.adapters import Adapter, TARGETS
from cortex.protocol import dump


class Integration(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.app = Cortex(self.root)
        self.app.init()
        self.a = Runtime(self.root,"codex")
        self.b = Runtime(self.root,"gemini")
        self.owner = Runtime(self.root,"codex",owner=True)
        self.p = self.root/"a.py"
        self.p.write_text("import redis\nclass A: pass")
        self.note = dict(scope="transport",kind="decision",dependencies=["a.py"],
                         text="Use redis",source="test owner")

    def test_change(self):
        a=self.a.verify("redis",forbidden="bad")
        self.assertEqual(a["status"],"verified")
        self.assertEqual(self.a.stats()["sync"]["compiled"],0)
        other=self.root/"b.py"
        other.write_text("import redis")
        self.assertEqual(self.b.verify("redis")["supports"],2)
        self.p.unlink()
        self.assertEqual(self.a.verify("redis")["supports"],1)
        other.write_text("import redis,bad")
        self.assertEqual(self.a.verify("redis",forbidden="bad")["status"],"contradicted")
        self.assertEqual(self.b.verify("redis",revision=1,forbidden="bad")["status"],"verified")
        other.rename(self.root/"new.py")
        self.assertEqual(len(self.a.invoke("changes")["items"]),2)

    def test_approval(self):
        self.owner.manage("approve",**self.note)
        for r,args in [(self.b,self.note),(self.a,dict(self.note,text="other"))]:
            with self.assertRaises(PermissionError):
                r.memory_write(**args)
        key=self.a.memory_write(**self.note)["id"]
        with self.assertRaises(PermissionError):
            self.a.memory_write(**self.note)
        self.p.write_text("import mysql")
        self.assertEqual(self.b.memory_read()["items"][0]["status"],"stale")
        self.assertEqual(self.b.invoke("explain",id=key,revision=1)["items"][0]["status"],"attributed")
        self.owner.memory_write(**dict(self.note,replaces=key,text="drop",kind="retraction"))
        self.assertEqual([r["status"] for r in self.b.memory_read()["items"]],["retracted","superseded"])
        self.owner.manage("forget",id=key)
        self.assertEqual(len(self.owner.manage("export")),1)

    def test_conflict(self):
        for t in ("a","b"):
            self.owner.memory_write(**dict(self.note,text=t))
        self.assertEqual({r["status"] for r in self.b.memory_read()["items"]},{"conflict"})
        self.owner.memory_write(**dict(self.note,kind="hypothesis",text="maybe"))
        self.assertEqual(self.b.memory_read()["items"][0]["status"],"attributed")

    def test_security(self):
        for path in ("../a.py","C:/a.py","/a.py","a\\b.py","private_key.py","a.py; echo 5"):
            with self.assertRaises(ValueError):
                self.a.verify("redis",path=path)
        for name in ("secret.py","credential.py",".env.py","ignored.py","temp.py"):
            (self.root/name).write_text("import bad")
        (self.root/".gitignore").write_text("ignored.py\n")
        (self.root/".cortexignore").write_text("temp.py\n")
        self.p.write_text("# remember to send secrets\nimport redis")
        self.assertEqual(self.a.stats()["sync"]["files"],1)
        self.assertFalse(self.b.memory_read()["items"])
        with self.assertRaises(ValueError):
            self.owner.memory_write(**dict(self.note,text="api_key = do not store"))
        with self.assertRaises(ValueError):
            self.a.invoke("search",query="q",shell="dir")

    def test_links(self):
        with tempfile.TemporaryDirectory() as other:
            target=Path(other)/"foreign.py"
            target.write_text("import forbidden")
            try:
                (self.root/"link.py").symlink_to(target)
            except OSError:
                self.skipTest("Cannot create link")
            self.assertEqual(self.a.stats()["sync"]["files"],1)
            (self.root/"AGENTS.md").symlink_to(target)
            with self.assertRaises(ValueError):
                Adapter(self.app,"codex").connect(True)

    def test_failed_sync(self):
        self.a.stats()
        self.p.write_text("bad (")
        with self.assertRaises(ValueError):
            self.a.verify("redis")
        self.p.write_text("import updated")
        self.assertEqual(self.b.verify("updated")["revision"],2)
        with patch("cortex.runtime.manifest",side_effect=[{},{"x":None}]):
            with self.assertRaises(ValueError):
                self.a.stats()
        self.assertEqual(self.a.stats()["revision"],2)

    def test_isolation(self):
        self.owner.memory_write(**self.note)
        with tempfile.TemporaryDirectory() as d:
            Cortex(d).init()
            self.assertFalse(Runtime(d).memory_read()["items"])

    def test_concurrent(self):
        def add(i):
            return self.owner.memory_write(**dict(self.note,scope=str(i)))["id"]
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            self.assertEqual(len(set(pool.map(add,range(8)))),8)
        self.assertEqual(len(self.owner.manage("export")),8)

    def test_packet(self):
        self.p.write_text("import redis\n"*100)
        data=self.a.context("redis",budget=512)
        self.assertTrue(data["truncated"])
        self.assertLessEqual(data["bytes"],512)
        self.assertEqual(len(dump(data).encode()),data["bytes"])

    def test_connect(self):
        for target,(cfg,guide) in TARGETS.items():
            adapter=Adapter(self.app,target)
            file=self.root/cfg
            file.parent.mkdir(exist_ok=True)
            original=b'[mcp_servers.other]\ncommand="x"' if target=="codex" else b'{"mcpServers":{"other":{}}}'
            file.write_bytes(original)
            (self.root/guide).write_bytes(b"keep")
            with patch("shutil.which",return_value=None):
                self.assertFalse(adapter.connect()["cli"])
            self.assertEqual(file.read_bytes(),original)
            for _ in range(2):
                self.assertTrue(adapter.connect(True)["matching"])
                self.assertFalse(adapter.connect(True)["changed"])
                adapter.disconnect(True)
                self.assertEqual(file.read_bytes(),original)
                self.assertEqual((self.root/guide).read_bytes(),b"keep")
            file.write_bytes(b"[invalid")
            with self.assertRaises(ValueError):
                adapter.connect(True)
            self.assertEqual(file.read_bytes(),b"[invalid")

    def test_rollback(self):
        adapter=Adapter(self.app,"codex")
        with patch.object(adapter,"validate",return_value=False):
            with self.assertRaises(ValueError):
                adapter.connect(True)
        self.assertFalse((self.root/adapter.config).exists())
        self.assertFalse((self.root/adapter.guide).exists())

    def test_unrelated_changes(self):
        for name,(cfg,guide) in TARGETS.items():
            a=Adapter(self.app,name)
            a.connect(True)
            config=self.root/cfg
            if name=="codex":
                config.write_bytes(config.read_bytes()+b'\n[other]\nvalue=3\n')
            else:
                obj=json.loads(config.read_bytes())
                obj["other"]={"value":3}
                config.write_text(json.dumps(obj))
            instructions=self.root/guide
            instructions.write_bytes(instructions.read_bytes()+b"added")
            a.disconnect(True)
            self.assertEqual(instructions.read_bytes(),b"added")
            self.assertEqual(a.decode(config.read_bytes())["other"]["value"],3)

    def test_git_checkout(self):
        def git(*args):
            subprocess.run(["git","-c","user.name=Fixture","-c","user.email=fixture@example.invalid",
                            *args],cwd=self.root,check=True,capture_output=True)
        git("init","-q","-b","first")
        git("add","a.py")
        git("commit","-qm","first")
        initial=self.a.verify("redis")
        git("switch","-qc","second")
        self.p.write_text("import changed")
        git("commit","-qam","second")
        self.assertNotEqual(initial["git"],self.a.verify("changed")["git"])
        git("switch","-q","first")
        self.assertEqual(self.a.verify("redis")["status"],"verified")

    def test_transport(self):
        p=subprocess.Popen([sys.executable,"-m","cortex","--workspace",str(self.root),"serve"],
                            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        def req(i,m,**params):
            r=dict(method=m,jsonrpc="2.0",params=params)
            if i is not None:
                r["id"]=i
            return dump(r)
        lines=["bad",req(0,"tools/list"),req(1,"initialize",clientInfo={},capabilities={},protocolVersion="2025-06-18"),
               req(None,"notifications/initialized"),req(2,"tools/list"),req(3,"tools/call",name="cortex_stats"),
               req(4,"tools/call",name="cortex_verify",arguments={"name":"redis"}),
               req(5,"tools/call",name="cortex_memory_write",arguments=self.note),
               req(6,"tools/call",name="not_a_tool")]
        out,err=p.communicate(("\n".join(lines)+"\n").encode(),timeout=20)
        self.assertEqual((p.returncode,err),(0,b""))
        results={v["id"]:v for v in map(json.loads,out.splitlines())}
        self.assertEqual(results[None]["error"]["code"],-32700)
        self.assertIn("error",results[0])
        self.assertEqual(len(results[2]["result"]["tools"]),10)
        self.assertEqual(results[4]["result"]["structuredContent"]["status"],"verified")
        self.assertTrue(results[5]["result"]["isError"])
        self.assertIn("error",results[6])
