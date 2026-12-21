# Cortex

Cortex is a local Python workspace index and MCP server. It tracks declaration changes, checks imports against current or historical source, and flags project notes when their declared files change.

**Research preview · Python 3.11+ · tested on Windows 11 with Python 3.13.1**

## Try it in a temporary project

From the repository root in PowerShell, with Python and Git installed, run

    python -m venv .venv
    .venv/Scripts/python.exe -m pip install .
    .venv/Scripts/python.exe -I demo_m9.py

The demo creates two files that import json. It changes one to import pickle, checks the updated rule and reopens the earlier snapshot. Expect one remaining JSON support, a contradicted current rule, a stale decision and a verified historical rule. The temporary project is removed automatically. No model or API key is needed.

## Use the SDK

    from cortex import Cortex, Runtime

    Cortex(".").init()
    workspace = Runtime(".")
    print(workspace.verify("json", forbidden="pickle"))
    print(workspace.context("Runtime", budget=2048))

Verification covers static top-level absolute imports in indexed Python files. Runtime checks the working tree before answering. The manual Cortex.ingest and Cortex.ask interface has separate session semantics.

## Connect a trusted local project

    $c = (Resolve-Path .venv/Scripts/cortex.exe).Path
    & $c init
    & $c connect codex --dry-run
    & $c connect codex
    & $c doctor

Review the proposed project configuration and instructions before confirming. Restart the client and inspect its MCP inventory. Disconnect with the same interpreter using the disconnect codex command. Claude Code and Gemini CLI project file adapters exist. Codex CLI app-server calls were verified in isolated projects. Claude Code discovery reached pending approval. Gemini CLI, interactive VS Code use and autonomous tool adoption remain unverified.

Read [the security boundary](UNIVERSAL_SECURITY_MODEL.md) first. All connected clients can read workspace facts and retained project notes. Hosts may forward tool results to providers. Keep .cortex private. Grants for writes do not protect against code running as your own OS user.

## Tests and evidence

    .venv/Scripts/python.exe -m unittest -q

The repository includes the runtime, selected research modules, tests and a reproducible comparison. Historical run trees, personal configuration and downloaded assets are omitted. The installed package does not require the historical research modules at runtime.

The conventional persistent cache matched Cortex's exact answers and was faster in every measured pair. No general speed, agent productivity or model-token savings claim is supported.

* [Research report and limitations](M9_REPORT.md)
* [Architecture](M9_ARCHITECTURE.md) and [algorithm](M9_SPECIFICATION.md)
* [MCP tools](MCP_SERVER_SPECIFICATION.md) and [project memory](PERSISTENT_PROJECT_MEMORY.md)
* [Reproduction instructions](M9_REPRO.md)
* [Prior art](M9_NOVELTY.md) and [dependency inventory](M9_LICENSE_AUDIT.md)

No project license has been granted in this preview. No PyPI installation is assumed.
