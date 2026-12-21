# From a file edit to a verification

![SDK and stdio clients invoke the workspace transaction. It observes, commits and returns evidence through SQLite.](../.github/assets/architecture-detail.svg)

1. A client selects an operation. The stdio server validates its schema. A Python caller can invoke the same runtime directly.
2. The scanner checks included files. Strict queries hash their contents. Edits replace the affected declarations and import supports together. Failed parsing aborts the update.
3. Current verification counts all supporting imports and forbidden imports. A historical query reconstructs the latest record for each path at the requested revision.
4. Results carry an observation boundary. The caller decides whether to expand evidence, use a model or seek review.

![Replacing one JSON import with pickle leaves one positive support but invalidates a rule forbidding pickle.](../.github/assets/differential-execution.svg)

The installed package stores changes and checks explicit note dependencies. It does not reuse arbitrary model reasoning. Snapshot consistency applies to the database. Keep the filesystem stable while reading.

[Formal contract](../M9_SPECIFICATION.md) · [Research modules versus installed paths](../M9_ARCHITECTURE.md) · [Guide](README.md)
