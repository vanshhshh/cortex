# Troubleshooting

| Symptom | First check |
|---|---|
| Import fails after installation | Use the same venv for pip and Python. Run `python -m pip check` with that interpreter. |
| Doctor reports no workspace | Run `init` in the project and verify the global `--workspace` path. |
| Results appear out of date | Use `Runtime.verify` for strict evidence. Manual `ask` requires a separate ingest or sync. |
| Current answer refused | Fix invalid Python, finish saves or exclude generated files via `.cortexignore`. Retry on a stable tree. |
| A packet is empty | Check the relative path, indexed scope and truncation flag. Try a larger budget up to 16384 bytes. |
| Registration exists but no tools appear | Check client trust, executable path and restart. PATH discovery misses bundled executables. |
| Memory write denied | Verify the exact agent, fields, source revision and five-minute grant. |
| Disconnect detects edited files | Back them up. Inspect owned blocks and preserve unrelated settings. |
| Moved folder or changed interpreter | Close clients, retain the old private store outside the project and initialize a fresh workspace. |

For an ordinary bug, share a stripped-down reproduction via [Issues](https://github.com/vanshhshh/cortex/issues). For sensitive findings read [Security](../SECURITY.md).

[Guide](README.md)
