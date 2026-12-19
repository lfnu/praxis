const test = require("node:test");
const assert = require("node:assert/strict");
const {simulate} = require("../docs/lab.js");

test("the small-angle period approaches the linear solution", () => {
  assert.ok(Math.abs(simulate(0.1).period - 2 * Math.PI / Math.sqrt(9.81)) < 0.00001);
});

test("every selectable amplitude completes a full oscillation", () => {
  let previous = 0;
  for (let degrees = 5; degrees <= 75; degrees += 5) {
    const {samples, period} = simulate(degrees);
    assert.ok(period > previous && period < 3);
    assert.ok(Math.abs(samples.at(-1) - degrees) < 0.001);
    assert.ok(Math.abs(samples[Math.round(period * 500)] + degrees) < 0.001);
    previous = period;
  }
  assert.equal(Math.round(1000 * (simulate(40).period - simulate(5).period)), 62);
});
