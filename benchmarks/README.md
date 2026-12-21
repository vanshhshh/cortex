# M9 · Exact evidence and cost

![M9 chart. The persistent cache took less time and storage. Both engines agreed with all 720 checks.](../.github/assets/benchmark-overview.svg)

| Recorded measure | Cortex | Persistent cache |
|---|---:|---:|
| Exact results ↑ | 720/720 | 720/720 |
| Median sequence, ms ↓ | 1298.511 | 297.658 |
| Total timed wall, s ↓ | 26.959 | 5.650 |
| Median retained bytes ↓ | 86019 | 24576 |

Each cost axis begins at zero with one scale for both engines. Metric units differ across panels. Each engine ran 15 sequences over three source slices and five seeds. The **cache won all 15 latency pairs**. Its narrower representation retained fewer facts. The 48 checks within a sequence share state, inputs and parser assumptions.

Separately, declared dependencies detected 15/15 invalid states and preserved 15/15 valid states. Unbound notes missed all invalid states. These are controlled tests of stale-state handling. They do not measure model answers or human work.

### Reproduce

* [Registration and controls](../M9_DECISION.md) · [oracle and cost accounting](../M9_REPORT.md) · [formal specification](../M9_SPECIFICATION.md)
* Run `.venv/Scripts/python.exe -I benchmarks/smoke.py` for a two-engine wiring check without downloading fixtures. It does not remeasure M9.
* Use the [full replay instructions](../M9_REPRO.md) and [pinned fixture wrapper](../replay_v9.py) for the original study. Choose a fresh results path. Preserve the hashes in the manifest.

To question a result, [submit a reproduction](https://github.com/vanshhshh/cortex/issues/new?template=benchmark.yml) with environment, input provenance and failures. Do not upload private logs.
