# Praxis Connect

Run `praxis mcp` over stdio with a trusted local agent. See [configuration and tool names](README.md#praxis-connect--mcp). A client with access can request frames, change supported modes, run tasks and stop work. With no desktop connected the fallback uses local capture and Dry-run. Observation can still disclose data.

For HTTP, keep the listener on loopback and inject a random `PRAXIS_MCP_TOKEN` of at least 32 printable non-space ASCII characters through the environment. The token covers the bridge. Distinct per-client grants, expiration and institutional delegation remain planned. Do not expose it to a classroom network.

Try `praxis_run_task` with mode `guide` and text `/learn hint Where is the angle control?` on a connected Guide-capable client. Follow the returned ID with `praxis_task_status` and use `praxis_stop` to interrupt. Normal mode validation, model routing restrictions and the safety gate apply. This path does not import a CLI session’s profile or academic privileges.

For a rehearsal before any observation, install the native engine with `make native` and call [`praxis_review`](docs/rust-runtime.md) in Guide mode. Let the learner perform the experiment. The report cannot authorize actions, award credit or write an academic record.
