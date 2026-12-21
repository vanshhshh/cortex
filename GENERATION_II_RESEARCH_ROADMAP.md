# Generation II · Open research questions

**Planned research only.** No Generation II algorithm ships with the preview.

| Hypothesis to test | Control and falsification |
|---|---|
| A representation of prior context can preserve enough evidence to resume a task. | Compare against full context and a concise project summary. Fail if withheld continuation questions lose accuracy or provenance. |
| Adaptive semantic compression can reduce total cost. | Include ingestion, indexing, verification and retries. Reject if a conventional selector matches quality at lower cost. |
| Differential intelligence can reuse computations across edits. | Compare with a persistent content cache. Stress missing, negative and alternative supports, global changes and restart. |
| A system can correct its own stale claims using executable evidence. | Measure false-current and false-stale outcomes under corrections. Require abstention for unknown dependencies. |
| An application-owned model pipeline can avoid repeated inference. | Match model, task quality and permission boundaries. Measure actual input, output and auxiliary tokens. |

The mathematical problem is to specify what two histories must preserve for a defined class of future questions to have equivalent answers. A counterexample is useful. Proposed algorithms must state their assumptions, recovery behavior and cost bounds before evaluation.

Use preregistered fresh tasks and independent checks. Keep older inputs exploratory. Distinguish cross-model effects from runtime effects. A favorable proxy alone cannot establish developer productivity. See [Generation I limitations](docs/research.md).
