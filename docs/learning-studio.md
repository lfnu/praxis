# LFNU Praxis · Solar Commons

**Local preview** · Build an energy plan for a campus study room. Explain a prediction, run the model, investigate one change and defend a design to another person. Use a synthetic example. The room, equipment and inputs are invented for practice.

![Solar Commons, showing the prediction worksheet and a suggested path from energy demand to solar design](solar-commons.png)

## Start a session

Choose the **standalone page** for offline use without a provider, account, server, screen capture or desktop input. Build with Rust, Node and the WebAssembly target.

```sh
rustup target add wasm32-unknown-unknown
make studio-html
open dist/Praxis-Studio.html
```

On other systems open the file in a modern browser with WebAssembly enabled. The file contains the renderer and the compiled Rust learning engine. Its content policy blocks network requests. On Mac, build with `PRAXIS_STUDIO=1 make app` to include the page under **Guide → Learn → Open Solar Commons in browser**. If screen sharing is active, stop sharing before opening private material.

For the **local service**, run the following from the repository root. Open the private URL printed in your terminal. Use the full URL again after reloading. Ctrl-C stops the server. Keep the URL private.

```sh
make native
.venv/bin/praxis studio
```

## Run a seminar

1. **Discover.** Ask what a watt measures. Choose a learning goal. Learners can take the suggested path or pick any concept. The goal changes the recommended prerequisites.
2. **Predict.** In the first reading room, record a whole-number prediction and explain the units. Declare any help. Test the prediction. An estimate of 240 matches the power of all the lights. The probe asks how time changes the units. This is a hypothesis for discussion.
3. **Experiment.** Move the slider one step. The room has 12 lights drawing 20 W each. Moving from five hours to six shifts demand from 1,200 Wh to 1,440 Wh. Ask what stayed constant. Record a reflection.
4. **Transfer.** Try the robotics lab with no hints. Explain what changes when the lighting schedule changes. If two unaided reports disagree about a match, compare both attempts with a teacher.
5. **Create.** Select Solar design. Propose a panel count, show why one fewer fails and test a shorter period of peak sunlight. Describe one limitation and a fallback. A peer can challenge the weather assumption.
6. **Review.** Open Evidence. Inspect the prediction, model, help, source and explanation. Challenge a disputed attempt with a reason, then retry. The original remains visible. Save the notebook before closing and use Open to resume.

## How to interpret a notebook

| Observation | Local recommendation | What still needs a person |
|---|---|---|
| No active attempt | Ask for a prediction | Elicit prior experience |
| Estimate differs | Try a smaller calculation or change one input | Check the proposed explanation |
| Match with help | Try a new setting without help | Discuss which support was useful |
| Two recent unaided reports disagree | Compare both attempts | Resolve the conflict |
| One unaided match | Try transfer | Listen for reasoning in a different case |
| Two recent unaided matches with different inputs | Try another concept or create a brief | Verify authorship, reasoning, tradeoffs and limitations |

**Human review rubric.** Ask for a quantity with units, a causal explanation, a controlled comparison and an independent defense in a changed situation. Mark each as observed, needs evidence or disputed in a conversation. No letter grade or mastery claim is produced. Self-reported help is unverified. The model assumes constant loads, ideal peak hours, fixed retained energy, sufficient storage and no reserve. Use it only as a classroom exercise.

**Save and resume.** A session lives in one tab. Save notebook downloads a plaintext JSON draft of recorded events. Unsubmitted form entries and model replies are excluded. Save before navigating away. Keep files in approved private storage and delete unwanted copies, including downloads. Different copies can diverge. Praxis does not merge them. No institutional record, telemetry, account sync or background retention is provided.

## Optional coaching

In the service version only, choose an installed model explicitly. Replace MODEL with its actual name.

```sh
.venv/bin/praxis studio --mentor ollama:MODEL
```

The service also accepts `lmstudio:MODEL` and `vllm:MODEL`. Choose **Give me a hint**, then a tutor hint, Socratic question or research challenge. Ask for a suggestion to initiate a model call. Every course hint counts as support, even if an edited draft says solo. A consultation records the requested role and case. It cannot certify delivery or authorship. If the model fails the course hint remains available.

The local service receives the draft on each request. On an explicit mentor request, it sends only the teaching prompt, synthetic case, source label, model assumptions and current practice state to the selected loopback server. The fixed ports are 11434, 1234 and 8000 respectively. No provider key, screen image, notebook text, campus identifier or tool is supplied. Verify the local server's own logging and forwarding policy before use. Suggestions can be wrong and are displayed as text. No automatic switch to another provider occurs.

For **Praxis Desktop**, open Coach me in Guide to see a suggested prompt. Review the provider and shared screen first. Paste the prompt into Guide and edit it. Desktop uses its usual provider settings, which can include hosted services. Report any help in Studio. The [fixed teaching instructions](../src/praxis/learning.py) are separate from learner text.

## Engineering decision and reproduction

One [Rust implementation](../clients/brain/learning/src/lib.rs) replays the [versioned request](../protocol/praxis-learning.v1.schema.json) for native and browser consumers. Each event carries the previous revision. The engine checks ordering, references, allowed concepts, case numbers and bounds. The cap is 128 events with 600 characters per note and 512 KiB per request. A notebook stores statements. Predictions are compared with recomputed cases. Every inference includes the method, basis IDs and uncertainty. Source labels identify [local course rules](../clients/brain/learning/src/course.rs), not external publications. A case, rubric or rule change requires a new schema version.

The coordinator walks the prerequisite graph toward the learner's selected goal. Demand and solar yield are independent. Storage requires solar yield. Balance combines storage and demand. Design requires balance. Only the latest two active observations per concept drive progression. A challenge removes the attempt from that calculation. Derived state is recalculated after every change. A learner may explore out of order.

```sh
make test-studio
.venv/bin/praxis studio --replay < praxis-solar-r5.json
```

The second command uses a saved example. It returns a next case without learner prose. [Praxis Connect](../MCP-INTEGRATION.md) exposes the same suggestion to trusted agents. The [ATHENA SDK](../ATHENA-INTEGRATION.md) keeps signed campus state and unsigned practice separate.

**Planned.** Faculty review queues, course publishing, permission-aware institutional retrieval, multilingual equivalence checks, long-term learning studies, authenticated synchronization and consequential decisions remain outside this preview. To evaluate educational impact, compare delayed independent explanations on unseen tasks with and without hints, using blinded human review and recording disagreements. Software test counts do not measure learning.
