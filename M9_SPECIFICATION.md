# Runtime specification

## Domain

Let a snapshot S map included workspace-relative paths to byte strings. The scanner excludes hidden and sensitive names, links, configured ignores and nested repositories, as described in AUTOMATIC_SYNCHRONIZATION.md and UNIVERSAL_SECURITY_MODEL.md. Assume a trusted local SQLite store, stable files during observation and a fixed Python parser. The definition is about the indexed snapshot. Files after observation, generated behavior and unsupported language constructs are outside the contract.

For a byte string b, let H(b) be SHA-256 and D(b) the sorted multiset of tuples (kind, name, one-based line) from the module AST. The parser accepts UTF-8 with optional BOM. D contains top-level synchronous and asynchronous functions, classes, direct class methods and direct absolute imports, excluding future directives. Aliases retain the original module name. A from-import contributes the module once. Multiple supporting statements are distinct observations.

## Transition and recovery

1. Open a SQLite write transaction and read the last revision, path stamps and optional Git identity. Strict operations hash all included files. The cheaper metadata path may skip identical stamps and labels its results accordingly.
2. For each changed path record its new hash and D, or a tombstone on removal. Reject parse errors and detectable changes between manifest checks. A committed revision advances for the first observation, source changes or changed observed Git identity. An unchanged sync leaves the revision intact.
3. In that transaction append the revision deltas, replace changed current path references, retract every old import support for each edited path and insert all its new supports. Commit together. Failure before commit rolls back the transaction. Reopening uses the same workspace and Python policy. A missing supports table is reconstructed from current files.
4. At revision r, reconstruct a path from its latest delta at or before r, excluding tombstones. Revisions order observations, not Git ancestry. The surviving note log is filtered by source revision. Same-revision note changes cannot be individually replayed by time. Forget removes an entry from historical access too.

## Verification invariant

Define I(S,m) as the multiset of (path, line, module, source digest) drawn from D for module m. Apply the optional path restriction before counting. Return unknown for an empty indexed scope or a missing requested file. Otherwise verify required module a with optional forbidden module b exactly when |I(S,a)| > 0 and |I(S,b)| = 0, taking the latter count as zero when b is omitted. All remaining cases are contradicted. When a equals b both counts apply but evidence is included only once.

Initially the index is empty. On a transition each unchanged path retains precisely its previous contribution. Replacement removes exactly the old contribution for an edited path before adding the new one. Removal adds none. The disjoint union by path therefore preserves the invariant by induction under the scanner and storage assumptions. Historical reconstruction reaches the same multiset by last-write selection. This argument concerns the specified transition, not a machine-checked implementation proof. An alternative support preserves existence after another disappears. Absence depends on every in-scope path.

## Memory

A note carries source, agent label, workspace identity, scope, type, revision, text and declared path digests. Missing dependencies carry a null marker. Changing any declared digest invalidates an unreplaced record, including creating a previously absent path. Restoring identical content can revalidate it. Supersession takes precedence, then staleness, retraction and conservative same-scope conflict. Otherwise the note is attributed. It never proves a source fact. A protocol write requires an unexpired, single-use grant matching the exact content, agent and revision. Owner code has direct access.

## Cost

Strict verification walks the tree twice and reads included bytes even for a cache hit. Parsing depends on changed content. The module index serves current queries, while historical queries reconstruct snapshots. State grows with retained history. Memory conflict checking can be quadratic in retained records. Packet limits bound the rendered object, not the complete working set or transport envelope. There is no universal sublinear end-to-end bound.
