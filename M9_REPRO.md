# Reproduction

The test host used Windows 11 and CPython 3.13.1. Start at the source root after installing the package in the README. Run demo_m9.py for a local example requiring no model or downloaded repository.

## Independent replay

Prepare local bare [Click](https://github.com/pallets/click) and [Werkzeug](https://github.com/pallets/werkzeug) mirrors containing the commits in M9_DECISION.md. Skip the clone steps if those mirrors are already present. The harness parses the files without executing them.

    git clone --bare https://github.com/pallets/click.git data/clickM5.git
    git clone --bare https://github.com/pallets/werkzeug.git data/werkzeugM5.git
    New-Item -ItemType Directory -Force runs
    .venv/Scripts/python.exe -I replay_v9.py runs/example-smoke smoke
    .venv/Scripts/python.exe -I replay_v9.py runs/example-final

Use new output names for each replay. The wrapper takes the local Cortex file instead of requiring the research Git history. It checks all three input hashes. The frozen harness is validate_m9.py. Expect 144 checks per arm for smoke and 720 per arm for full evaluation. All seeds are now seen. Timings depend on hardware, filesystem and load.

## Build verification

The original build interpreter had setuptools 80.10.2 and pip 26.0.1. With build dependencies installed, use a clean LF source tree and distinct output directories.

    $env:SOURCE_DATE_EPOCH='1700000000'
    python -m pip wheel --no-index --no-build-isolation --no-deps . -w data/rebuild1
    python -m pip wheel --no-index --no-build-isolation --no-deps . -w data/rebuild2
    Get-FileHash data/rebuild1/*.whl,data/rebuild2/*.whl

Both Git-object builds produced bfda189b68216c8cfa850b94df2341aeb4fc5f1a94d29017589948ea2c6b3660. Toolchain or newline differences may change archive bytes. Check package module hashes and dependencies before reusing results.
