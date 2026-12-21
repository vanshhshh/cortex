# Cortex repository transformation

The public source snapshot at `de7c730` is the baseline for `design/repository-transformation`. Version 0.2.0 and its implementation remain intact. The [README](README.md) opens with an executable exercise. It then follows one decision from evidence to invalidation, shows which integrations have run and closes with the cost comparison and research questions.

## Reference review

| Observed pattern | Application in Cortex |
|---|---|
| [Crawl4AI](https://github.com/unclecode/crawl4ai) groups badges and entry points. [vLLM](https://github.com/vllm-project/vllm) connects onboarding, citation and identity. | A small navigation row, original mark, local status labels and a citation file. |
| [Ollama](https://github.com/ollama/ollama) separates installation by platform. [llama.cpp](https://github.com/ggml-org/llama.cpp) moves quickly from setup to tools. | Windows quickstart with a visible expected result. Alternate platforms carry explicit verification limits. |
| [Transformers](https://github.com/huggingface/transformers) organizes use cases. [LangGraph](https://github.com/langchain-ai/langgraph) links a focused introduction to its ecosystem. | The [guide](docs/README.md) routes users by task and separates protocol setup from SDK use. |
| [MLX](https://github.com/ml-explore/mlx) pairs examples and citation. [JAX](https://github.com/jax-ml/jax) demonstrates concepts in code. | Runnable examples show the consequences of a source edit. |
| [SGLang](https://github.com/sgl-project/sglang) enumerates hardware coverage. [FlashAttention](https://github.com/Dao-AILab/flash-attention) spells out installation conditions. | Each client has an observed boundary and open questions. |
| [PyTorch](https://github.com/pytorch/pytorch) explains components. [OpenTelemetry Collector](https://github.com/open-telemetry/opentelemetry-collector) identifies stability levels. | A compact architecture view links to detailed flows and a staged roadmap. |
| [Redis](https://github.com/redis/redis) organizes navigation by use case. [DuckDB](https://github.com/duckdb/duckdb) uses short data examples. | CLI and Python recipes share a concrete local workflow. |

The [design system](REPOSITORY_DESIGN_SYSTEM.md) records original concepts, assets and regeneration. Markdown keeps review and reproduction in the same checkout. If search and version navigation become important, evaluate [Material for MkDocs](https://squidfunk.github.io/mkdocs-material/) for Python tooling, [VitePress](https://vitepress.dev/) for a Vue site or [Docusaurus](https://docusaurus.io/) for a versioned portal. No site build or hosting dependency is needed today.

## Evidence boundaries

The [M9 report](M9_REPORT.md) supplies the paired measurements. Both engines agree on the scoped checks. The cache wins all 15 latency pairs and uses less retained storage. Explicit bindings catch all 15 stale cases and missing bindings miss all 15. The [research guide](docs/research.md) retains earlier missed targets and failed autonomous use. The [Generation II questions](GENERATION_II_RESEARCH_ROADMAP.md) carry no performance promises.

The public snapshot excludes original external inputs and private logs. The synthetic [smoke check](benchmarks/smoke.py) verifies behavior only. This redesign adds no new competitive measurements or client acceptance results.

## Review and release

Six structured forms, a pull request checklist, security and conduct policies, authorship, citation and contribution guidance accompany the examples. The workflow builds a wheel on Windows and checks documentation on Linux with read-only repository permissions, pinned action commits and no stored checkout credentials. Review [GitHub Actions security guidance](https://docs.github.com/en/actions/reference/security/secure-use) before changing triggers. Run example extraction only on trusted sources because it executes Python from Markdown.

See [visual checks](REPOSITORY_VISUAL_VALIDATION.md), [licensing](docs/licensing.md) and [publication steps](REPOSITORY_RELEASE_CHECKLIST.md).

## Local validation record

The final change set adds 77 files and modifies only README.md among the original files. Use `git diff --name-status de7c730...HEAD` for the inventory.

| Check | Observation |
|---|---|
| Fresh clone of public main, Windows 11, CPython 3.13.1 | README install and isolated demo succeeded. All 43 public tests passed. |
| Rebuilt redesign wheel | Installed successfully. pip check passed. 43 tests passed again in 2.896 s. |
| Examples | Demo and both example programs ran. The recorded decision became stale while the historical rule stayed verified. SDK snippets and CLI exercises passed, including local registration and removal for three configurations in temporary fixtures. |
| Benchmark smoke | Both implementations passed synthetic current, contradicted and historical queries. No new timing result. |
| Documentation | 38 Markdown files, 185 local references, 28 SVGs, CFF 1.2.0 schema and benchmark figures checked. Six issue forms and workflow permissions passed structural checks. |
| External URLs | 51 of 52 HTTP checks returned 200 with a browser user agent. The archived audit's unpublished PyPI name lookup still returned the documented 404. A successful response does not verify live counts. |
| Privacy and dependencies | Reviewed added paths and scanned added text for common credential patterns, user paths and private branch identifiers. No matches. The runtime-only pip-audit check reported no known vulnerabilities for pathspec 0.12.1. This excludes build and development dependencies. |

A first build included root AUTHORS.md as a license file through setuptools automatic discovery. Moving the credits into docs restored the original bytes. With setuptools 80.10.2 and SOURCE_DATE_EPOCH=1700000000 the baseline and final wheels both produced SHA-256 `bfda189b68216c8cfa850b94df2341aeb4fc5f1a94d29017589948ea2c6b3660`.

The local audit tool installation emitted a Pillow compatibility warning for an unrelated Streamlit installation. Audit tools were installed in a separate target directory. The project environment passed its dependency check. Hosted Actions and GitHub rendering remain unverified.
