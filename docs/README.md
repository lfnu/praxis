# MapleAI Glide field guide

[Build Glide](../README.md#install) · [Desktop controls](../README.md#the-macos-app) · [Privacy](../README.md#what-leaves-your-computer) · [Brand kit](brand/BRAND.md) · [Rust plan review](rust-runtime.md)

## First five minutes

**Try the local preview.** Open [index.html](index.html) in your browser. Choose Guide and select **Open only**. Two of three tasks remain. Switch to Dry-run to reset. The page runs from local files, with a sample list and no model or device permissions.

**Try the desktop app.** Build from source and run the practice scene with Demo. For actual guidance, choose a vision model, confirm the destination and share one app in Private mode. Use a disposable spreadsheet. Close unrelated windows in the same app.

| On Mac | Who acts | What to check |
|---|---|---|
| Dry-run | Nobody | Do the proposed steps refer to the right window? |
| Guide | You | Can you repeat the action unaided? |
| Background | Glide, inside the target app | Is the target still correct? |
| Drive | Glide, with the real mouse and keyboard | Have you enabled Drive and checked the stop control? |

New Mac preferences start in Dry-run. A saved selection persists. Revoking Drive consent returns Drive to Dry-run. Press **Esc twice within one second** to stop on Mac. Other platforms have [their own controls](../clients/README.md).

## Practice with Guide

Type a question in Guide or select **Predict**, **Hint**, **Check** or **Reflect** in the Mac popover. Each button prepares text you can edit or discard. Press Return to send. For example, try `/learn hint Where can I change the sort order?` in a sheet with synthetic data. Guide can highlight a control. You choose whether to use it. Other modes reject these commands.

## Operate and extend

| Need | Read |
|---|---|
| Pick speech, planner and decision services | [Provider settings](../README.md#use-any-model) |
| Understand data exposure and limits | [Security](../SECURITY.md) and [authority model](security/AUTHORITY-MODEL.md) |
| Add a restricted CLI profile | [Profile format](profiles/GLIDE-PROFILES.md) and [session checks](ecosystem/CONSEQUENCE-AUTHORITY.md) |
| Connect a local client | [MCP](../README.md#use-it-from-other-agents-mcp) and [protocol](../protocol/glide-protocol.v1.json) |
| Review a change | [Architecture](../ARCHITECTURE.md), [testing](../AGENTS.md) and [roadmap](ROADMAP.md) |

## Troubleshooting

- **The preview is static.** Keep `demo.js` beside `index.html` and allow local JavaScript.
- **The app cannot find the runtime.** Run `make app` in this checkout and open `app/build/Glide.app`. Check the brain URL in Settings if you run a separate service.
- **Guide gives scripted answers.** Demo follows a fixed script. Select a vision model and review the recipients before sharing.
- **A profile validates but capture is wider than expected.** CLI policy checks cover modes and named effects. Configure share scope separately. A profile alone cannot guarantee local processing.

## Keeping Glide independent

Glide is the direct upstream of [LFNU Praxis](https://github.com/lfnu/praxis). Shared changes should include focused tests and work without a university account. Keep Glide’s namespace, signing identity, profile format, update URLs and product art intact. Preserve the [MIT notices](../NOTICE.md) when adapting downstream contributions.
