# Cortex 0.2 local integration

Use a trusted private workspace on Windows and Python 3.11+ (tested on 3.13.1). From the development checkout, install the local wheel with its pathspec dependency. No public distribution is assumed.

    python -m venv data/u81env
    data/u81env/Scripts/python.exe -I -m pip install --no-index --find-links data/u81deps data/u81wheel/cortex_dsr_local-0.2.0-py3-none-any.whl
    $c = (Resolve-Path data/u81env/Scripts/cortex.exe).Path
    & $c init
    & $c discover
    & $c connect codex --dry-run
    & $c connect codex
    & $c doctor

Review the preview and confirm interactively. Use --yes only after reviewing project changes. Other targets are claude and gemini. The adapter can prepare a project for a client outside PATH. Close competing config editors. Trust the project only after checking it. Restart the client and inspect its MCP tools. A configured entry is not proof of actual connection. Use cortex serve for stdio hosts. The client launches its own process. No permanent daemon. The old SDK remains available. Use cortex.Runtime for automatic agent synchronization and verification.

Ask the agent to check cortex_changes or cortex_context after a restart and cite current source locations. It chooses when to call tools. The context window and provider billing remain under client control. Memory writes require an exact local approval. See PERSISTENT_PROJECT_MEMORY.md. Review shared content before connecting any remote model. The MCP server returns declaration metadata, file paths and approved notes to the calling client. No provider credentials are needed.

If registration fails, check the interpreter path, workspace trust, TOML or JSON syntax and run status. Only plain JSON project settings are supported for Claude and Gemini. If source parsing fails, fix the file or use .cortexignore. On moving the workspace, back up .cortex and reinitialize. Backups of configuration under .cortex may contain sensitive settings. Keep this folder private. Never commit machine-specific paths or private data.

    & $c disconnect codex
    data/u81env/Scripts/python.exe -I -m pip uninstall cortex-dsr-local

Disconnect each configured target and restart its host before uninstalling. The database and backups remain. To retire them, close all clients, verify the exact project directory and remove its .cortex folder after any desired backup. No secure erasure is promised.
