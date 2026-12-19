# Security

LFNU Praxis can see your screen and, in `--live` mode, control your mouse and keyboard. Treat it like any tool with those powers.

## Reporting a vulnerability

Please report privately to the LFNU maintainers through a private security advisory on [lfnu/praxis](https://github.com/lfnu/praxis/security/advisories/new). If the issue also affects the upstream project, Freefall, we coordinate disclosure with its maintainers. Do not open a public issue for vulnerabilities. We aim to reply within 7 days.

## What the project guarantees

- **Disclosure first.** The app streams the whole screen to the model you pick by default and says so on one screen, accepted once, before any frame is sent; the menu bar shows what is sent and to whom while it runs. Private mode sends one app only. The command line injects nothing unless you pass `--live` and confirm at the prompt.
- **Kill switch.** Esc twice within 1 s stops the run and releases held keys. Real mouse or keyboard input pauses the agent. `--live` refuses to start if the listen-only input tap cannot be installed.
- **Confirmation for irreversible actions.** Sending a message or email, deleting, purchases and payments, and entering credentials ask first (the user can turn these off; quitting an app or closing a window or tab still asks). See the Safety section of the README.
- **Passwords stay out.** Password and secure text field values are never read or sent. On macOS the app also blacks out password fields in every frame before it is encoded. The focused password field is always covered, wherever it is: on the whole screen the focused application's focus is checked (so a prompt in another app's panel counts), in Private mode the shared app's. When the app cannot tell whether the focused element is a password field, cannot read its bounds, or does not have Accessibility access, it sends no frame. Other password fields of the front app (or the shared app) are hidden on a best-effort basis, from a scan refreshed at most every half second. Chrome and other Chromium browsers are asked to expose their page content to Accessibility. When a browser reports the page as the focused element, the app asks the page for its focused element and then for the element at the caret. No frame is sent when the page shows no content to Accessibility, when a read fails, or when neither answers and a check of that page has not yet found it free of password fields. While a session runs, these browsers build accessibility trees, which costs them some CPU and memory. This browser path has not yet been checked on a real Mac, so for now treat password fields in Chrome and other Chromium browsers as best effort. While frames are held for more than about 2 s, the app says why and the agent pauses instead of acting on an old screenshot; if the hold lasts, the run stops and names the cause. Fields an app does not report to Accessibility, custom controls, and the Python-only capture of `praxis run` are not covered.
- **No remote telemetry.** Timing logs are local JSONL files under `runs/`. Nothing is sent anywhere except the model and decision providers you configure.
- **Provider credentials.** The Mac app uses Keychain and the runtime reads environment variables. Optional MAPLE enrollment can use a protected file key or Secure Enclave. Hermon binding takes a private token file. Config files only name the variable. Logs record variable names, never values. Provider error messages are reduced to the error text.
- **Pinned dependencies.** Exact versions in `pyproject.toml`.

## What you should know

- Screenshots of your screen are sent to the model provider you choose, and to the decision provider for risk and verification checks. Use a local server (`ollama:`, `lmstudio:`) if that is not acceptable.
- `runs/*.jsonl` contains the prompts, typed text and model output. Keep it private.
- Exclude apps from capture with `--exclude-app <bundle id>` (for example a password manager).
- Command line: grant Screen Recording, Accessibility and Input Monitoring only to the terminal you run it from. Mac app: grant Screen Recording, Accessibility and Microphone to Praxis itself (Input Monitoring only if macOS asks), not to a terminal.

## Authority model

Praxis separates what it may see (observation), what it may do in an interface (interaction) and what effects it may cause (consequence). A permission in one never implies the others. The model and the planned enforcement path through Maple Guard are described in [docs/security/AUTHORITY-MODEL.md](docs/security/AUTHORITY-MODEL.md).

## Known gaps in this fork

- `src/praxis/update_keys.json` has no update-signing key yet, so `praxis update` verifies and installs nothing. LFNU’s Ed25519 key (kept off GitHub) and signed releases come first in roadmap phase 2 ([docs/ROADMAP.md](docs/ROADMAP.md)).
- Praxis Profiles are a preview: profiles are validated and their safety floor is enforced by the validator, and the CLI loads them with `run --profile`. Pin a trusted key to require verification. Desktop and MCP sessions do not enforce the profile. See [security architecture](SECURITY-ARCHITECTURE.md).
