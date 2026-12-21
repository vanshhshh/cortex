# Contributing to Cortex

Start with a [small issue](https://github.com/vanshhshh/cortex/issues). Reproductions, counterexamples and documentation corrections are useful even when a proposed optimization fails. Review [community standards](CODE_OF_CONDUCT.md) and [security guidance](SECURITY.md). Licensing is pending. Do not contribute material you lack permission to share.

### Develop locally

Follow the [source installation](docs/installation.md). From the checkout run

```powershell
.venv/Scripts/python.exe -m unittest -q
.venv/Scripts/python.exe -I demo_m9.py
.venv/Scripts/python.exe -I benchmarks/smoke.py
python tools/check.py
```

The last check needs the [documentation dependencies](REPOSITORY_DESIGN_SYSTEM.md). After a package edit, reinstall before running isolated examples. Use readable Python, focused functions and explicit failure paths. Add a regression test for each corrected behavior. Preserve the CLI, schema and manual SDK boundaries unless a change explicitly documents migration.

### Documentation and research

Link new guides from the [index](docs/README.md). Provide text alternatives to charts and test examples from a clean checkout. Keep public assets local where possible.

For research, state the question, comparison, seeds, correctness criterion and full timing boundary before scoring. Use fresh output paths. Describe any previously seen tasks. Keep labels separate from inputs. Report negative results, errors, unknown usage, startup, storage and auxiliary work. Never infer model usage from bytes. Include commands and the smallest redistributable fixture.

### Pull requests

Use a branch based on public main. Explain the problem and motivation, list compatibility and security impacts, and include actual check results. Keep generated assets with their sources. Review the diff for private paths, tokens, model logs, workspace databases and unrelated files. No external calls or credentials are needed for deterministic tests.
