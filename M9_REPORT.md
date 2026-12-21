# M9 research report

**Local release validation completed for Cortex 0.2.0 on Windows.** Both systems matched the independently implemented import oracle. A conventional persistent cache was faster in every pair.

## Methods

See [registration](M9_DECISION.md), [algorithm](M9_SPECIFICATION.md), [replay](M9_REPRO.md), [architecture](M9_ARCHITECTURE.md), [prior art](M9_NOVELTY.md) and [license review](M9_LICENSE_AUDIT.md). Five fresh seeds per project produced fifteen pairs. Each combined one previously seen source file with twelve generated files. The slices came from Cortex workspace.py, [Click core.py](https://github.com/pallets/click/blob/b765b12c7c90d90e16d165180bfc2fa693c24299/src/click/core.py) and [Werkzeug local.py](https://github.com/pallets/werkzeug/blob/5123559c11c3a4d068d8b7bd700b631f50263e3b/src/werkzeug/local.py). The edits were synthetic. No upstream patch was attempted.

Each sequence contained eight observation points and six requests per point, including repeated and historical requests. The checker derives the expected revision and a multiset of path, line, module and digest from complete source snapshots. It shares the Python AST parser, so parser defects are outside this comparison. No label entered either engine. Both persisted data in SQLite, reopened it, rejected malformed input once per sequence and supported the same query contract. Cortex retained additional declarations and metadata. The cache stored only imports by content digest and full revision maps. No model was used.

Metric | Cortex | Persistent cache
---|---:|---:
Exact results including evidence | 720/720 | 720/720
Verified / contradicted / unknown | 405 / 255 / 60 | 405 / 255 / 60
Sequence median wall ms | 1298.511 | 297.658
Observed min to max ms | 1086.475 to 4143.583 | 186.749 to 803.571
Total timed wall s | 26.959 | 5.650
Process CPU s | 21.891 | 3.703
Successful parse counts | 600 | 255
Median retained bytes | 86019 | 24576
Serialized response bytes | 385135 | 283212

Wall includes initial setup, ingest, database reopen, queries and the rejected parse attempt. It excludes fixture edits, scoring and harness serialization. The entire driver including fixture loading, scoring and ablations used 51.821 s wall and 41.688 s process CPU. CPU excludes child Git processes. Peak memory was unavailable. Response envelopes differ. Bytes do not measure model tokens. The cache reused identical file bodies across paths. Cortex repeatedly checked freshness, parsed edits per path and maintained richer state. The experiment cannot isolate individual causal shares. Shared source and edit patterns make the 720 checks correlated. Observed ranges are descriptive.

## Ablation and failure analysis

Five paired note sequences tested unchanged content, modification, restoration, deletion, appearance of a previously missing dependency and restoration. Explicit dependencies flagged 15/15 invalid states and retained attribution on all 15 valid states. Removing the bindings left 15/15 invalid states attributed. Additional checks covered conflict, correction, retraction and denial of another agent's write. Timed windows totaled 894.2 ms bound versus 817.6 ms unbound. This measures supplied dependency information. A conventional hash check can do the same.

The first offline reporter reversed the final two expected ablation states. The checker was corrected against the fixture sequence and the original results rechecked without rerunning scored trials. The earlier Windows wheel differed from Git-object builds in line endings across ten modules. Both clean builds matched exactly and installed module digests matched pinned source.

## Decision

Scoped continuity and memory correctness are supported. External context capacity is unchanged. Scientific differentiation, autonomous productivity and general model efficiency remain unproved. Earlier developer-task and timing gates remain unmet. The autonomous Codex pilot exceeded local context or timed out. The CLI app-server can invoke tools in a controlled fixture. VS Code adoption remains unverified.

The owner authorized a GitHub source preview. No PyPI publication, project license assignment, package name reservation or production certification is implied.
