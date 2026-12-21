# Installation

Use Python 3.11 or newer and Git. The project declares one runtime dependency, pathspec 0.12.1. The verified host used Windows 11 and Python 3.13.1. Install from a reviewed source checkout. Pip may download build dependencies and pathspec.

```powershell
git clone https://github.com/vanshhshh/cortex.git
cd cortex
python -m venv .venv
.venv/Scripts/python.exe -m pip install .
.venv/Scripts/python.exe -m pip check
.venv/Scripts/python.exe -I demo_m9.py
.venv/Scripts/python.exe -I examples/workspace.py
```

The first demo should report two initial JSON supports, one remaining, one forbidden import, a contradicted current rule, a stale decision and a verified historical rule. Both demos create temporary directories.

### Linux and macOS

These are unverified equivalents. After cloning, try `python3 -m venv .venv`, `.venv/bin/python -m pip install .` and `.venv/bin/python -I demo_m9.py`. Use `.venv/bin/cortex` as the executable. No cross-platform acceptance claim is made.

### Removal

From the project where each connection was created, use the original environment to [disconnect](integrations.md) and restart the host. Then run `.venv/Scripts/python.exe -m pip uninstall cortex-dsr-local` in the checkout. Review and back up the project's private `.cortex` directory before removing stored data. Uninstalling alone leaves records and backups intact.

### Prepare an offline installation

From the source checkout on a connected build host, prepare both wheel directories for the [offline procedure](../UNIVERSAL_INSTALLATION_GUIDE.md). Transfer them with the checkout to the destination.

```powershell
python -m pip download --only-binary=:all: --no-deps pathspec==0.12.1 -d data/u81deps
python -m pip wheel --no-deps . -w data/u81wheel
```

[Offline wheel instructions](../UNIVERSAL_INSTALLATION_GUIDE.md) · [Troubleshooting](troubleshooting.md) · [Guide](README.md)
