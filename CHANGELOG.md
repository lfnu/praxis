# Release notes

## Unreleased

- [Solar Commons](docs/learning-studio.md) adds a Rust learning coordinator, an offline WebAssembly lab, optional local AI hints and a replayable practice notebook.
- Guide adds five teaching strategies. The read-only `praxis_pathway` tool and ATHENA snapshot preview can return a next case without learner prose.
- Mac connections without a mode and requests for Drive without consent fall back to Dry-run.
- The planner checks Guide before processing any learning request, including routine replay.
- The [teaching guide](docs/README.md) and [brand kit](docs/brand/BRAND.md) include a practice exercise, wordmarks and presentation artwork.

## 0.1.0 · 19 December 2026 · Source preview

LFNU Praxis starts a new version line from MapleAI Glide at `ad29d84`. See [NOTICE](NOTICE.md) for the upstream history.

- Praxis Desktop starts new Mac users in Dry-run. Guide offers Predict, Hint, Check and Reflect. The runtime refuses to replay learning requests through an acting session.
- The local pendulum lab exports simulated measurements and the numerical method as a JSON draft. It sends nothing to a university.
- Nine [university profiles](EDUCATIONAL-PROFILES.md) restrict execution modes. They are unsigned examples.
- The Praxis SDK preview verifies signed, read-only ATHENA snapshots against an externally supplied identity and rejects tenant, cursor and revision conflicts.
- Installers, package names, owner proofs, profiles, MCP tools, update feed and data paths have new identities. Update clients and runtime together. Use [the migration preview](README.md#migration) before importing preferences.
- The installer now stops on empty or missing downloads even when curl exits successfully.

Signed distribution, ATHENA login and institutional write access are unavailable in this preview. Windows and Linux still require platform qualification.
