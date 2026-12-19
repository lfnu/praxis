# Integrations

Contracts between LFNU Praxis and optional external services. Each
folder starts with a README that states the contract, its status and the
tests that will hold it. Code follows the contract, never the other way
round.

| Folder | Target | Status |
|---|---|---|
| [maple-runtime/](maple-runtime/) | MAPLE Runtime, Harness, Guard, Resonance, WorldLine | Consequence adapter available, compiled missions planned |
| [hermon-engine/](hermon-engine/) | Hermon Engine neural inference | Planned (phase 3) |
| [hermon-infra/](hermon-infra/) | Hermon Infra hosted and private inference | Planned (phase 3) |
| [hermon-knowledge/](hermon-knowledge/) | Hermon Knowledge packs and compiler | Planned (phase 3) |

Ground rules: integrations are optional, never lower the local safety floor,
never slow the fast local path, and disclose every byte that leaves the
machine. See [docs/ecosystem/MAPLEAI-HERMON-INTEGRATION.md](../docs/ecosystem/MAPLEAI-HERMON-INTEGRATION.md).
