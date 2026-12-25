# Maintaining the Praxis fork

[MapleAI Glide](https://github.com/mapleaiorg/glide) is the direct upstream of [LFNU Praxis](https://github.com/lfnu/praxis). The shared history begins before the [original fork point](../NOTICE.md). GitHub records the parent relationship. Git remotes belong to each local clone.

## Configure a fresh clone

Keep `origin` pointed at `lfnu/praxis`. Run the add command only if the upstream remote is missing.

```sh
git remote -v
git remote add upstream https://github.com/mapleaiorg/glide.git
git remote set-url --push upstream DISABLED
git config remote.pushDefault origin
git fetch upstream main
git log --oneline HEAD..upstream/main
```

## Review each sync

1. Start on a clean branch from Praxis main. Inspect upstream changes to providers, capture, approvals, stop behavior and protocol before integrating them.
2. Translate relevant changes across the Python, Swift and Rust names. Keep the Praxis bundle IDs, runtime directories, signing keys, profile schema, installer URLs and update feed. Preserve LFNU’s lab, ATHENA preview, university examples and visual identity.
3. Run `make test-brain test-clients test-protocol` and `make test-macos` on a Mac. For gate changes run `make test-gate-parity test-lines-parity`. Verify the local lab using `node --test tests/lab.test.cjs`. Review both parents and the resulting diff before updating `origin/main`.
4. Contribute shared fixes from a separate Glide checkout in Glide’s own namespace. Retain MIT notices and keep university data out of fixtures. Avoid replacing either project’s main branch with the other’s tree.

## Reviewed baseline

[Glide 012fd33](https://github.com/mapleaiorg/glide/commit/012fd33) is already included through Praxis merge `60fd4de`. This includes task mode reporting, managed execution checks, local Hermon routing and operation contracts. Solar Commons adds a separate Praxis learning contract. It does not route educational recommendations into the input executor.

[Glide b26039c](https://github.com/mapleaiorg/glide/commit/b26039c) adds the Rust runtime, stream retry protection, target matching and offline review. Praxis carries these changes under its own package, binary, environment and MCP names. Both products pin the same external Rust packages. See [plan review](rust-runtime.md) for a Guide exercise and run `make test-native` when updating either implementation.

[Glide 24354fc](https://github.com/mapleaiorg/glide/commit/24354fc) includes the shared Guide prompts, Dry-run fallback, launch checks across all three product names and installer validation. Praxis already carries those behaviors under its own identifiers. The integration retains the LFNU palette, book mark, university profiles, lab, product version, installer identities and release destinations.

To check for later changes, fetch upstream and run `git log --oneline HEAD..upstream/main`. Immediately after this sync the list should be empty.
