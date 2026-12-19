"use strict";
// Velocity Verlet. Symmetry gives the period from the first zero crossing.
function simulate(degrees) {
  const dt = 0.001;
  let theta = degrees * Math.PI / 180;
  let velocity = 0;
  const samples = [degrees];
  let period;
  for (let i = 1; i <= 3000; i++) {
    const before = theta;
    velocity -= dt * 9.81 * Math.sin(theta) / 2;
    theta += dt * velocity;
    velocity -= dt * 9.81 * Math.sin(theta) / 2;
    if (before > 0 && theta <= 0 && !period) {
      period = 4 * dt * (i - 1 + before / (before - theta));
    }
    samples.push(theta * 180 / Math.PI);
    if (period && i * dt >= period) break;
  }
  return {period, samples};
}

function mountLab() {
  const el = id => document.getElementById(id);
  const angle = el("angle");
  const trials = [];
  const position = degrees => el("arm").setAttribute("transform", "rotate(" + -degrees + " 200 22)");
  angle.oninput = () => {
    const degrees = Number(angle.value);
    const radians = degrees * Math.PI / 180;
    const x = 154 * Math.sin(radians);
    const y = 22 + 154 * Math.cos(radians);
    el("value").value = degrees + "°";
    position(degrees);
    el("arc").setAttribute("d", "M" + (200-x) + " " + y + " A154 154 0 0 0 " + (200+x) + " " + y);
  };
  angle.oninput();
  el("trial").onclick = () => {
    const degrees = Number(angle.value);
    const {period, samples} = simulate(degrees);
    const previous = trials.at(-1);
    const start = performance.now();
    angle.disabled = el("trial").disabled = true;
    el("result").textContent = "Timing one full oscillation…";
    function tick(now) {
      const elapsed = Math.max(0, Math.floor(now - start));
      if (elapsed < samples.length) {
        position(samples[elapsed]);
        requestAnimationFrame(tick);
        return;
      }
      position(degrees);
      const entry = degrees + "° · " + period.toFixed(3) + " s";
      const item = document.createElement("li");
      item.textContent = entry;
      el("record").append(item);
      const delta = previous ? Math.round(1000 * (period - previous.periodSeconds)) : 0;
      el("result").textContent = entry + (previous
        ? " · " + (delta > 0 ? "+" : "") + delta + " ms vs " + previous.angleDegrees + "°."
        : " · Change the angle and repeat.");
      trials.push({angleDegrees: degrees, periodSeconds: period});
      angle.disabled = el("trial").disabled = el("export").disabled = false;
    }
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) tick(start + samples.length);
    else requestAnimationFrame(tick);
  };
  el("export").onclick = () => {
    const data = {schema: "lfnu.praxis.pendulum.v1", status: "local-draft",
      method: "velocity-verlet", stepSeconds: 0.001, gravity: 9.81, lengthMetres: 1, trials};
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], {type: "application/json"}));
    link.download = "praxis-pendulum.json";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  };
}
if (typeof document !== "undefined") mountLab();
if (typeof module !== "undefined") module.exports = {simulate};
