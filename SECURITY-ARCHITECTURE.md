# Security boundaries

| Authority | Working controls | Residual risk |
|---|---|---|
| Observe | OS grants, Mac disclosure and Private mode, provider selection | A dry run can send sensitive pixels or text. Terminal capture lacks Mac client masking. |
| Interact | Command parser, Guide refusals, acting lock, consent and stop controls | Background can still change an app. A target can move between observation and action. |
| Cause an effect | Risk rules, confirmations and optional CLI profile and MAPLE checks | Effect classification can miss a consequence. Institutional writes require an independent server-side deny. |

The loopback session verifies owner proofs in both directions. The LFNU domain labels require a matched client and runtime. Untrusted web content and model output cannot grant permissions. The Guide teaching prompt supplies advice. The command parser and executor enforce the input boundary.

Restrict model destinations and keep confirmations enabled. CLI logs, prompts, notes and history may contain personal information. Use a dedicated account and remove synthetic data after trials. Local model selection does not make every speech, decision or update endpoint local. Review [data flow](README.md#what-leaves-your-computer), [security reporting](SECURITY.md), [authority rules](docs/security/AUTHORITY-MODEL.md) and [consequence checks](docs/ecosystem/CONSEQUENCE-AUTHORITY.md).
