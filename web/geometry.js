/* Coordinate and time math shared by all views; observations remain immutable. */
(function (global) {
  const G = {};
  G.frameAt = (seconds, m) =>
    Math.min(
      m.stride * (m.frames - 1),
      Math.max(0, Math.floor((seconds * m.fps + 1e-6) / m.stride) * m.stride),
    );
  G.group = (list, fn) => {
    const map = new Map();
    for (const p of list) {
      const k = fn(p);
      if (!map.has(k)) map.set(k, []);
      map.get(k).push(p);
    }
    return map;
  };
  G.mean = (a) => (a.length ? a.reduce((x, y) => x + y, 0) / a.length : null);
  G.median = (a) => {
    if (!a.length) return null;
    const s = [...a].sort((a, b) => a - b);
    return (s[(s.length - 1) >> 1] + s[s.length >> 1]) / 2;
  };
  G.position = (p, field) =>
    field ? (p[8] == null ? null : [p[8], p[9]]) : [(p[2] + p[4]) / 2, p[5]];
  G.stats = (pts, m, field = false) => {
    const d = field ? 15 : 11,
      ids = new Set(pts.map((p) => p[1])),
      idsBy = G.group(pts, (p) => p[1]);
    let dist = 0,
      seconds = 0,
      span = 0,
      gaps = 0,
      peak = null,
      cats = {};
    for (const track of idsBy.values()) {
      const valid = track.filter((p) => G.position(p, field));
      if (!valid.length) continue;
      span += (valid.at(-1)[0] - valid[0][0]) / m.stride + 1;
      for (let i = 1; i < valid.length; i++) {
        const p = valid[i],
          prev = valid[i - 1];
        if (p[0] - prev[0] !== m.stride) {
          gaps++;
          continue;
        }
        if (p[d] != null && p[d + 1] > 0) {
          dist += p[d];
          seconds += p[d + 1];
          peak = Math.max(peak ?? 0, p[d + 2] ?? 0);
          if (p[18]) cats[p[18]] = (cats[p[18]] || 0) + p[d + 1];
        }
      }
    }
    const valid = pts.filter((p) => G.position(p, field));
    return {
      n: valid.length,
      ids: ids.size,
      coverage: span ? valid.length / span : null,
      gaps,
      seconds,
      dist: seconds ? dist : null,
      speed: seconds ? dist / seconds : null,
      peak,
      cats,
      confidence: G.mean(valid.map((p) => p[6])),
      first: valid.length
        ? valid.reduce((v, p) => Math.min(v, p[0]), Infinity) / m.fps
        : null,
      last: valid.length
        ? valid.reduce((v, p) => Math.max(v, p[0]), -Infinity) / m.fps
        : null,
    };
  };
  G.hull = (pts) => {
    let s = pts.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    if (s.length < 3) return [];
    const cross = (a, b, c) =>
      (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
    function half(list) {
      const out = [];
      for (let p of list) {
        while (out.length > 1 && cross(out.at(-2), out.at(-1), p) <= 0)
          out.pop();
        out.push(p);
      }
      return out;
    }
    const h = half(s).slice(0, -1).concat(half(s.reverse()).slice(0, -1));
    return h.length >= 3 ? h : [];
  };
  G.gaps = (a, m) =>
    a
      .slice(1)
      .flatMap((p, i) =>
        p[0] - a[i][0] > m.stride
          ? [[(a[i][0] + m.stride) / m.fps, p[0] / m.fps]]
          : [],
      );
  G.hist = (a, bounds, bins) => {
    const v = Array(bounds.length - 1).fill(0);
    for (const x of a) {
      const j = bounds.findIndex(
        (t, i) =>
          i < bounds.length - 1 &&
          x >= t &&
          (x < bounds[i + 1] ||
            (i === bounds.length - 2 && x === bounds[i + 1])),
      );
      if (j >= 0) v[j]++;
    }
    return v;
  };
  global.PVM = G;
})(typeof window === "undefined" ? globalThis : window);
