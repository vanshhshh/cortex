# Client connections

![Codex CLI and the Python MCP SDK invoked tools. Claude approval, Gemini client validation and interactive VS Code verification remain pending.](../.github/assets/integration-map.svg)

| Surface | Tested behavior | Still unknown |
|---|---|---|
| Codex CLI app-server | Ten tools listed. Six calls directed through the client API, including a restart check. | Autonomous selection |
| Codex in VS Code | Configuration procedure documented | Actual editor workflow |
| Claude Code | Registration discovered, pending approval | Live calls |
| Gemini CLI | Project file round trip | Actual client unavailable |
| Official Python MCP SDK | Approved write, denied write and stale read in separate sessions | Broader client behavior |
| Local Qwen via Ollama | Explicit application-owned requests | Other models and real task savings |

### Project setup

Use a trusted project. The following previews are alternatives. Run the commands from the checkout, or set `$c` there before switching directories.

```powershell
$c = (Resolve-Path .venv/Scripts/cortex.exe).Path
& $c init
& $c discover
& $c connect codex --dry-run
& $c connect claude --dry-run
& $c connect gemini --dry-run
```

Remove `--dry-run` for one chosen client. Inspect paths and confirm interactively. Restart that client and inspect its tool list. Project targets are `.codex/config.toml` with `AGENTS.md`, `.mcp.json` with `CLAUDE.md`, and `.gemini/settings.json` with `GEMINI.md`. Do not commit machine-specific registrations or backups.

Ask the client to verify an import using `cortex_verify`, then edit the source and ask for the original revision. Check the tool events directly. Run `& $c doctor` to inspect registration. To remove the example connection use `& $c disconnect codex` with the same installed interpreter. Restart the client again.

### Trust and inference

A local stdio host runs `cortex serve` in the workspace. Tools can return paths, declarations and approved notes. The calling application controls how it uses that data, including any remote inference. An application can explicitly select evidence before invoking its own provider. The MCP server cannot control a host's prompt or subscription usage. No partnership or endorsement is implied.

[Tool schemas](../MCP_SERVER_SPECIFICATION.md) · [Permissions](../SECURITY.md) · [Guide](README.md)
