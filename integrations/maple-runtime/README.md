# MAPLE Runtime integration

**Preview.** The [inventory proof](STOCK.md) uses CAP v1. General missions remain planned.

Per-effect MAPLE grants already work: see
[docs/ecosystem/CONSEQUENCE-AUTHORITY.md](../../docs/ecosystem/CONSEQUENCE-AUTHORITY.md)
(`praxis run --maple-socket ...`). What follows is the mission path built on it.

When MAPLE is present, Praxis can run multi-step, consequential work as
**missions** with authority, evidence and recovery. The fast local path stays
as it is; a profile chooses when the mission path applies
(`execution.missionPath = "never" | "consequential" | "always"`).

## Mission flow

1. **Understand.** Praxis's planner proposes the steps for a request.
2. **Compile.** The proposal becomes a MIR mission: typed operations, each with
   preconditions, the capability it needs, the effect it expects and how to
   verify it. Coordinates never appear in MIR; they are an execution detail.
3. **Harness.** Maple Harness binds state (which document, which account, which
   revision), sets checkpoints and plans recovery.
4. **Authorise.** Maple Guard issues grants scoped to capability, target and
   effect, with Resonance approval for high-impact steps. Praxis's local floor
   still applies on top.
5. **Execute.** Praxis runs each operation through the interaction ladder
   (native API, semantic adapter, accessibility, verified vision, coordinates).
6. **Verify.** Praxis checks each verification condition and records the
   outcome.
7. **Record.** The execution record goes to WorldLine: grants, actions,
   observations (hashes by default), verifications, and any recovery taken.

## Interfaces

| Interface | Shape |
|---|---|
| Mission submit | MIR document in, mission id out |
| Operation dispatch | One MIR operation at a time to Praxis, with its grant |
| Observation | Praxis reports state and verification results, never raw screens unless the profile and user allow it |
| Interrupt | The user's Esc twice and takeover always win and are reported back as a mission interruption |
| IABI | Agents in MAPLE call Praxis as a capability through IABI; MCP stays for third-party agents |

## Tests to write first

- A mission step without a Guard grant is refused even if the floor would allow it.
- A Guard grant does not remove a floor confirmation.
- An interrupted mission records the interruption and stops; nothing retries silently.
