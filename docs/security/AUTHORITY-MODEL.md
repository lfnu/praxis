# The Praxis authority model

Computer-use agents hold unusually sensitive permissions. Praxis treats three
kinds of authority as separate grants that never stand in for each other.

| Authority | Question it answers | Examples |
|---|---|---|
| **Observation** | What may Praxis see, and who else may see it? | Screen frames, audio, accessibility text, which provider receives them |
| **Interaction** | What may Praxis do in an interface? | Click, type, scroll, open an app, focus a field |
| **Consequence** | What effects may Praxis cause in the world? | Send a message, submit a payment, delete records, publish a document, operate a machine |

## Why they must stay separate

- Granting **Screen Recording** to Praxis is an OS-level observation permission
  for the app. It is not consent to send your confidential screen to any model,
  and it is not permission to act. Praxis asks, separately and before the first
  frame, which services may receive what it sees.
- Approving a **click** is an interaction grant. The click may submit a
  transfer, a contract or a deletion. Authority over that effect has to be
  granted for the effect itself, not inferred from the click.
- A **profile** or an **MCP client** can request capabilities. It cannot grant
  itself observation of more apps, more interaction modes, or any consequence
  the user or organisation has not granted.

## How each authority is enforced today (Shipping)

| Authority | Mechanism | Where |
|---|---|---|
| Observation | One disclosure screen before any frame; menu-bar "Screen → provider" indicator; Private mode captures one app and masks the rest; password fields never read and masked in frames; `--exclude-app`; local-only speech and local models | `app/Sources/PraxisClient/Capture.swift`, `SecureFieldMask.swift`, `src/praxis/privacy.py`, `src/praxis/safety/egress.py`, Windows and Linux consent in `clients/core` |
| Interaction | Modes (Dry-run, Background, Drive, Guide); Drive needs its own setting; Guide refuses every acting command; the command grammar parser; the acting lock; Esc twice; user input takes over | `src/praxis/commands.py`, `src/praxis/act/`, `src/praxis/safety/killswitch.py`, `src/praxis/safety/acting.py` |
| Consequence | The safety gate: deny rules, risk decisions, and confirmation before sending, deleting, paying, entering credentials, quitting apps and closing windows; no answer means no | `src/praxis/safety/gate.py`, `clients/brain/gate` |

## Where it is going (Planned)

| Phase | Change |
|---|---|
| 2. Harden | Per-session observation ledger (what was captured, which provider got it); MCP clients get scoped grants (observe-only, interact, act) instead of one bearer token for everything |
| 3. Integrate (preview shipped) | Consequential actions are classified into Maple capability names (`external.send`, `payment.submit`, ...) before they reach the gate, so the same effect gets the same decision whatever button triggers it |
| 4. Profiles (session loading shipped) | Profile capabilities become the allow-list for a session; profile confirmations are added to the floor; signatures are checked against trusted publisher keys |
| 5. Missions | When MAPLE is present, consequence authority comes from **Maple Guard** grants scoped to capability, target and effect, with Resonance approval for high-impact actions, and each grant and outcome is written to **WorldLine** as evidence |

How phases 3 and 4 work today, and the MAPLE protocol behind them, is in
[CONSEQUENCE-AUTHORITY.md](../ecosystem/CONSEQUENCE-AUTHORITY.md).

## Rules for anyone changing this

1. A grant in one authority never implies a grant in another.
2. The local safety floor applies even when Maple Guard grants an effect.
   Guard can require more, never less.
3. No remote party (profile publisher, MCP client, MAPLE, Hermon) can lower
   what the user set on their own machine.
4. When Praxis cannot tell which effect an action has, it treats it as the most
   consequential one it might be and asks.
5. Every new capability name states which authority it belongs to and which
   floor item, if any, it falls under.
