# Learning Mode and Praxis Profiles

In the Mac command box select Guide. Pick a learning step, edit the draft and press Return. A connected client can also submit `/learn predict`, `/learn hint`, `/learn check` or `/learn reflect` followed by a question in Guide. The server rejects these requests in acting modes. Fixed teaching instructions never interpolate user text into the system prompt. Guide refuses clicks, typing and keystrokes even if the model proposes them.

The **Learn** menu also prepares Discover, Question, Research, Create and Transfer prompts. For example, try `/learn research What evidence would challenge this assumption?`. The [Solar Commons studio](docs/learning-studio.md) has its own local practice notebook. A Guide session does not read it automatically.

Use the [nine examples](profiles/university) to explore policy. Students predict and explain, teachers design demonstrations, researchers track variables, library users check rights, administrators preview exceptions, creators check attribution, developers test hypotheses, lab users work with simulations, and accessibility users request one control at a time.

Each template declares Dry-run and Guide only, denies named academic changes and grants no role. The CLI runner supports Dry-run and Drive, so only Dry-run is available with these templates. A profile greeting is descriptive metadata. Desktop coaching does not load a role or automatically enforce a course policy.

```sh
praxis profile validate profiles/university/*.praxis.toml
praxis profile show profiles/university/research.praxis.toml
praxis run --profile profiles/university/student.praxis.toml --dry-run --provider fake:demo --decider local --text "Preview the lab"
```

The last command may capture the screen. Run it on synthetic content. Examples are unsigned. For managed use, review and sign a copy offline and require `--trusted-key ID=BASE64` with a separately distributed public key. Without a pin, signature verification is optional. [Profile schema and signing](docs/profiles/PRAXIS-PROFILES.md) describe the contract. Managed installation, rollback, mandatory publisher trust, and runtime enforcement of declared capture and provider policies remain planned.
