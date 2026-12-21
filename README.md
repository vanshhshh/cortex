<p align="center">
  <picture>
    <source media="(max-width: 560px)" srcset=".github/assets/cortex-banner-mobile.svg">
    <source media="(prefers-reduced-motion: reduce)" srcset=".github/assets/cortex-banner-static.svg">
    <source media="(prefers-color-scheme: light)" srcset=".github/assets/cortex-banner-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset=".github/assets/cortex-banner.svg">
    <img width="100%" src=".github/assets/cortex-banner-static.png" alt="CORTEX — Persistent intelligence infrastructure. Context. Computation. Continuity. Correctness.">
  </picture>
</p>
<p align="center">
  <a href="CHANGELOG.md"><img alt="Version 0.2.0" src=".github/assets/version.svg"></a>
  <a href="docs/installation.md"><img alt="Python 3.11 or newer" src=".github/assets/python.svg"></a>
  <a href="MCP_SERVER_SPECIFICATION.md"><img alt="MCP over stdio" src=".github/assets/mcp.svg"></a>
  <a href="ROADMAP.md"><img alt="Research preview" src=".github/assets/preview.svg"></a>
  <a href="https://github.com/vanshhshh/cortex/actions"><img alt="CI status on GitHub Actions" src=".github/assets/ci.svg"></a>
</p>
<p align="center">
  <a href="#quickstart">Quickstart</a> · <a href="docs/architecture.md">Architecture</a> · <a href="docs/integrations.md">Integrations</a> · <a href="docs/research.md">Research</a> · <a href="benchmarks/README.md">Benchmarks</a> · <a href="ROADMAP.md">Roadmap</a> · <a href="CONTRIBUTING.md">Contributing</a>
</p>

**Cortex tracks which project decisions still have evidence behind them.** Its local Python runtime records source revisions, retrieves declarations and checks import rules. A Python program or MCP client can revisit an earlier answer and see what changed. The deterministic path needs no model or API key.

## Quickstart

Use Git and Python 3.11 or newer. Tested with Python 3.13.1 on Windows 11.

```powershell
git clone https://github.com/vanshhshh/cortex.git
cd cortex
python -m venv .venv
.venv/Scripts/python.exe -m pip install .
.venv/Scripts/python.exe -I demo_m9.py
```

The demo starts with two files importing `json`. One switches to `pickle`. The rule requires JSON **and** forbids pickle, so the remaining JSON import cannot keep the rule valid.

| Before the edit | After the edit |
|---|---|
| Two JSON imports | One JSON import and one forbidden import |
| Rule verified | Current rule contradicted |
| Decision recorded against `api.py` | Decision stale, original rule still verifiable |

[Install or uninstall](docs/installation.md) · [Troubleshooting](docs/troubleshooting.md) · [Try the full example](examples/workspace.py)

<details>
<summary>Watch the recorded walkthrough</summary>

![A source edit contradicts the import rule and makes an earlier note stale](.github/assets/terminal-demo.svg)

[Static transcript](.github/assets/terminal.txt) · [Recording method](REPOSITORY_DESIGN_SYSTEM.md)

</details>

## Why keep evidence?

A summary can outlive the code it describes. If an agent remembers a decision but loses its source dependencies, it cannot tell which edits should trigger review. Cortex makes those dependencies explicit.

![Research questions on context capacity, context efficiency, memory continuity and memory correctness](.github/assets/objectives.svg)

| Objective | What you can try today |
|---|---|
| Context capacity | Retrieve a bounded packet from a larger local workspace. |
| Context efficiency | Reuse unchanged declarations and inspect the parse counts. |
| Memory continuity | Reopen a project and read an earlier revision. |
| Memory correctness | Flag notes when a declared file changes, disappears or appears. |

The larger [research programme](docs/research.md) asks how AI systems could retain reliable knowledge and avoid repeated computation across models and sessions.

## How it works

![Changes to Python files update a SQLite revision. The SDK or MCP server returns source-backed facts.](.github/assets/architecture.svg)

A request checks the working tree. The runtime updates changed files and their import evidence in a transaction. A decision records the digests of its declared dependencies. A later mismatch marks it stale. This covers static Python declarations and explicit bindings. Cortex cannot infer every dependency or prove runtime behavior.

[Architecture](docs/architecture.md) · [Verification contract](M9_SPECIFICATION.md) · [Project memory](PERSISTENT_PROJECT_MEMORY.md)

## Integrations

| Client | Observed boundary |
|---|---|
| Codex CLI | App-server discovered tools and invoked them in a controlled fixture |
| Codex in VS Code | Interactive acceptance pending |
| Claude Code | Discovery reached pending approval |
| Gemini CLI | Configuration tested, client unavailable |
| Official MCP Python SDK | End-to-end client checks passed |
| Ollama with Qwen | Application-owned local inference tested |

MCP lets a host request evidence. The host decides when to call and what to send to its model. Read the [security policy](SECURITY.md) before sharing a workspace.

```powershell
$c = (Resolve-Path .venv/Scripts/cortex.exe).Path
& $c init
& $c connect codex --dry-run
```

The preview leaves client configuration unchanged. [Connect, verify or disconnect](docs/integrations.md).

## Use the SDK

Run this in the checkout using the installed environment.

```python
from cortex import Cortex, Runtime

Cortex(".").init()
project = Runtime(".")
print(project.context("Runtime", path="cortex/runtime.py")["items"][:1])
print(project.verify("sqlite3", path="cortex/workspace.py")["status"])
```

[SDK examples](docs/sdk.md) · [CLI reference](docs/cli.md) · [Advanced research example](examples/rules.py)

## What the benchmarks found

**The conventional persistent cache was faster in all 15 pairs.** Both engines matched the reference on 720/720 scoped checks. With explicit bindings, Cortex detected all 15 tested stale conditions. Omitting bindings missed all 15.

![Median sequence latency 1298.511 versus 297.658 ms, total wall 26.959 versus 5.650 seconds, retained storage 86019 versus 24576 bytes, Cortex then cache](.github/assets/benchmark-overview.svg)

Five seeds per source slice produced 15 paired sequences. Checks within each sequence are correlated. The experiments used controlled edits alongside real source files. Earlier developer comparisons remain unresolved, two runtime timing targets were missed, and the autonomous Codex pilot failed. General productivity, inference savings and scientific superiority remain open questions.

[Benchmark data and replay](benchmarks/README.md) · [Research report](M9_REPORT.md) · [Limitations](docs/research.md)

## Where the research goes next

![Generation I is the preview. Algorithms, independent validation and infrastructure are future directions.](.github/assets/research-roadmap.svg)

Generation I is available today. [Generation II](GENERATION_II_RESEARCH_ROADMAP.md) proposes experiments on context representation and computation. Later generations depend on evidence from those experiments. [Full roadmap](ROADMAP.md)

## Documentation and participation

Start with the [documentation index](docs/README.md). To contribute a fix or a negative result, read [Contributing](CONTRIBUTING.md) and the [Code of Conduct](CODE_OF_CONDUCT.md). For attribution, see [Authors](docs/AUTHORS.md) and [citation metadata](CITATION.cff).

**License pending.** No project license has been granted. See the [rights review](M9_LICENSE_AUDIT.md).

Use [GitHub Issues](https://github.com/vanshhshh/cortex/issues) for reproducible findings. Follow the project on GitHub to track changes.

[![Stars](https://img.shields.io/github/stars/vanshhshh/cortex?style=flat-square&color=205e93)](https://github.com/vanshhshh/cortex)
[![Forks](https://img.shields.io/github/forks/vanshhshh/cortex?style=flat-square&color=205e93)](https://github.com/vanshhshh/cortex/forks)
[![Open issues](https://img.shields.io/github/issues/vanshhshh/cortex?style=flat-square&color=205e93)](https://github.com/vanshhshh/cortex/issues)

### Star history

[View the live chart on Star History](https://www.star-history.com/#vanshhshh/cortex&Date) · [Repository on GitHub](https://github.com/vanshhshh/cortex)
