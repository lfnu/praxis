# Hermon Engine provider

**Status: Planned (roadmap phase 3).**

Praxis reaches Hermon Engine through its ordinary provider interface
(`src/praxis/providers/base.py`), registered as the `hermon` vendor. No vendor
SDK: a thin HTTP client, like every other provider.

## Contract

| Role | Praxis spec | What Hermon returns |
|---|---|---|
| Planner | `hermon:<model>` | Streamed text, one Praxis command per line (the grammar in the README) |
| Decisions | `--decider structured:hermon:<model>` or a native `hermon` decider | Typed answers: for me, done, risky, stale |
| Grounding | pointer lane or `find` | Element or point candidates for a described target |
| Speech | `--stt hermon:<model>` | Transcripts, with language detection |

- Authentication: a key from the environment (`HERMON_API_KEY`), never on disk,
  never in logs, scrubbed from errors.
- Base URL in `[base_urls] hermon = "https://..."`; cleartext refused except loopback.
- Disclosure: the consent screen names "Hermon (MapleAI)" with the endpoint's
  host, like any other provider.
- Timing: the provider sets `self.timing` so the six clocks stay complete.

## Tests to write first

1. A mocked streaming planner reply produces the expected command lines.
2. A decision reply maps to typed decisions; a malformed reply asks instead of acting.
3. A key never appears in an error, a log line or a test snapshot.
4. `providerPolicy = "hermon-only"` profiles accept only `hermon` and `hermon-infra` specs.
