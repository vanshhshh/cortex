# Consistency model

Independent connections serialize through SQLite BEGIN IMMEDIATE with a 15-second busy timeout. Agent reads also synchronize and increment counters so they acquire the writer lock. This favors consistency over concurrency. Each response refers to a pinned revision. An exception rolls back all changes. SDK clients should retry contention after checking the outcome of a write. Same-record retries encounter a duplicate ID or spent grant. Competing corrections are checked against prior replacements. A revision change invalidates pending grants.

Eight parallel writers retained eight records in test_u81. Independent clients also restarted against one file in U81sdk and U81confirm. No distributed lock, network filesystem, concurrent config editor or high-load throughput guarantee. SQLite recovery and the existing interrupted-write tests provide partial coverage. No power-loss qualification for the new package.
