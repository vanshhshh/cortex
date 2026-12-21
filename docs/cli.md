# CLI reference

From the installed checkout in PowerShell set `$c = (Resolve-Path .venv/Scripts/cortex.exe).Path`. For another project use `& $c --workspace DIR COMMAND`. Review the [security boundary](../SECURITY.md) before scanning a project.

| Command | Effect |
|---|---|
| `init` | Create local SQLite state and a nested ignore file. |
| `discover` or `integrations` | Check for the three supported CLI names on PATH. |
| `connect TARGET --dry-run` | Preview project paths, command and proposed guidance. |
| `connect TARGET` / `disconnect TARGET` | Confirm a project registration or removal. |
| `serve --agent LABEL` | Start stdio MCP. A protocol host supplies requests. |
| `status` / `doctor` | Inspect both projections and registrations. Includes a metadata refresh and SQLite check. |
| `memory list` / `memory inspect ID` | Read attributed entries. Lists are budgeted. |
| `memory add JSON` / `memory approve JSON --agent LABEL` | Record or grant one exact write as the local owner. |
| `memory export` / `memory forget ID` | Export plaintext or delete the selected entry. |

### Manual projection

```powershell
& $c init
& $c ingest .
& $c sync
$answer = & $c ask 'find class Runtime' | ConvertFrom-Json
& $c explain $answer.id
& $c ask changes
& $c stats
& $c benchmark
```

These last seven commands use the earlier manual projection. Sync advances that session clock even without changes. Exact questions support `find function NAME`, `find class NAME`, `find method Class.name` and `find import MODULE`. Benchmark compares stored declarations with a reparse. It does not run the M9 study. The manual scanner has different exclusions. Use it only on a trusted, reviewed tree. The agent runtime refreshes automatically.

[Memory permissions](../PERSISTENT_PROJECT_MEMORY.md) · [Guide](README.md)
