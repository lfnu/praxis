![LFNU Praxis — Think. Speak. See. Act. Learn.](docs/og.png)

# LFNU Praxis

**Think. Speak. See. Act. Learn.**

Praxis helps you learn by using real software. Ask about a control on your screen, test a prediction, or hand an approved step to the computer. Switch between voice and text, choose a local or hosted model, and stop with **Esc twice**.

[Source preview 0.1.0](CHANGELOG.md) · [Build](#install) · [Rust plan review](docs/rust-runtime.md) · [Teaching guide](docs/README.md) · [Brand kit](docs/brand/BRAND.md) · [Privacy](#what-leaves-your-computer) · [Security](SECURITY.md) · [Roadmap](ROADMAP.md) · [MIT](LICENSE)

## Design a solar study room

[Open the Solar Commons guide](docs/learning-studio.md) to try the adaptive learning studio. Choose a goal, predict a result and explain how you arrived at it. Change one input in a simulation, collect evidence and try a new case without help. Praxis keeps model suggestions, learner statements and computed results separate.

Run `make native` and `.venv/bin/praxis studio` for a local browser session. Optional coaching uses a model server you select on your computer. For a single offline file, install the Rust target with `rustup target add wasm32-unknown-unknown`, run `make studio-html` and open `dist/Praxis-Studio.html`. Save an unsigned notebook to resume. ATHENA retains academic authority.

[![LFNU Praxis Solar Commons learning studio](docs/solar-commons.png)](docs/learning-studio.md)

## Try an experiment

Open [docs/index.html](docs/index.html) locally in a browser. Predict how the period of a pendulum will change between 5° and 40°. Run both trials and save the data. The simulation works offline, with no AI model, permissions or account.

To add coaching on Mac, open **Praxis Desktop**, choose a vision model, review its data recipients and share just the lab window in Private mode. Select **Guide**. Each learning button prepares an editable question. Press Return to send it.

| Step | Example |
|---|---|
| Predict | What should I hold constant when I change the angle? |
| Hint | Help me find the control without giving away the result. |
| Check | Do the two recorded periods support my prediction? |
| Reflect | How could I test my explanation with another angle? |

Guide can point and explain. You perform the experiment. Its suggestions are model output and may be wrong. The exported JSON is a local draft. No grades, submissions or academic records are created.

<img src="assets/praxis-desktop.png" width="610" alt="Praxis Desktop practice screen with Dry-run selected and the emergency stop shortcut">

## Launch and stop on macOS

Select **Settings → Voice → Whisper Small** to keep dictation on the Mac. A local speech installation needs Python 3.12 or 3.13. Run `scripts/install.sh --brain` after installing a supported version. The installer keeps a developer environment with a different Python intact.

**Demo** always previews. Choose a working agent or use **Switch from Demo to installed Ollama**. Select **Background** for a launch behind your windows, or enable **Drive** to bring the app forward. Once connected, hold the Talk shortcut shown in the menu and say “Open Chrome Browser”. Release to finish. Dry-run only shows the plan.

The menu bar has **Stop**, **Turn Off** and **Quit**. Stop cancels work and discards the current recording. Turn Off also closes the connection, releases shortcuts and stops the backend the app started. Turn On reconnects. Quit exits the app.

## Install

This is a **source preview**. No LFNU signing key ships in the update feed. Build the Mac client on Apple silicon with macOS 14 or later and Command Line Tools. Python 3.13 supports the optional local speech stack. With Cargo installed, the build also compiles the Rust engine. For a Python-only build, run `PRAXIS_ENGINE=python make app` in a fresh checkout.

```sh
git clone https://github.com/lfnu/praxis.git
cd praxis
make app
make open
```

For the CLI alone, use Python 3.11 or newer and run `make venv` followed by `source .venv/bin/activate`. Verify the install without capturing a screen.

```sh
praxis --version
praxis profile validate profiles/university/*.praxis.toml
praxis profile show profiles/university/student.praxis.toml
```

See the [Rust clients](clients/README.md) for Windows and Linux previews. [Deployment notes](docs/deployment.md) cover release builds, signing and the SBOM.

## Verified execution across clients

**GLIDE-NEXUS-002 · local engineering preview.** Managed desktop sessions
refuse unsupported raw input. The CLI checks redeemed grants at dispatch.
The [mission and crash guide](integrations/maple-runtime/MISSIONS.md) shows
how to exercise the inventory control, terminate disposable workers and
verify a MAPLE WorldLine receipt offline. See the [engineering report](docs/audit/GLIDE-NEXUS-002-REPORT.md)
for the native qualification gaps. Production remains **NO-GO**.

## Praxis — Intent to Verified Outcome

**Experimental, GLIDE-NEXUS-001.** Try a synthetic receiving desk. Local Hermon
turns a typed request into a proposed quantity. The Rust Knowledge compiler
qualifies the receiving policy. Praxis shows the change before asking for approval.

```bash
scripts/stock-demo --intent "receive 12 units"
```

The default is a preview. With `--apply`, type `APPLY` after reviewing the
prompt to adjust a temporary bin. With `--qualify`, the built-in case uses a
scripted fixture answer and also tests refusal, revocation and a lost response.
Both write modes require a separate MAPLE service to grant the effect.
A fresh read-only process compares the result with the plan and receipt.
No real inventory, desktop input, cloud service or production credential is used.

The demo requires local sibling builds and the pinned Qwen3 file. See
[setup and migration](docs/architecture/MIGRATION.md), the
[engineering report](docs/audit/GLIDE-NEXUS-001-ENGINEERING-REPORT.md) and
[architecture series](docs/architecture/README.md). Production remains **NO-GO**.

## Migration

Praxis installs separately from MapleAI Glide. Quit the old runtime before starting Praxis. They share a default port and use separate acting locks. Keep legacy data in place as a backup.

- Run `praxis migrate` to preview and `praxis migrate --apply` to create new files. This copies language, frame rate, image size, JPEG quality and app exclusions from `~/.config/glide/config.toml` to `~/.config/praxis/config.toml`.
- Add `--include-notes` only after reviewing `~/.glide/app-notes.json`. Notes copied to `~/.praxis` can be sent to a model. Existing destination files block the import.
- Reconfigure providers, keys, consent, permissions and `PRAXIS_*` variables explicitly. Old task databases, logs, Keychain entries and signing credentials stay untouched. Revalidate and re-sign profiles in the new namespace. Update agent configs to use `praxis mcp` and `praxis_*` tools.

## Inside Praxis

[Praxis Runtime](ARCHITECTURE.md) connects Praxis Voice, Vision and Control. [Learning Mode and Praxis Profiles](EDUCATIONAL-PROFILES.md) serve different purposes. Guide changes how a model coaches. The CLI can also restrict execution using a verified policy. [Praxis for ATHENA](ATHENA-INTEGRATION.md) includes an offline signed snapshot reader. Live integration is planned. ATHENA retains academic authority. [Hermon](HERMON-INTEGRATION.md) and MAPLE are optional integrations.

**Observe → Interpret → Plan → Check → Act → Observe**

The MapleAI target loop, which Praxis grows into one stage at a time without breaking the fast local path:

**Observe → Understand → Resolve knowledge → Compile mission → Authorise → Execute → Verify → Learn**

| Stage | Status | Where |
|---|---|---|
| Observe (change-gated screen, voice, accessibility) | Shipping | `src/praxis/capture`, `src/praxis/audio`, `app/Sources/PraxisClient` |
| Understand (planner and decision models) | Shipping | `src/praxis/brain`, `src/praxis/decide`, `src/praxis/providers` |
| Resolve knowledge (Hermon Knowledge Packs) | Experimental stock pack | `integrations/hermon-knowledge` |
| Compile mission (MIR through Maple Harness) | Planned, phase 5 | `integrations/maple-runtime` |
| Authorise | Mandatory local floor and optional MAPLE CAP v1 preview | `src/praxis/safety`, `src/praxis/authority`, `clients/brain/gate` |
| Execute (accessibility, background input, drive) | Shipping | `src/praxis/act`, `clients/*` |
| Verify (decision model "is it done?") | Shipping, evidence record planned | `src/praxis/decide` |
| Learn (per-app notes today, profile evaluation next) | Partial | `src/praxis/app_notes.py`, `profiles/` |
| Praxis Profiles (schema, validator, CLI) | Preview | `src/praxis/profiles`, `praxis profile validate` |

## How it works

```mermaid
flowchart LR
    S[Screen stream<br/>change-gated, timestamped] --> P
    V[Voice<br/>partial transcripts] --> D
    D{Decision model<br/>for me? done? risky?} --> P
    P[Planner model<br/>one command per line] -->|each line as it is written| G
    D --> G
    G[Safety gate<br/>rules, risk, confirmation] --> E[Executor<br/>mouse and keyboard]
    E --> M[Your Mac]
    M -->|fresh frames| S
    U[You: Esc twice,<br/>mouse or keyboard] -.->|stop or pause| E
```

## Features

- **Native macOS app.** A menu-bar app with push to talk (hold the talk shortcut, ⌃Space by default), an on-screen companion that shows where it is about to act, and four input modes: Dry-run, Background (works inside another app while your pointer stays put), Drive, and Guide (explains, points and draws, never acts). See [The macOS app](#the-macos-app).
- **Spoken replies, off by default.** Answers are written on screen. Turn on Speak replies (Settings > Voice) and every reply is spoken as it arrives, on your Mac with no key and no network. An OpenAI voice is optional. The talk shortcut (⌃Space by default) or Esc stops it at once.
- **Any model.** One `vendor:model` string picks the planner: OpenAI, Anthropic, Gemini, OpenRouter, Ollama, LM Studio, vLLM or any OpenAI-compatible server. Or your ChatGPT plan, with no API key, through the Codex CLI you already signed in with. No vendor SDKs; every adapter is a thin HTTP client.
- **Model selection.** The first-run picker uses [historical fixture results](BENCHMARKS.md) where available. Choose a model explicitly to override it.
- **Sign in with ChatGPT (Mac).** One click runs the Codex sign-in and switches to your ChatGPT plan, with the usual disclosure first.
- **Full-duplex Live voice (opt-in).** Google's gemini-live-duplex-1 listens while it talks: talk over it and its voice and running actions stop; say "stop" and the work stops. See [Live mode](#live-mode-preview).
- **Consent before the first frame on Windows and Linux.** The client names every hosted service that gets your screen and sends nothing until you agree.
- **Continuous screen.** ScreenCaptureKit capture that only sends changed frames, downscaled and timestamped. Retina and multi-display aware. Hide any app from capture with `--exclude-app <bundle id>`.
- **Voice in.** Live microphone or a WAV file. Partial transcripts are checked while you speak, and the agent starts as soon as the request is complete.
- **Voice that stays on your Mac.** `--stt whisper-local` (Settings > Voice > "Voice stays on this Mac") turns speech into text on a local Whisper server on 127.0.0.1; other hosts, redirects and proxies are refused. See [Voice that stays on your Mac](#voice-that-stays-on-your-mac).
- **Speak your language.** `--stt-language es` (or fr, de, pt-BR, ar, hi, zh, ja, ko, ru ...) goes to speech-to-text and tells the planner how to read you; commands stay English.
- **Instant commands, no model.** "Scroll down", "next tab", "zoom in", "press cmd+t", "click", "type hello", "open Safari", and "again" or "a little more" after a scroll run in about a millisecond with no model call and no key, through the same safety gate and mode as everything else. Anything else goes to the model. See [Command grammar](#command-grammar).
- **Commands run as they stream.** The planner writes one command per line (`click`, `type`, `press`, `drag`, `scroll`, ...) and each line runs the moment it is complete.
- **Fast decision model.** Bounded questions (is this speech for me, is the step done, is this action risky, is the plan stale) go to a typed decision backend: OpenAI Decisions, structured output from any provider, TypeSafe, or an offline heuristic.
- **Realtime and computer-use models.** OpenAI Realtime, Gemini Live and Gemini Computer Use are supported providers.
- **Live mode (preview).** An always-on voice and screen session: one realtime model hears you, watches the screen and acts through tools while you talk. See [Live mode](#live-mode-preview).
- **Six clocks.** Every action logs observation, transport, inference, dispatch, app response and feedback time to local JSONL. `praxis replay` prints the table; `praxis bench` measures capture and provider latency.
- **MCP server.** `praxis mcp` lets other agents (Claude Code, Codex, Cursor) watch the screen, start tasks and send commands through the same safety gate. See [Use it from other agents](#praxis-connect--mcp).
- **Brain server.** `praxis serve` runs the planner, decision model, safety gate and task list behind a local WebSocket. The macOS app streams frames and audio to it.
- **Human control.** Preview actions in Dry-run, learn in Guide, or choose Background or Drive. Press Esc twice to stop.

## Command line

`make app` (or `make brain-only` to skip the app) puts the `praxis` command in `.venv`. To install by hand instead:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"            # add ,voice for the microphone: ".[dev,voice]"
```

For the command line only, grant Screen Recording, Accessibility and Input Monitoring to the terminal you run it from (the Mac app needs them on Praxis itself), then check your setup. `doctor` shows the terminal's permissions and Praxis.app's own, which API keys it can see (names only, never values), the selected model and whether its key is available (here, and in the app), and which models answer, then lists what to fix in plain words, with the exact System Settings page to open:

```bash
praxis doctor
```

Dry run on your real screen. It prints the commands and the OS events they would cause, and injects nothing:

```bash
export OPENROUTER_API_KEY=...       # and OPENAI_API_KEY for the decision model
praxis run --dry-run --text "search for Jev in the browser" \
  --provider openrouter:anthropic/claude-haiku-5.5 --decider openai:gpt-6-luna
```

When the dry run looks right, go live. Praxis asks you to confirm first. Press **Esc twice** within one second to stop everything; touching the mouse or keyboard pauses the agent.

```bash
praxis run --live --text "search for Jev in the browser" \
  --provider openrouter:anthropic/claude-haiku-5.5 --decider openai:gpt-6-luna
```

Talk instead of typing:

```bash
praxis run --voice --provider gemini:gemini-3.1-flash-lite           # microphone
praxis run --voice-file hello.wav --provider gemini:gemini-3.1-flash-lite
praxis run --voice-file hola.wav --stt whisper-local --stt-language es   # voice stays on this Mac (below)
praxis replay runs/                                                  # timing table of the last run
```

### Voice that stays on your Mac

`--stt whisper-local` (in the app: Settings > Voice > "Voice stays on this Mac") turns speech into text on a Whisper server on this Mac. Praxis sends the audio only to a literal loopback address (127.0.0.1 or ::1), never follows a redirect, ignores proxy settings for this call and sends no key. Live mode is refused while it is on, because Live streams the microphone to its model. The text of your request still goes to the model you picked. No model is bundled; install the server once (tested with whisper.cpp v1.9.5, commit `d1be6fde11ac6e0407606b4e42fe72d34add8037`):

```bash
git clone --depth 1 --branch v1.9.5 https://github.com/ggml-org/whisper.cpp
cmake -S whisper.cpp -B whisper.cpp/build -DCMAKE_BUILD_TYPE=Release -DWHISPER_BUILD_SERVER=ON -DWHISPER_SDL2=OFF -DWHISPER_CURL=OFF
cmake --build whisper.cpp/build -j 8 --target whisper-server
curl -L --fail -o whisper.cpp/models/ggml-base.bin \
  https://huggingface.co/ggerganov/whisper.cpp/resolve/5359861c739e955e79d9a303bcbc70fb988958b1/ggml-base.bin
shasum -a 256 whisper.cpp/models/ggml-base.bin   # 60ed5bc3dd14eea856493d334349b405782ddcaf0028d4b5df4088345fba2efe
whisper.cpp/build/bin/whisper-server --host 127.0.0.1 --port 8178 \
  --inference-path /v1/audio/transcriptions -l auto -m whisper.cpp/models/ggml-base.bin
praxis doctor --stt whisper-local --stt-language es   # does the local server answer?
```

Use a multilingual model (not `.en`) for other languages, and `-l auto` (the server's own default is English). Another port: `PRAXIS_WHISPER_LOCAL_BASE_URL=http://127.0.0.1:PORT/v1`. `--stt-language` takes an ISO 639-1 code (`es`, `fr`, `de`, `pt-BR`, `ar`, `hi`, `zh`, `ja`, `ko`, `ru` ...).

Per-app notes are instructions the model follows in one app only. They are sent with a request only while that app is the target app or in front, never for other apps, and they never turn confirmations off. Up to 10 apps, 5 notes each; stored in `~/.praxis/app-notes.json`. In the app: Settings > Privacy > Notes for one app, which lists the apps that are running under the names your Mac gives them (so on a French Mac, Mail is Courrier). Set `app_notes = false` in the config to never send them:

```bash
praxis notes add Mail "Sign emails with 'Best, Sam'"
praxis notes                                                         # list them
praxis notes remove Mail                                             # or: praxis notes clear
```

## Live mode (preview)

Live mode keeps one realtime multimodal model connected: it hears you continuously, sees the screen as it changes (about one frame per second while you talk, fewer when idle) and acts through tool calls while you are still speaking. It is separate from the `--live` flag, which only turns off dry-run.

- **Tools.** `act` runs command lines, `find` resolves a described target from the target app's accessibility tree first and falls back to a grounding model, `check` asks the decision model whether something is done, `say` shows text in the speech bubble, and `task` hands longer multi-step work to the regular planner.
- **Same safety.** Every action goes through the same gate as the rest of Praxis: confirmation for sends, deletes, payments and credentials, the Dry-run, Background and Drive modes, and Esc twice. Raw coordinates are only accepted near something `find` returned.
- **Privacy.** Live streams your voice and the whole screen to the Live model while it is on. In Private mode only the app you pick is captured and read: accessibility lookups read that app only and anything outside its windows is masked out of the frames. Password field values are never read in either mode.
- **Providers.** `live_provider` in `praxis.toml`: `gemini-live:<model>` (default) or `openai-realtime:<model>`. `qwen:<model>` (Qwen Omni realtime) is experimental and untested: the CLI can use it, the app never offers it. `fake:fixture` runs offline for tests.

Turn it on with **Live** in the app's popover, or headless with `app/build/praxis-client connect --target-app FixtureApp --mode background --live`. The headless client sends no microphone audio: Live sees the screen but does not hear you, so it is for tests and benchmarks, and its optional overlay never shows Listening. To talk to Live, use the app. `praxis bench live` compares Live mode with the planner loop on `FixtureApp`. It reports the runs, success rate, and median and p95 latencies. For the first action it also splits the time into capture to model response, model response to input posted, and posted to result back. Add `--clients headless,overlay` to run the same requests with the companion overlay the app shows. Every run, failures included, goes to `results.json`.

Live mode is a preview. Results with real models are still being measured, and the OpenAI Realtime backend has not been run against the live API yet.

## The macOS app

![Praxis Vision sharing a single app](assets/praxis-vision.png)

Praxis for Mac is a menu-bar app in `app/` (Swift, macOS 14 or later). It captures the screen, streams it with your voice to the Praxis brain, and runs the brain's commands. Build it with the Command Line Tools; Xcode is not needed.

```bash
make app                             # .venv brain + app/build/Praxis.app, stable local signature
make app-debug                       # same with a faster debug build
```

By default, `make app` creates a stable self-signed identity in a local keychain. This helps retain macOS permissions across builds. Use `make app-adhoc` for a disposable build. Rebuilding that way can require granting permissions again. Neither option produces a notarized release.

When nothing answers at the brain URL (`ws://127.0.0.1:8765/v1/session` by default), the app starts the brain from this folder's `.venv` (or with `uv run`) using the model you picked, and stops it when you quit. The key you paste in onboarding or Settings is stored in your login Keychain and handed only to that brain process, as its environment: never over the network, never to files or logs. Saving a key or picking another model restarts that brain, so a pasted key works right away. If something is missing, the popover says what to run. The brain's log is `~/Library/Logs/Praxis/brain.log`.

To run the brain yourself (another port, a remote machine, your own keys from the environment), start it first and the app uses it as is, or turn off "Start the brain automatically" in Settings. Keys saved in the app are not sent to a brain you started; export them before `praxis serve`:

```bash
praxis serve --provider openrouter:anthropic/claude-haiku-5.5 --decider openai:gpt-6-luna
```

**Talk: hold ⌃Space** (Control and Space) from any app, and let go when you are done. The default is ⌃⇧Space (Control+Shift+Space) on a Mac with more than one keyboard layout, because macOS switches the input source on ⌃Space there. Or type in the popover. The shortcut is shown on the last onboarding screen, under the popover's ask field and in Settings > Shortcuts. Before you have a model key, try an instant command such as "scroll down" from the onboarding dry run.

If short push-to-talk clips are transcribed in the wrong language, add an ISO 639-1 language code (such as `fr` for French or `zh` for Chinese) at the top level of the brain's `~/.config/praxis/config.toml`:

```toml
stt_language = "fr"
```

Restart the brain for the change to take effect (quit and reopen the app if it starts the brain for you). For a brain you start yourself, you can also set `PRAXIS_STT_LANGUAGE=fr`. The code goes to speech-to-text (OpenAI, Groq, a compatible server, whisper-local or Gemini) and tells the planner how to read you; Live mode detects the language itself. Leave it unset or empty to keep automatic language detection.

The on-device Canary model uses this setting for English (`en`), French (`fr`), German (`de`) and Spanish (`es`). With `auto` or another language, Canary keeps its usual language preference. On-device Parakeet and Whisper still detect the language themselves.

**Permissions.** Onboarding walks you through each one and opens the right System Settings page.

| Permission | Why |
|---|---|
| Screen Recording | frames for the model |
| Accessibility | pressing buttons, focusing fields and inserting text; posting input; noticing when you touch the mouse or keyboard |
| Microphone | push to talk, open only while the talk shortcut (⌃Space by default) is held |
| Input Monitoring | only if macOS refuses the listen-only input tap without it |

If screen capture cannot start, the overlay says why. Check Screen Recording for Praxis under System Settings > Privacy & Security; after granting it, quit and reopen Praxis, since macOS applies the permission only to a new launch. In Private mode, select an app and keep its window visible on the current desktop, then reconnect. Private mode never falls back to sharing your whole display.

**Four modes.** Pick one in the popover.

| Mode | What it does | Your pointer | When you touch the mouse or keyboard |
|---|---|---|---|
| Dry-run (app default) | Plans the input and shows the companion at the target. Posts nothing. | untouched | the current command stops |
| Background | Acts in the app it is working on through Accessibility (press, focus, insert text), else sends input to that app only. Another app can stay in front. | never moves | nothing: keep working in other apps |
| Drive | Uses the real mouse and keyboard, like a person. Needs "Allow Drive mode" in Settings. | moves | you take over: the command stops and held keys and buttons are released |
| Guide | Answers "how do I...?" out loud, then flies the companion to the right spot with a label and can circle, highlight or draw an arrow. Never clicks or types: the app refuses every acting command in this mode. | never moves | nothing: you are meant to follow along |

In Drive and Dry-run, moving the mouse or typing can interrupt a request while the model is still planning. Use the confirmation prompt normally when Praxis asks for approval.

In every mode, **Esc twice** within one second stops everything. Actions that need your confirmation show a countdown pill with Cancel and Now:

The companion shows what Praxis is doing at a glance:

In Background mode, Praxis checks that Cmd+A selected the entire text field before replacing its contents.

Background mode is tested end to end against `FixtureApp`, a small test app in the package: Praxis typed into its search field and pressed Search, the result label read back "Results for Jev" through Accessibility, and the frontmost app stayed the same.

For scripts and CI there is a headless client with the same stack and no UI:

```bash
app/build/praxis-client doctor           # permissions, displays, keyboard layout
app/build/praxis-client connect --brain ws://127.0.0.1:8765 --mode background --target-app FixtureApp
```

Swift tests run offline (no capture, no microphone, no posted input; one test starts the brain from `.venv` on a free local port when it exists):

```bash
cd app && ./scripts/test.sh                # use this rather than plain `swift test` with only the Command Line Tools
```

## Praxis Connect · MCP

`praxis mcp` serves MCP over stdio. For HTTP, set `PRAXIS_MCP_TOKEN` to a random secret generated with `openssl rand -hex 32`, start `praxis mcp --http 127.0.0.1:8766`, and send `Authorization: Bearer <token>` on every request to `http://127.0.0.1:8766/mcp`. Put your provider keys in the environment the server starts in. If a client cannot find `praxis`, use the full path from `command -v praxis`.

Claude Code:

```bash
claude mcp add praxis -- praxis mcp
```

Codex (`~/.codex/config.toml`):

```toml
[mcp_servers.praxis]
command = "praxis"
args = ["mcp"]
```

Cursor (`.cursor/mcp.json`):

```json
{ "mcpServers": { "praxis": { "command": "praxis", "args": ["mcp"] } } }
```

Tools:

| Tool | What it does |
|---|---|
| `praxis_observe` | Latest screen frame plus label, mode and tasks |
| `praxis_run_task` | Start a task (`text`, `mode`, optional `provider` and `decider`); returns a task id |
| `praxis_task_status`, `praxis_tasks` | Follow one task or list them |
| `praxis_act` | Send command lines, validated and passed through the safety gate |
| `praxis_decide` | Ask the decision model typed questions about the current frame |
| `praxis_point` | Hand one mouse step (`Click the "Apply" button`) to the optional pointer lane |
| `praxis_stop` | Stop the planner and cancel pending commands |
| [`praxis_pathway`](docs/learning-studio.md) | Suggest a practice case from an optional local notebook without screen access or model calls. Requires the current native engine |
| [`praxis_review`](docs/rust-runtime.md) | Preview proposed steps offline and identify where to pause for the user. Requires `make native` |
| `praxis_set_mode` | Switch between `dry-run`, `background`, `drive` and `guide` while idle |

Run `praxis serve` with the app connected and the MCP server drives the app through the same brain. With no app connected, it captures the screen itself and runs in dry-run only.

## Praxis Profiles (preview)

A Praxis Profile customises Praxis for a domain or an organisation: knowledge packs, capabilities, extra confirmations, preferred models, capture rules and evaluation suites, in one signed, versioned file. Profiles are deny-by-default and can never remove the safety floor (sending, deleting, paying, credentials, quitting apps, closing windows).

```bash
praxis profile validate profiles/reference/research-assistant.praxis.toml   # schema + safety floor
praxis profile show profiles/personal/private-local.praxis.toml             # the effective policy
praxis profile keygen --out "$HOME/.praxis-publisher.key"                                   # Ed25519 publisher key
praxis profile sign my.praxis.toml --key "$HOME/.praxis-publisher.key" --key-id org.example/2026-12
```

Use `praxis run --profile FILE` to enforce session mode, provider restrictions and consequence rules in a CLI session. Set `--trusted-key ID=BASE64` to require a particular signer. Capture restrictions remain planned. Format and rules: [docs/profiles/PRAXIS-PROFILES.md](docs/profiles/PRAXIS-PROFILES.md).
Desktop and MCP sessions do not automatically load these policies.

## Use any model

| Provider string | Uses |
|---|---|
| `hermon:qwen3:0.6b` | Local text proposals with the [pinned harness](integrations/hermon-engine/LOCAL.md). No images, tools or speech. |
| `openai:<model>` | OpenAI Responses API, streamed |
| `openai-realtime:<model>` | OpenAI Realtime over WebSocket |
| `anthropic:<model>` | Anthropic Messages API, streamed |
| `gemini:<model>` | Google Gemini, streamed |
| `gemini-live:<model>` | Gemini Live API (audio and frames in) |
| `gemini-computer-use:<model>` | Gemini Computer Use, actions converted to commands |
| `openrouter:<model id>` | any model on OpenRouter, e.g. `openrouter:anthropic/claude-haiku-5.5` |
| `deepseek:<model>` | DeepSeek Chat Completions, streamed with thinking off, e.g. `deepseek:deepseek-flash` (`deepseek-v4-pro` cannot read images) |
| `ollama:<model>`, `lmstudio:<model>`, `vllm:<model>`, `openai-compatible:<model>` | local or self-hosted servers |
| `chatgpt:` or `chatgpt:<model>` | your ChatGPT plan, no API key: runs the Codex CLI you installed and signed in with (`codex login`), locked down (no shell, apps, web search or MCP servers, read-only, ephemeral) to one tool that returns command lines. In the app: Settings > Models > Use my ChatGPT plan |

Decision models (`--decider`): `openai:gpt-6-luna` (OpenAI Decisions API), `structured:<provider string>` (JSON answers from any provider above), `jev` (TypeSafe), `jev:openrouter:typesafe/jev-1.14` (Jev through OpenRouter's Decisions API, same OpenRouter key as the planner), `nemotron` (NVIDIA Nemotron 3.5 Decision 8B on your own vLLM or SGLang server, no key, text only: frames are not sent, the safety gate keeps its offline check as a floor, a malformed or empty reply asks instead of running, and Live mode's `check` tool and MCP `decide` do not work; `PRAXIS_NEMOTRON_BASE_URL`, default `http://127.0.0.1:8000/v1`), `local` (offline heuristics, used when no key is set).

With `run --voice`, Praxis keeps listening if speech-to-text fails or the decision model cannot tell whether you were addressing it. While waiting for the first request, it reports each kind of failure once and points you to `--stt` or `--decider`.

With `run --voice-file`, the decision model checks whether you were addressing Praxis. If the model gives no answer, Praxis skips that utterance and keeps listening. When the file ends without an accepted request, the command exits with code 3 if transcription or a decision failed, or code 1 for silence or background speech alone.

Speech-to-text (`--stt`) for push to talk: `openai:gpt-4o-mini-transcribe` by default, `deepseek:asr`, `gemini:<model>`, or on this computer, with no key (table below). `praxis serve` and the app use `deepseek:asr` by themselves when DeepSeek is the model and no OpenAI key is set.

| Model | Download | Notes |
|---|---|---|
| `parakeet:v3` | 670 MB | recommended, 25 European languages |
| `canary:180m-flash` | 580 MB | English, French, German or Spanish, selected with `stt_language` or your system preference |
| `whisper:small` | 250 MB | 99 languages, weaker on single words |
| `whisper:turbo` | 1.1 GB | 99 languages, slow on Intel Macs |

In the app, download and pick one in Settings > Voice. From the command line: `praxis speech-model install parakeet:v3`, then `praxis serve --stt parakeet:v3`. The speech engine (ONNX Runtime, about 121 MB) comes with Praxis.dmg; a source install adds it when its Python is 3.12 or 3.13 (`make app`, or `pip install -e '.[local-stt]'`). Nothing installs Python packages later: Settings > Voice only downloads the model. While a model here is in use, your voice stays on this Mac and Live mode stays off. Files come from Hugging Face, pinned to a revision and checked by SHA-256; a copy already downloaded by Handy is reused. After that, transcription is offline. Parakeet and Canary are by NVIDIA (CC BY 4.0), Whisper by OpenAI; the ONNX files are by istupakov and onnx-community.

To remove a downloaded model, run `praxis speech-model remove <model>`, for example `praxis speech-model remove parakeet:v3`. If Windows says a file is in use, close the program using the model and retry. The command prints `missing` once the model folder is gone.

Keys are read from environment variables (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, `OPENROUTER_API_KEY`, `DEEPSEEK_API_KEY`, ...) at call time and never written to disk. Use another variable name with `--key-env anthropic=MY_CLAUDE_KEY`. See `.env.example`.

Pointer lane (optional): with `PRAXIS_POINTER=dexter` and `PRAXIS_DEXTER_URL=ws://host:port/ws` pointing at a running Dexter-1 server, the planner can write `point "Click the \"Apply\" button"` and a small pointer model finds the target. The clicks, scrolls and drags it returns go through the same safety gate and modes. It only sees frames of the one app the client targets. On an M1 Pro (MLX) a step takes about 0.95 s; a 4090-class GPU is built for about 0.13 s. `praxis doctor` checks the connection. The instruction text and the app's frames go to that server: for a remote one use `wss://` or an SSH tunnel and set `DEXTER_SERVER_KEY` (server) and `PRAXIS_DEXTER_KEY` (Praxis); `ws://` to another host is refused unless `PRAXIS_DEXTER_ALLOW_CLEARTEXT=1`.

## Command grammar

```
move X Y            click X Y [left|right|middle] [xN]     double X Y
drag X1 Y1 X2 Y2    scroll X Y DX DY                        type "text"
press KEY[+KEY]     hold KEY | release KEY                  wait MS
hold mouse [left|right|middle] | release mouse
inspect X Y W H     say "short spoken reply"                done "summary"
task add "..." | task activate ID | task done ID | note "..."
point "Click the \"Apply\" button"   (pointer lane, when configured)
press #N            type #N "text"      focus #N             (accessibility element N)
open "Safari"       open "Downloads"                        (open an app or a folder)
open "https://example.com"   open "mailto:hello@example.com"  (Mac app, web page or mail draft)
point X Y ["label"] | point #N ["label"]                     (Guide mode: show, never act)
circle X Y R        arrow X1 Y1 X2 Y2   highlight X Y W H    clear   (ink on the overlay)
```

**Instant commands.** These requests skip the model: the brain matches them first and sends the lines above through the same safety gate and mode.

| Say or type | Runs |
|---|---|
| scroll up / down [N], scroll down a bit | `scroll` at the pointer (push to talk) or the screen centre |
| next tab, previous tab | `press control+tab`, `press control+shift+tab` |
| zoom in, zoom out | `press cmd+=`, `press cmd+-` |
| press cmd+t, press return | `press ...` |
| click, double click, right click | at the pointer when you release the talk shortcut (⌃Space by default) |
| type hello, type "see you at 5, ok" | `type "..."` (quote text that reads like a task) |
| open Safari, open the Downloads folder | `open "..."`: Background opens without taking focus, Drive brings it forward, Dry-run only checks the name |
| open example.com, open github.com/trending | The Mac app adds `https://` to a bare domain with a real top-level domain and opens it in the default browser. One spoken full stop is dropped ("Open Amazon.com."); an app name such as "Open Notes." still opens the app. Private mode requires the shared browser. |
| open mailto:hello@example.com?subject=Hello%20there | Start a draft in the default mail app. Only `subject` and `body` are supported. Private mode refuses mail drafts. |
| again, a little more | repeats the last scroll (or half of it) within 15 seconds |

On macOS, `open` can use an app's localized display name even when the Mac uses a different language. After trying filenames and running apps, Praxis checks names and bundle identifiers in the usual Applications folders. A translated name never wins over another app's filename, bundle identifier or Info.plist name. If several installed apps match at the same level, nothing opens: use the exact filename or the bundle identifier. In Private mode, `open` still opens only the shared app, whichever of its names you use.

Coordinates are screenshot pixels; the executor maps them to screen points. When the app limits itself to one target app, each turn also lists that app's accessibility elements as `#N`, and the model can act on an element by its number instead of guessing pixels. The app checks the element again right before acting and refuses if it changed.

For models that use a 0–1000 grid, Guide scales each point of a pen or marker stroke to the screenshot. It clips the bounds of boxes, highlights, ellipses and eraser marks to the frame. If both ends of a line or arrow land on one pixel, Guide rejects it.

## What leaves your computer

While Praxis runs, it streams your screen to the model you pick, like other screen agents. The first time, one screen says so before any frame is sent: "Praxis sends your screen, your voice and the text of the app you are using to <provider>, while it is running." You accept it once. While it is connected, the menu bar shows what goes where: "Screen → OpenAI" while it works for you, "Shared with OpenAI when you ask" while idle, and "OpenRouter (Google model)" when a router passes your request on.

The Windows and Linux previews do the same in the terminal. A run with `--text` prints the hosted services the brain reports and waits for Enter before the first frame; `--yes` accepts on the command line. The answer is kept in `~/.praxis/client-consent.json`, and a run that names a service you have not accepted asks again. A run without `--text` only checks the connection and sends no frame. `--fake` sends a test image, never your screen, and does not ask.

| What | Whole screen (default) | Private mode (one app) |
|---|---|---|
| Screen frames | Every window on the display you use | That app's windows only, the rest black |
| Voice | While you hold the talk shortcut (⌃Space by default), or always while Live is on | Same |
| Accessibility text | The app being acted on; never password fields | That app only; never password fields |

| Who gets it | What | How often |
|---|---|---|
| Your model (OpenRouter, OpenAI, Anthropic, Google, DeepSeek) | Newest frame, task, accessibility text, your notes for the app in use | Once per planning turn |
| Live model (Google by default, or OpenAI) | Voice and screen | While Live is on: about 1 frame a second while you talk |
| DeepSeek, if it is your model, no OpenAI key is saved and no speech model on this Mac is selected | Push-to-talk audio | Per push to talk |
| OpenAI, if its key is saved | Push-to-talk audio, unless a speech model on this Mac is selected; the action and frame for the safety check | Per push to talk; per click or typed text |

A local model keeps it all on your Mac. Settings > Privacy switches between the whole screen and Private mode.

## Safety

Praxis acts for you and stays out of your way, and you can always stop it:

- **Dry-run on first use.** Choose Guide for a hint, Background to act inside the app or Drive to use the pointer after consent.
- **Mandatory safety prompts.** Sending, deleting, purchases, payments, credentials, quitting and closing require confirmation when identified. Unattended clients decline prompts. Neither `--no-confirm` nor an old app preference can approve them.
- **Esc twice stops everything.** Press it twice within one second; held keys are released. `--live` refuses to start if it cannot listen for this.
- **Your input wins.** In the CLI and in the app's Drive and Dry-run modes, moving the mouse or typing stops the agent. In Background mode you keep working in other apps while it acts, and Esc twice still stops it. With a gamepad, head pointer or other assistive pointer, set Settings > Safety > Pointer tolerance to Assistive: pointer drift no longer counts as taking over, while a deliberate move, a click or a key still does.
- **Passwords stay out.** Password and secure field values are never read or sent.
- **No telemetry.** Timing logs stay on your machine under `runs/`. Frames go only to the model providers you choose; use a local model if that is not acceptable.
- **MCP stays local.** HTTP binds to `127.0.0.1` and requires a bearer token. Anyone with the token can use the same brain and see screen images. Share it only with trusted clients.

Report vulnerabilities privately; see [SECURITY.md](SECURITY.md).

## FAQ

**Do I need an API key?** Not to try it: the Demo model is scripted and runs offline, and a local model through Ollama needs no key. For real work, one OpenRouter key gives you most models; OpenAI, Anthropic and Gemini keys work directly.

**Where do my keys go?** The app keeps them in your login Keychain and passes the ones the brain needs (your model's key, the Live model's key, and OpenAI's for voice) to the brain it starts, as environment variables of that one process. A brain you start yourself, and the command line, read your environment instead. Keys are never written to files or logs, and provider errors that echo a key back are scrubbed before they are shown or logged.

**My Ollama-compatible endpoint requires a Bearer key.** Set `OLLAMA_API_KEY` in the environment of the process that starts the brain, and the gateway's URL in the brain's config (`~/.config/praxis/config.toml`):

```toml
[base_urls]
ollama = "http://127.0.0.1:12345/v1"
```

Replace the example URL with your gateway URL; for a gateway on another host, use HTTPS. The key goes only to that address, and `openai-compatible:<model>` keeps its own `OPENAI_COMPATIBLE_API_KEY`. To read the key from another variable, name it under `[keys]`, for example `ollama = "OPENAI_COMPATIBLE_API_KEY"`. The brain Praxis.app starts gets only the keys saved in the app, which has no Ollama key field yet: use a brain you start yourself and turn off "Start the brain automatically" in Settings > Brain.

**What leaves my Mac?** Your whole screen while Praxis runs (or one app's windows in Private mode), your voice while you hold the talk shortcut (⌃Space by default) or while Live is on, and the text of the app you are using, sent to the providers you picked. See [What leaves your computer](#what-leaves-your-computer). There is no telemetry. Pick a local model if nothing should leave the machine.

**Will it take over my mouse?** Only in Drive mode, which you have to allow in Settings. Dry-run posts nothing, and Background acts in your apps while your pointer stays put. Esc twice stops everything in every mode.

**What does `network (cache write failed)` mean in `praxis models`?** The list is fresh, but Praxis could not save it for offline use. Check that the `catalog` folder under your configured `data_dir` is writable, then retry with `--refresh`.

**Do I need Xcode?** No. The Command Line Tools build and test everything.

**The app says it cannot find its brain.** Run `make app` in the Praxis folder (it records where the brain lives), then click Retry. `make doctor` explains anything else that is missing.

**Windows or Linux?** Both clients are previews. Follow the [client build instructions](clients/README.md).

<a id="intel-mac"></a>**Intel Mac?** Not supported, and not tested; Praxis says so plainly instead of failing. `Praxis-macOS.dmg` is built for Apple silicon only. A source install (`make app`) stops at the `cryptography` package: since version 49 it ships no ready-made wheel for Intel Macs, so pip builds it, which needs a Rust toolchain and OpenSSL 3 (macOS only has LibreSSL). Praxis does not pin an older `cryptography` because those versions have known security advisories. To try anyway, at your own risk: install Rust with [rustup](https://rustup.rs) and OpenSSL 3 (for example Homebrew's `openssl@3` formula), then run `export OPENSSL_DIR="$(brew --prefix openssl@3)"` and `make app` (the [cryptography install docs](https://cryptography.io/en/latest/installation/#building-cryptography-on-macos) have the details). Other parts may still not work on an Intel Mac.

## Project guide

[Vision](VISION.md) · [Product strategy](PRODUCT-STRATEGY.md) · [Design system](DESIGN-SYSTEM.md) · [Security architecture](SECURITY-ARCHITECTURE.md) · [MCP integration](MCP-INTEGRATION.md) · [Historical benchmarks](BENCHMARKS.md)

For upstream experiments see the [operation contract](docs/architecture/GLA-016.md) and [mission guide](integrations/maple-runtime/MISSIONS.md).

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md) and [AGENTS.md](AGENTS.md). Use offline fixtures and synthetic data. Report sensitive issues privately through [SECURITY.md](SECURITY.md).

## License and lineage

[MapleAI Glide](https://github.com/mapleaiorg/glide) is the direct upstream of Praxis. See the [maintenance guide](docs/upstream-sync.md) for the fetch and review process.

LFNU Praxis is an MIT fork of [MapleAI Glide](https://github.com/mapleaiorg/glide), descended from [Freefall](https://github.com/walidboulanouar/freefall). The original commits, copyright notices and [license](LICENSE) are preserved. See [NOTICE](NOTICE.md) for the component history and third-party dependencies.
