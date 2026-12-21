# License decision for the owner

**Pending.** No grant has been made. The [existing review](../M9_LICENSE_AUDIT.md) covers the public package. Confirm authority over each contribution and the generated compiler source before licensing. Keep third-party notices and attribution. Exclude external source fixtures, weights, private archives and downloaded data from any grant.

| Candidate | What it would mean |
|---|---|
| [MIT](https://choosealicense.com/licenses/mit/) | Short permission and notice terms. No express patent grant in the text. |
| [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0) | Explicit contributor patent terms with termination for specified patent litigation. Redistributors must mark changed files and preserve applicable notices. |

Recommend Apache-2.0 for the infrastructure code subject to rights review. Ask the owner to explicitly confirm whether documentation and original vector artwork are included. Decide trademark policy separately. The existing pathspec 0.12.1 dependency ships separately under MPL 2.0. Build tools, Chrome, preview CSS and fonts are external. The new figures use project drawing code and the demonstration uses synthetic files. The conduct policy links to its upstream terms.

## Proposed patch after approval

1. Record the approved scope and any exclusions. Put the [unaltered Apache text](https://www.apache.org/licenses/LICENSE-2.0.txt) in root `LICENSE`. Preserve required attribution in `NOTICE` where applicable. Do not infer authorship or dates.
2. Following the [packaging guide](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/), replace the build requirement with `requires = ["setuptools>=77.0.3"]` and add `license = "Apache-2.0"` and `license-files = ["LICENSE"]` under `[project]`. Include `"NOTICE"` in that list if created.
3. Replace the pending README statement with a link to the approved license and scope. Update contribution terms, changelog and citation metadata. Retain the historical audit as a dated record.
4. Build new source and wheel distributions, inspect their contents and license metadata, test a fresh install and obtain a separate release decision. No package release is implied by this proposal.
