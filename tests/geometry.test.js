const test = require("node:test");
const assert = require("node:assert/strict");
require("../web/geometry.js");
const G = globalThis.PVM;
test("sample interval, last frame and bounds", () => {
  const m = { stride: 2, frames: 4, fps: 8 };
  assert.deepEqual(
    [-0.1, 0, 0.24, 0.25, 0.76, 2].map((t) => G.frameAt(t, m)),
    [0, 0, 0, 2, 6, 6],
  );
});
test("skip gaps and movement entering a cropped interval", () => {
  function row(f, dx) {
    return [
      f,
      "0:1",
      1,
      1,
      3,
      4,
      0.5,
      "Unknown",
      null,
      null,
      1,
      dx,
      0.1,
      10,
      null,
      null,
      null,
      null,
      null,
    ];
  }
  const pts = [row(0, null), row(1, 1), row(5, 50), row(6, 1)],
    m = { stride: 1, fps: 10 };
  const a = G.stats(pts, m);
  assert.equal(a.gaps, 1);
  assert.equal(a.dist, 2);
  assert.equal(a.coverage, 4 / 7);
  assert.deepEqual(G.gaps(pts, m), [[0.2, 0.5]]);
  assert.equal(G.stats(pts.slice(2), m).dist, 1);
  assert.equal(G.stats(pts, m, true).dist, null);
});
test("hull, image ground point and closed histogram boundary", () => {
  assert.deepEqual(G.position([0, 1, 2, 1, 8, 10], false), [5, 10]);
  assert.equal(
    G.hull([
      [0, 0],
      [0, 1],
      [1, 0],
      [0.2, 0.2],
    ]).length,
    3,
  );
  assert.deepEqual(G.hist([0, 0.2, 0.5, 1], [0, 0.5, 1]), [2, 2]);
});
