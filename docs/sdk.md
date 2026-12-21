# SDK guide

Install once, then run `.venv/Scripts/python.exe -I examples/workspace.py`. The [complete example](../examples/workspace.py) uses a disposable project. In a trusted directory you can make a query without giving the caller owner privileges.

```python
from cortex import Cortex, Runtime

Cortex(".").init()
reader = Runtime(".", "reviewer")
state = reader.invoke("sync")
matches = reader.invoke("search", query="Runtime", budget=2048)
packet = reader.context("Runtime", path="cortex/runtime.py")
rule = reader.verify("sqlite3", path="cortex/workspace.py")
earlier = reader.verify("sqlite3", revision=state["revision"])
print(matches["truncated"], packet["freshness"])
print(rule["status"], earlier["status"])
```

![Context retrieval matches task words, collects evidence and applies a byte cap.](../.github/assets/context-pipeline.svg)

Use the explicit revision to replay source evidence. A metadata-only search has weaker freshness than verification. An empty or truncated list cannot prove absence. See [packet fields](../UNIVERSAL_CONTEXT_FORMAT.md).

### Decisions

![A decision bound to api.py becomes stale after its digest changes.](../.github/assets/memory-lifecycle.svg)

See [recording and approving decisions](../PERSISTENT_PROJECT_MEMORY.md). Reopening a Runtime reads the same store. A label is provenance supplied by the host. Owner privileges are reserved for trusted local code.

### Earlier research engine

From the repository root, use `.venv/Scripts/python.exe -m examples.rules` to run the [event and rule example](../examples/rules.py). It illustrates an independent watcher algorithm. The installed Runtime uses file deltas and an indexed support relation. The reference modules are source-only.

[Guide](README.md) · [CLI](cli.md)
