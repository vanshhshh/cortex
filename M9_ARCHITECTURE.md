# Architecture and operating limits

The installed cortex package contains the workspace, compiler, runtime, transport, CLI, configuration adapters and optional Ollama reader. The source tree also contains earlier research code. The event kernel in dsr.py, watcher-based Reasoner in reasoning.py and experimental journal in compact_m7.py are separate reference paths. The released interface does not execute the entire historical research pipeline.

| Entry | Inputs | Persistent effects |
|---|---|---|
| Runtime and MCP | Structured operation and workspace | Lazy revisions, per-path facts, import supports, notes and counters |
| Cortex class and manual CLI | Explicit ingest, sync and ask | Separate legacy projection and answer history |
| Agent adapters | Local interpreter and project paths | Confirmed registration and marked project guidance with backups |
| Optional Ollama | Explicit question and selected declarations | Local model call, with usage if supplied |

Both projections use one project SQLite file. They maintain distinct clocks. Use Runtime for automatic synchronization. IDEs can choose whether to call the server. Project guidance does not control inference, provider billing or native chat history.

See [formal semantics](M9_SPECIFICATION.md), [protocol](MCP_SERVER_SPECIFICATION.md), [security](UNIVERSAL_SECURITY_MODEL.md) and [validation](M9_REPORT.md).
