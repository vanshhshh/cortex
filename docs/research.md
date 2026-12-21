# Rethinking how AI stores, retrieves, updates and computes knowledge

The research question is whether an application can preserve the evidence needed for its next decision without repeatedly reconstructing everything it has seen.

| Objective | Present mechanism | Question still open |
|---|---|---|
| Context capacity | Retrieve facts from external revisions. | How much evidence can a reader use accurately beyond its native window? |
| Context efficiency | Reuse unmodified declarations. | Can this save total inference and tool work against a strong cache? |
| Continuity | Reopen stored notes and source history. | Which information is sufficient to resume a real task across agents? |
| Correctness | Compare file digests and count positive and forbidden imports. | Can missing dependencies be detected reliably? |

### What the experiments establish

The [M9 specification](../M9_SPECIFICATION.md) defines exact answers over a restricted set of Python imports. A separate oracle recomputes evidence from complete snapshots. It shares Python's parser with both engines. [M9 results](../M9_REPORT.md) show exact agreement within that boundary and a clear cost disadvantage. Removing dependency bindings from notes exposed stale decisions. A conventional digest check can also identify those changes.

Earlier programme gates are retained here as limitations. **M5** left general developer-task superiority unresolved. **M7** missed the zero-change and global-change latency minima. **M8.2** failed to establish autonomous developer utility after context rejection and timeouts. See the [public decision record](../M9_REPORT.md#decision). Earlier raw trials are outside this source preview. These findings do not support new numerical comparisons.

### How to challenge the result

Try tasks where a file changes without its relevant declaration changing. Include the reverse case, where an unchanged file relies on a new forbidden dependency elsewhere. Predefine a direct, persistent alternative and compare both at matched coverage. Report every failure, including unsupported inputs and rejected calls. Keep serialized bytes, tokenizer positions, measured model tokens and reader accuracy separate.

[Prior art](../M9_NOVELTY.md) · [Benchmarks](../benchmarks/README.md) · [Future questions](../GENERATION_II_RESEARCH_ROADMAP.md) · [Guide](README.md)
