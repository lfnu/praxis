# LFNU Praxis in the MapleAI × Hermon ecosystem

Praxis is LFNU’s interaction layer for teaching, learning and research. This document defines where it sits, what it owns, what it borrows,
and the contracts it uses to talk to the rest of the ecosystem.

Status: Praxis ships standalone today. Every integration below is **Planned**
unless marked otherwise, and each one is optional: basic voice, screen and
non-consequential navigation never require MapleAI infrastructure.

---

## 1. Brand and product hierarchy

| Name | Role |
|---|---|
| **MapleAI** | Foundational intelligence infrastructure (the company and platform) |
| **MAPLE** | The intelligence operating system: Runtime, Harness, Guard, Resonance, WorldLine |
| **LFNU Praxis** | Universal computer-use intelligence: observe and operate applications |
| **Hermon** | Neural and knowledge intelligence: Engine, Infra, Knowledge, Studio |
| **Wish** | The human–intelligence workspace (and Wish Code for coding) |
| **Maple Code** | Coordination of existing coding agents |

ATHENA retains academic authority. The [MAPLE consequence adapter](CONSEQUENCE-AUTHORITY.md) is available for CLI sessions.

## 2. Responsibility boundaries

| Product | Owns | Praxis's relationship |
|---|---|---|
| **LFNU Praxis** | Perception, interaction, execution on real applications, the local safety floor | – |
| **Wish** | Persistent human–intelligence workspace | Hosts Praxis as a capability: "see my screen", "do this in that app" |
| **Wish Code** | Coding-agent experience | Calls Praxis for IDE, browser and dashboard work beside code |
| **Maple Code** | Coordinating coding agents | Uses Praxis as one more agent capability through MCP or IABI |
| **Hermon Studio** | Authoring intelligence artifacts and applications | Authors Praxis Profiles, knowledge packs and evaluation suites |
| **Hermon Engine** | Neural inference | A Praxis model provider (`hermon:`) for planner, decisions and grounding |
| **Hermon Infra** | Hosted and private inference infrastructure | A Praxis provider endpoint for managed and enterprise deployments (`hermon-infra:`) |
| **Hermon Knowledge** | Knowledge semantics, linking, compilation and qualification (HKO, KIR, HKP) | Resolves the knowledge packs a profile names into context and capability adapters |
| **MAPLE Runtime** | Missions, agents, scheduling, execution governance | Receives compiled computer-use missions (MIR) and schedules them |
| **Maple Harness** | Mission harnessing and qualification | Runs Praxis missions with state binding, checkpoints and recovery |
| **Maple Guard** | Enforcement of authority and policy | Issues consequence grants; Praxis's floor still applies |
| **Maple Resonance** | Approval and commitment boundary | Brings the human into high-impact decisions |
| **WorldLine** | Operational provenance and evidence | Stores Praxis's execution records |

Praxis does not duplicate any of these. If a feature belongs to one of them,
Praxis calls it.

## 3. Integration surfaces

```mermaid
flowchart LR
    subgraph Praxis
        B[Brain]
        GATE[Safety gate]
        PROF[Profiles]
        MCP[MCP server]
        EV[Execution record]
    end
    HE[Hermon Engine] <-- provider adapter --> B
    HI[Hermon Infra] <-- provider adapter --> B
    HK[Hermon Knowledge] -- packs, adapters --> PROF
    MR[MAPLE Runtime / Harness] <-- MIR missions --> B
    MG[Maple Guard] -- consequence grants --> GATE
    EV -- evidence --> WL[WorldLine]
    W[Wish · Wish Code · Maple Code] <-- MCP / IABI --> MCP
```

| Surface | Direction | Contract | Status |
|---|---|---|---|
| Model provider | Praxis → Hermon Engine / Infra | Praxis's provider interface (`providers/base.py`): streamed command lines, typed decisions, grounding | Planned (phase 3) |
| Knowledge packs | Hermon Knowledge → Praxis | Pack id and version in a profile; resolved to vocabulary, context and capability adapters | Planned (phase 3) |
| Capability provider | Wish, Maple Code, any agent → Praxis | MCP today (`praxis mcp`: observe, run task, act, decide, point, stop, set mode); IABI later | MCP Shipping, IABI Planned |
| Missions | MAPLE Runtime ↔ Praxis | MIR: a typed plan of operations with preconditions, expected effects and verification conditions | Planned (phase 5) |
| Authority | Maple Guard → Praxis | Scoped grants: capability, target, effect, expiry; checked by the gate in addition to the floor | Planned (phase 3–5) |
| Approval | Maple Resonance ↔ Praxis | Praxis's confirmation pill becomes one Resonance surface; the user still answers on their own machine | Planned (phase 5) |
| Evidence | Praxis → WorldLine | Execution record: frames seen (hashes, not pixels, by default), decisions, grants, actions, verification | Planned (phase 2 local, phase 5 WorldLine) |

Integration contracts live in [`integrations/`](../../integrations/), one
folder per target, each starting with its README.

## 4. Praxis as a capability inside other products

Praxis must work in two shapes:

1. **Standalone desktop product.** The menu-bar app (macOS) and the Windows and
   Linux clients, with their own onboarding, consent and settings.
2. **Capability provider.** Another approved application asks Praxis to observe
   or act. The host never receives OS permissions; it receives answers and
   results, under the same gate, consent and floor as the standalone app.

In both shapes the user's machine is the authority of last resort: the person
in front of the screen can always see what Praxis is doing and stop it.

## 5. Domain ecosystems

Domain ecosystems specialise Praxis through **Praxis Profiles**, not forks.

| Ecosystem | Example profile | Specialised behaviour |
|---|---|---|
| Demeter | Field and Laboratory Assistant | Navigate agricultural and lab systems, organise observations, prepare analysis |
| Athena | Learning and Research Assistant | Operate educational software, research resources and learning workflows |
| Pheme | Knowledge and Media Assistant | Research, organise, prepare and verify communication artifacts |
| Themis | Professional Knowledge Assistant | Navigate research and document tools under domain-specific authorisation |

Each ecosystem owns its knowledge, workflow definitions, professional rules,
integration adapters, commercial model and acceptance criteria. Praxis owns the
shared interaction and computer-control foundation. See
[docs/profiles/PRAXIS-PROFILES.md](../profiles/PRAXIS-PROFILES.md) and the
domain reference profile
[`profiles/reference/field-lab-assistant.praxis.toml`](../../profiles/reference/field-lab-assistant.praxis.toml).

### Why one runtime (Approach B)

| | A: a fork per domain | B: one runtime with profiles (chosen) |
|---|---|---|
| Early customisation | Easy | Needs the profile system |
| Security fixes | Applied N times | Applied once |
| OS permission changes | Every fork breaks separately | Fixed once |
| Model-provider updates | N integrations | One |
| Domain freedom | Total, including breaking the floor | Within declared capabilities and the floor |

Individual domain forks stay possible for exceptional requirements, but they
are not the default.

## 6. Ground rules for every integration

1. Integrations are optional and additive. Removing MAPLE or Hermon must leave
   a working Praxis.
2. Nothing remote lowers the local safety floor (see
   [AUTHORITY-MODEL.md](../security/AUTHORITY-MODEL.md)).
3. The fast local path stays fast: no integration may add a network round trip
   to instant commands or to non-consequential navigation.
4. Every integration states what data leaves the machine, to whom, and when,
   and the user sees it before it happens.
5. Contracts are versioned and tested like the client–brain protocol: a schema
   first, then implementations checked against it.
