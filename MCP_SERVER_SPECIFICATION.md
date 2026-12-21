# Local stdio protocol

The server implements the [MCP lifecycle](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle), [stdio transport](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports) and [tools](https://modelcontextprotocol.io/specification/2025-11-25/server/tools) subset. Small standard-library framing keeps provider and ASGI dependencies out of the wheel. The separate official Python MCP 1.30.0 client negotiated 2025-11-25. Older advertised protocol dates were not all independently exercised.

UTF-8 JSON-RPC lines are limited to 65536 bytes. Initialize, initialized, ping, tools/list, tools/call and EOF shutdown. Up to 16 outstanding calls with one serialized worker per connection. Cancellation skips queued work or suppresses a running reply. It cannot revoke an already committed write. Oversized frames terminate the stream. Errors use JSON-RPC for invalid methods or requests and isError for operation failures. Successful results include structuredContent plus compact JSON text. No diagnostic prints to stdout.

All names begin cortex_. The source of truth for closed input schemas is cortex.protocol.tools().

Operation | Required fields | Semantics
---|---|---
context | task | matching paths, symbols and attributed notes
search | query | substring matches
changes | none | since optional, defaults to previous source revision
dependencies | none | optional exact module name and path
verify | name | requires an absolute module, optional forbidden module and path
memory_read | none | query, id or revision
memory_write | kind, text, scope, source, dependencies | exact prior grant, optional replaces
explain | id | note metadata, dependency hashes and status
sync | none | explicit full content check
stats | none | counters and metadata scan

The last three readout types without item lists have fixed compact responses. List packets accept a byte budget. History is addressed by local integer revision. No tool accepts shell commands, arbitrary file reads, URLs or provider credentials. The registered set favors explicit schemas over one generic dispatcher. All ten schemas cost 4069 compact JSON bytes in the test.
