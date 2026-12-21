"""Conservative working-tree discovery for local agent calls."""
import os
import re
from pathlib import PurePosixPath
import stat
from pathspec import GitIgnoreSpec
from .workspace import linked

PRIVATE = re.compile(r"secret|credential|password|passwd|token|private[_-]?key|api[_-]?key|cookie|id_rsa|\.pem|\.env",re.I)
SKIP = {"venv","node_modules","build","dist","__pycache__","data"}


def relative(name):
    if (name!=PurePosixPath(name).as_posix() or name.startswith(("/",".")) or "\\" in name or ":" in name
        or any(s.startswith(".") for s in name.split("/")) or not name.endswith(".py")
        or PRIVATE.search(name) or not name.isprintable()):
        raise ValueError("Expected an allowed workspace-relative Python path")
    return name


def stamp(path):
    s = path.lstat()
    if linked(path) or s.st_nlink!=1 or not stat.S_ISREG(s.st_mode):
        raise ValueError("Input must be an ordinary unlinked file")
    return (s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)


def plain(path,limit):
    before = stamp(path)
    if before[1]>limit:
        raise ValueError("Input too large. Exclude generated files with .cortexignore")
    with path.open("rb") as f:
        data = f.read(limit+1)
    if stamp(path)!=before or len(data)!=before[1]:
        raise ValueError("Workspace changed during scan. Retry")
    return data


def manifest(root):
    found = {}
    total = seen = 0

    def fail(exc):
        raise ValueError("Workspace traversal failed. Check permissions") from exc

    policies = {}
    for directory,dirs,files in os.walk(root,onerror=fail):
        base = type(root)(directory)
        seen += len(dirs)+len(files)
        if seen>50000:
            raise ValueError("Narrow workspace or exclude generated directories")
        rules = list(policies.pop(base,()))
        for name in (".gitignore",".cortexignore"):
            if name in files:
                text = plain(base/name,65536).decode("utf-8-sig")
                rules.append((base,GitIgnoreSpec.from_lines(text.splitlines())))

        def excluded(p):
            return (p.name.startswith(".") or PRIVATE.search(p.name) or linked(p) or
                    any(spec.match_file(p.relative_to(folder).as_posix()+("/" if p.is_dir() else ""))
                        for folder,spec in rules))
        dirs[:] = sorted(n for n in dirs if n.lower() not in SKIP and not excluded(base/n)
                         and not (base/n/".git").exists())
        for n in dirs:
            policies[base/n] = rules
        for n in sorted(files):
            p = base/n
            if not n.endswith(".py") or excluded(p) or not p.is_file() or p.stat().st_nlink!=1:
                continue
            key = relative(p.relative_to(root).as_posix())
            found[key] = stamp(p)
            total += found[key][1]
            if total>64_000_000 or len(found)>5000:
                raise ValueError("Choose a smaller workspace")
    return found


def head(root):
    git = root/".git"
    if not git.is_dir() or linked(git) or not (git/"HEAD").is_file():
        return None
    value = plain(git/"HEAD",512).decode().strip()
    if value.startswith("ref: refs/heads/"):
        ref = value[5:]
        if not re.fullmatch(r"refs/heads/[a-zA-Z0-9_./-]+",ref) or ".." in ref:
            return None
        p = git
        for part in ref.split("/"):
            p = p/part
            if not p.exists() or linked(p):
                return None
        value = plain(p,128).decode().strip()
    return value if re.fullmatch("[0-9a-f]{40,64}",value) else None
