# Teaching with LFNU Praxis

[Build Praxis Desktop](../README.md#install) · [Privacy](../README.md#what-leaves-your-computer) · [Deployment](deployment.md) · [Brand kit](brand/BRAND.md) · [Rust plan review](rust-runtime.md)

## Solar Commons studio

[Teach an energy design seminar](learning-studio.md) with adaptive practice, a simulation, reflections and learner challenges. Save a local notebook. Review an unfamiliar case together before drawing conclusions about independence.

## A ten-minute experiment

**Question** — If you double a pendulum’s release angle, what happens to the time for one full swing?

Open [index.html](index.html) in a browser from a local checkout. Keep `lab.js` and `style.css` beside it. The simulation works offline with no model, screen sharing or sign-in.

| Time | Learner | Instructor |
|---|---|---|
| 0–2 min | Predict the periods at 20° and 40°. Write down one reason. | Ask which variables must stay fixed. |
| 2–5 min | Set each angle and run one swing. Record both periods with units. | Check that length, gravity and starting speed stay fixed. |
| 5–7 min | Compare the change in milliseconds with the prediction. | Ask what the simulation leaves out. |
| 7–10 min | Predict a third angle, test it, then save the data. | Ask for a revised explanation and one remaining uncertainty. |

The model keeps the length at one metre, starts at rest and ignores friction. The period increases slightly with release angle in this range. Doubling the angle does not double the period. The timer reports simulated time, so browser animation speed is irrelevant. The downloaded JSON stays with the learner. Reloading clears the in-page history.

## Add a coach on Mac

Choose a vision model in Praxis Desktop. Review the recipients first. In Private mode share only an app containing the practice lab, then select **Guide**. Try `/learn predict`, `/learn hint`, `/learn check` and `/learn reflect` with your own question. Each button fills the draft. Press Return to submit. The model can point and explain. You decide what to change and how to interpret it.

Dry-run and Guide can still send observations to configured providers. Keep student records and unrelated windows out of the shared app. Use **Esc twice within one second** to stop on Mac. Drive requires permission. Revoking it returns Drive to Dry-run. No action in this exercise submits coursework or awards a grade.

## For staff and developers

- [University profiles](../EDUCATIONAL-PROFILES.md) describe unsigned examples and the limits of CLI enforcement.
- [ATHENA](../ATHENA-INTEGRATION.md) covers the read-only snapshot preview and the boundary around academic records.
- [Security architecture](../SECURITY-ARCHITECTURE.md) and [deployment notes](deployment.md) cover local trials.
- [Praxis Connect](../MCP-INTEGRATION.md) and [upstream maintenance](upstream-sync.md) cover integration and review.
- [Design system](../DESIGN-SYSTEM.md) and [downloadable artwork](brand/BRAND.md) support teaching materials.
