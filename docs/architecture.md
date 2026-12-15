# Danaco Core: Architecture overview

The diagram shows the main parts of the product and the direction of requests. It omits hosts, addresses and implementation details.

```mermaid
flowchart LR
    U([User])
    C0["LexAI Pro<br/><small>analysis MCP server</small>"]
    C1["Bridges<br/><small>MCP access to the law repository</small>"]
    C2["Documents<br/><small>PDF generator</small>"]
    C3["Assistant<br/><small>legal questions</small>"]
    U --> C0
    C0 --> C1
    C0 --> C2
    C0 --> C3
```

| Part | Role |
|---|---|
| LexAI Pro | analysis MCP server |
| Bridges | MCP access to the law repository |
| Documents | PDF generator |
| Assistant | legal questions |
