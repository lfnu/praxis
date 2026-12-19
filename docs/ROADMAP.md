# LFNU Praxis engineering workstreams

See the [release roadmap](../ROADMAP.md) for LFNU milestones. The numbered phases below describe inherited workstreams. The local loop must work without institutional services.

## Phase 0 · Provenance and qualification

The [fork baseline](../NOTICE.md) preserves both upstream projects. Qualify the Mac, Windows and Linux permission matrix and record fresh measurements before publishing performance claims.

## Phase 1 · LFNU identity

The source tree carries LFNU package and installer identities, new Mac and Linux icons, synthetic desktop screenshots and a local lab. Publication, notarization and installer qualification remain separate steps.

## Phase 2: Harden (Next)

The first things a security reviewer will ask about.

1. **Own the release chain.** Generate LFNU’s Ed25519 update key off GitHub, publish its public half in `src/praxis/update_keys.json`, sign `praxis-update.json`; Apple Developer ID signing and notarisation; Authenticode for the MSI; signed AppImage.
2. **Permissions audit.** Screen Recording, Accessibility, Microphone and Input Monitoring on macOS; UI Automation and input injection on Windows; portals and AT-SPI on Linux. Document exactly what each is used for.
3. **Egress audit.** Every host each provider can reach, every redirect rule, proxy handling; a per-session observation ledger the user can open.
4. **MCP authorisation.** Scoped grants (observe, interact, act) instead of one bearer token for everything; per-client consent.
5. **Command injection and prompt injection.** Extend the gate's corpus with on-screen prompt-injection cases; fuzz the command grammar in Python and Rust.
6. **Remote configuration and updates.** No remote switch can lower the floor; tests that prove it.
7. **Dependency audit.** `make ci-security` in CI on every pull request; SBOM per release.

**Exit:** a signed LFNU Praxis release for macOS, Windows and Linux; written threat model reviewed.

## Phase 3: Integrate (In progress)

- [x] Effect classification: consequential lines named with Maple capability names before MAPLE sees them (`src/praxis/authority/effects.py`).
- [x] MAPLE consequence authority (CAP v1): single-use grants bound to the intent and the observed state, fresh signed approval, redemption at the consequence boundary, signed receipts; fail-closed ([CONSEQUENCE-AUTHORITY.md](ecosystem/CONSEQUENCE-AUTHORITY.md)).

- `hermon` and `hermon-infra` providers for planner, decisions, grounding and speech ([integrations/hermon-engine](../integrations/hermon-engine/README.md), [hermon-infra](../integrations/hermon-infra/README.md)).
- Hermon Knowledge Pack resolution for profiles ([integrations/hermon-knowledge](../integrations/hermon-knowledge/README.md)).
- [x] Optional MAPLE grants checked in addition to the floor (MAPLE can require more, never less).
- Praxis as a capability in Wish and Maple Code (MCP now, IABI next).

**Exit:** a Hermon-only profile runs end to end with no other provider; a Guard grant is required for a named effect and the floor still asks.

## Phase 4: Praxis Profiles (CLI preview)

- [x] Format v0alpha1, JSON Schema, validator with the safety floor, Ed25519 detached signatures, `praxis profile validate | show | keygen | sign`, five reference profiles and nine university examples.
- [x] Load a profile into a session (`praxis run --profile`): capabilities become the allow-list, confirmations join the floor, modes are restricted. Capture restrictions: next.
- [ ] Trusted publisher keys and revocation; organisation-managed trust through Maple Guard.
- [ ] Evaluation runner: drive Praxis in dry-run against FixtureApp scenarios and report pass rates per suite.
- [ ] One generic and one domain reference profile qualified end to end.

**Exit:** a signed profile changes what Praxis may do, verifiably, and cannot lower the floor (conformance tests).

## Phase 5: Compiled computer-use missions (Planned)

- MIR operations with preconditions, effects and verification conditions ([research](research/SEMANTIC-COMPUTER-INTERACTION.md)).
- Maple Harness state binding, checkpoints and recovery.
- Resonance approval surfaces; execution records to WorldLine.
- Semantic capability adapters (rung 2 of the interaction ladder) loaded through profiles.

**Exit:** a multi-step consequential task runs as a mission with grants, evidence and a verified outcome, and is interrupted cleanly by Esc twice.

## Phase 6: Editions (Planned)

Community, Pro, Teams, Enterprise, SDK and managed Hermon intelligence, as
described in [product/EDITIONS.md](product/EDITIONS.md). Basic local computer
use stays free and open source.

---

## Always-on work

- Merge upstream Freefall fixes regularly; offer shared fixes back.
- Keep the six-clock latency benchmark green; instant commands under 50 ms p95.
- Keep every test offline and every platform's suite green.
