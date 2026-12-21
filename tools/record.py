"""Use the same interpreter for installation and capture."""
from pathlib import Path
import subprocess
import sys

out = subprocess.check_output([sys.executable, "-m", "pip", "install", "--disable-pip-version-check",
                               "--force-reinstall", "--no-deps", "."], text=True)
installed, = [s for s in out.splitlines() if s.startswith("Successfully installed cortex-dsr-local-")]
demo = subprocess.check_output([sys.executable, "-I", "examples/workspace.py"], text=True)
Path(".github/assets/terminal.txt").write_text(
    "$ python -m pip install --force-reinstall --no-deps .\n" + installed
    + "\n$ python -I examples/workspace.py\n" + demo, encoding="utf8", newline="\n")
