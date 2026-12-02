"use strict";
const $ = (id) => document.getElementById(id),
  esc = (s) =>
    String(s ?? "").replace(
      /[&<>"']/g,
      (c) =>
        ({
          "&": "&amp;",
          "<": "&lt;",
          ">": "&gt;",
          '"': "&quot;",
          "'": "&#39;",
        })[c],
    ),
  fixed = (n, k = 1) =>
    n == null || !Number.isFinite(+n) ? "—" : (+n).toFixed(k),
  num = (n) => Math.round(n).toLocaleString(),
  tc = (t) =>
    Math.floor(t / 60) +
    ":" +
    String(Math.floor(t % 60)).padStart(2, "0") +
    "." +
    String(Math.floor((t % 1) * 100 + 1e-6)).padStart(2, "0");
const pages = [
  "Overview",
  "Match Library",
  "Film Room",
  "Player Lab",
  "Tactical Board",
  "Comparison Lab",
  "Tracking Quality",
  "Reports & Exports",
  "Methodology",
  "Settings",
];
const icons = [
  "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
  "M3 5h18v14H3z M3 10h18 M9 10v9",
  "M3 5h18v14H3z M9 8l6 4-6 4z",
  "M9 7a3 3 0 1 0 6 0a3 3 0 1 0-6 0 M5 20c0-8 14-8 14 0",
  "M3 4h18v16H3z M12 4v16 M9 12a3 3 0 1 0 6 0a3 3 0 1 0-6 0",
  "M4 18V8h5v10z M14 18V4h5v14z",
  "M2 13h5l3-7 4 12 3-7h5",
  "M12 3v12 M8 11l4 4 4-4 M4 16v5h16v-5",
  "M3 5c4-1 6-1 9 1 3-2 6-2 9-1v14c-4-1-6-1-9 1-3-2-5-2-9-1z M12 6v14",
  "M3 6h18 M3 12h18 M3 18h18 M8 3v6 M16 9v6 M7 15v6",
];
const icon = (i) =>
  '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="' +
  icons[i] +
  '"/></svg>';
const index = window.PV_INDEX,
  G = window.PVM,
  runs = index.runs,
  all = () => [...runs, index.fixture],
  colors = { A: "#75b7ea", B: "#ffb49c", Unknown: "#c0cbd1" },
  main = $("main");
function saved(key, fallback) {
  try {
    return JSON.parse(localStorage.getItem("pv2-" + key)) ?? fallback;
  } catch {
    return fallback;
  }
}
function store(key, data) {
  try {
    localStorage.setItem("pv2-" + key, JSON.stringify(data));
  } catch {}
}
const opts = {
  ...{
    boxes: true,
    ids: true,
    ground: true,
    trails: false,
    confidence: false,
    team: true,
    spot: false,
  },
  ...saved("overlays", {}),
};
let cfg = {
  model: "yolov8n",
  tracker: "motion",
  imgsz: 960,
  fps: 12,
  stride: 1,
  duration: 12,
  start: 0,
  width: 1280,
  device: "cpu",
  conf: 0.12,
  smooth_window: 5,
  ...saved("settings", {}),
};
let fixes = saved("teams", {}),
  page = "Explore",
  m = runs.find((x) => x.key === "madrid") || runs[0],
  data = [],
  byID = new Map(),
  byFrame = new Map(),
  selection = null,
  t = 0,
  start = 0,
  end = m.duration,
  layer = "Position",
  usePitch = true,
  reverse = false,
  version = 0,
  live = false,
  mode = "Overlay",
  pending = 0,
  jobBusy = false,
  lastLaneFrame = -1;
const color = (p) => colors[opts.team ? team(p) : "Unknown"] || colors.Unknown;
function team(p) {
  return fixes[m.key + "|" + p[1]] || p[7];
}
const act = (id, fn, type = "click") => {
  if ($(id)) $(id).addEventListener(type, fn);
};
const bt = (txt, id, cls = "") =>
  '<button id="' + id + '" class="' + cls + '">' + esc(txt) + "</button>";
const op = (v, s, selected) =>
  '<option value="' +
  esc(v) +
  '" ' +
  (v === selected ? "selected" : "") +
  ">" +
  esc(s) +
  "</option>";
const metric = (label, v) =>
  '<div class="metric"><span>' +
  esc(label) +
  "</span><b>" +
  esc(v) +
  "</b></div>";
const panel = (title, body, extra = "") =>
  '<section class="panel"><div class="panelHead"><h2>' +
  title +
  "</h2>" +
  extra +
  "</div>" +
  body +
  "</section>";
const tag = (s, green = false) =>
  '<span class="tag ' + (green ? "green" : "") + '">' + esc(s) + "</span>";
const table = (headers, rows) =>
  '<div class="tablewrap"><table class="gridTable"><thead><tr>' +
  headers.map((h) => "<th>" + esc(h) + "</th>").join("") +
  "</tr></thead><tbody>" +
  rows
    .map(
      (r) =>
        "<tr>" + r.map((v) => "<td>" + esc(v) + "</td>").join("") + "</tr>",
    )
    .join("") +
  "</tbody></table></div>";
const bar = (label, v, max, disp) =>
  '<div class="bar"><span>' +
  esc(label) +
  '</span><i><em style="width:' +
  Math.min(100, max ? (100 * v) / max : 0) +
  '%"></em></i><span class="mono">' +
  esc(disp ?? v) +
  "</span></div>";
const inWindow = (p) => p[0] / m.fps >= start - 1e-7 && p[0] / m.fps < end;
const current = () => G.frameAt(t, m),
  point = (p, f) => G.position(p, f);
const activeField = () =>
  !!(m.cal && usePitch && (m.expiry == null || current() < m.expiry));
const fmtUnit = () =>
  activeField() ? (m.cal.unit === "m" ? "m" : "normalized") : "px";
function load(k) {
  if (window.PV_DATA[k]) return Promise.resolve(window.PV_DATA[k]);
  return new Promise((resolve, reject) => {
    const s = document.createElement("script");
    s.src = "web/data/" + encodeURIComponent(k) + ".js";
    s.onload = () => resolve(window.PV_DATA[k]);
    s.onerror = () =>
      reject(
        Error(
          "Could not read " +
            k +
            ". Extract the entire project before opening the viewer.",
        ),
      );
    document.head.append(s);
  });
}
function choose(id, newpage) {
  const match = all().find((x) => x.key === id);
  if (!match) return;
  if (match !== m) {
    m = match;
    t = start = 0;
    end = m.duration;
    selection = null;
    spotGroup.clear();
  }
  if (newpage) page = newpage;
  render();
}
function nav(p) {
  $("navigation").hidden=true; $("menu").setAttribute("aria-expanded","false");
  page = p;
  document.body.classList.remove("menuOpen");
  render();
}
function dialog(title, html) {
  $("modalTitle").textContent = title;
  $("modalBody").innerHTML = html;
  if (!$("dialog").open) $("dialog").showModal();
}
$("close").onclick = () => $("dialog").close();
$("menu").onclick = () => {
  $("navigation").hidden=!$("navigation").hidden;
  $("menu").setAttribute("aria-expanded", String(!$("navigation").hidden));
};
$("homeBrand").onclick = () => nav("Explore");
$("help").onclick = () =>
  dialog(
    "Film Room shortcuts",
    table(
      ["Key", "Action"],
      [
        ["Space", "Play or pause"],
        ["← / →", "Seek one second"],
        [", / .", "Previous or next analyzed frame"],
        ["F", "Full screen"],
        ["Esc", "Exit dialog or full screen"],
      ],
    ),
  );
$("new").onclick = () => newAnalysis();
function header(title, sub, select = true) {
  return (
    '<div class="pageHead"><div><h1>' +
    esc(title) +
    '</h1><span class="muted">' +
    esc(sub) +
    "</span></div>" +
    (select
      ? '<label>Selected clip<select id="clip" aria-label="Selected clip">' +
        (m.kind === "synthetic" ? [...runs, index.fixture] : runs)
          .map((x) => op(x.key, x.title, m.key))
          .join("") +
        "</select></label>"
      : "") +
    "</div>"
  );
}
function windowControls() {
  return (
    '<div class="win"><label>From <input aria-label="Window start" id="from" type="number" min="0" step=".1" value="' +
    start +
    '"></label><label>to <input aria-label="Window end" id="to" type="number" step=".1" max="' +
    m.duration +
    '" value="' +
    end +
    '"></label><span>s</span>' +
    bt("Apply", "applyWin") +
    "</div>"
  );
}
function bindWindow() {
  act("applyWin", () => {
    let a = +$("from").value,
      b = +$("to").value;
    if (!Number.isFinite(a + b) || a < 0 || b <= a || b > m.duration) {
      return dialog(
        "Time window",
        "Choose an interval inside the clip with an end after its start.",
      );
    }
    start = a;
    end = b;
    t = Math.max(start, Math.min(end - 0.0001, t));
    render();
  });
}
async function render() {
  const rev = ++version;
  cancelAnimationFrame(pending);
  lastLaneFrame = -1;
  $("crumb").textContent = page;
  clearInterval(providerTimer); providerTimer=0;
  document.body.dataset.page=page;
  if(page!=="Film Room")document.body.classList.remove("focusFilm");
  document.title = page + " · PitchVision";
  editionNav();
  try {
    if (!window.PV_DATA[m.key])
      main.innerHTML = '<p role="status">Loading observations…</p>';
    const d = await load(m.key);
    if (rev !== version) return;
    data = d;
    byID = G.group(d, (p) => p[1]);
    byFrame = G.group(d, (p) => p[0]);
    if (!byID.has(selection)) selection = sortedTracks()[0]?.[0] ?? null;
    ({
      Explore: explorePage,
      "Data Room": providerRoom,
      "Match Notebook": notebookPage,
      "Research Lab": researchPage,
      "Replay comparison": comparisonReplay,
      "Film Room": film,
      "Match Library": library,
      Overview: overview,
      "Player Lab": player,
      "Tactical Board": tactical,
      "Comparison Lab": compare,
      "Tracking Quality": quality,
      "Reports & Exports": exportsPage,
      Methodology: method,
      Settings: settings,
    })[page]();
    act("clip", (e) => choose(e.target.value), "change");
    bindWindow();
  } catch (e) {
    main.innerHTML = '<p role="alert">' + esc(e.message) + "</p>";
  }
}
function sortedTracks() {
  return [...byID].sort((a, b) => b[1].length - a[1].length);
}
function trackName(id) {
  return id ? "S" + id.split(":")[0] + " · #" + id.split(":")[1] : "No track";
}
function project(p, field, w, h) {
  const xy = point(p, field);
  if (!xy) return null;
  const b = field ? m.cal.bounds : [m.width, m.height];
  return [
    24 + (reverse && field ? 1 - xy[0] / b[0] : xy[0] / b[0]) * (w - 48),
    18 + (xy[1] / b[1]) * (h - 40),
  ];
}
function board(canvas, pts, field, view, frame, highlight = selection, group = spotGroup, dim = opts.spot) {
  if (!canvas) return;
  const w = canvas.width,
    h = canvas.height,
    c = canvas.getContext("2d");
  c.clearRect(0, 0, w, h);
  c.fillStyle = "#101e22";
  c.fillRect(0, 0, w, h);
  const b = field ? m.cal.bounds : [m.width, m.height],
    unit = field ? m.cal.unit : "px";
  c.strokeStyle = "#294047";
  c.lineWidth = 1;
  for (let i = 0; i <= 8; i++) {
    let x = 24 + (i * (w - 48)) / 8;
    c.beginPath();
    c.moveTo(x, 18);
    c.lineTo(x, h - 22);
    c.stroke();
  }
  for (let i = 0; i <= 5; i++) {
    let y = 18 + (i * (h - 40)) / 5;
    c.beginPath();
    c.moveTo(24, y);
    c.lineTo(w - 24, y);
    c.stroke();
  }
  if (field && unit === "m") {
    const W = w - 48,
      H = h - 40;
    c.strokeStyle = "#618678";
    c.strokeRect(24, 18, W, H);
    c.beginPath();
    c.moveTo(w / 2, 18);
    c.lineTo(w / 2, h - 22);
    c.stroke();
    c.beginPath();
    c.ellipse(
      w / 2,
      18 + H / 2,
      (W * 9.15) / b[0],
      (H * 9.15) / b[1],
      0,
      0,
      2 * Math.PI,
    );
    c.stroke();
    for (let [dx, dy] of [
      [16.5, 40.32],
      [5.5, 18.32],
    ])
      for (const side of [0, 1])
        c.strokeRect(
          side ? w - 24 - (W * dx) / b[0] : 24,
          18 + (H * (1 - dy / b[1])) / 2,
          (W * dx) / b[0],
          (H * dy) / b[1],
        );
  }
  c.fillStyle = "#9aadb5";
  c.font = "12px monospace";
  c.fillText("0", 5, 20);
  c.fillText(b[0] + " " + unit, w - 96, h - 5);
  c.fillText(b[1], 1, h - 24);
  let seen = pts.filter((p) => point(p, field));
  if (view === "Occupancy") {
    let bins = new Uint32Array(24 * 14);
    for (let p of seen) {
      let [x, y] = project(p, field, w, h);
      let ix = Math.min(
          23,
          Math.max(0, Math.floor(((x - 24) / (w - 48)) * 24)),
        ),
        iy = Math.min(13, Math.max(0, Math.floor(((y - 18) / (h - 40)) * 14)));
      bins[iy * 24 + ix]++;
    }
    const peak = Math.max(...bins, 1);
    bins.forEach((v, i) => {
      if (v) {
        c.fillStyle =
          "rgba(179,243,106," + (0.15 + 0.85 * Math.sqrt(v / peak)) + ")";
        c.fillRect(
          24 + ((i % 24) * (w - 48)) / 24,
          18 + (Math.floor(i / 24) * (h - 40)) / 14,
          (w - 48) / 24,
          (h - 40) / 14,
        );
      }
    });
    return;
  }
  if (view === "Paths" || view === "Trails") {
    for (let [, arr] of G.group(seen, (p) => p[1])) {
      let last = null;
      for (let p of arr) {
        let xy = project(p, field, w, h);
        c.strokeStyle = color(p);
        c.lineWidth = p[1] === highlight ? 2.7 : 1.3;
        if (
          last &&
          p[0] - last[0] === m.stride &&
          p[field ? 14 : 10] === last[field ? 14 : 10]
        ) {
          let q = project(last, field, w, h);
          c.beginPath();
          c.moveTo(...q);
          c.lineTo(...xy);
          c.stroke();
        } else {
          c.fillStyle = color(p);
          c.fillRect(xy[0], xy[1], 2, 2);
        }
        last = p;
      }
    }
    if (view === "Paths") return;
  }
  seen = seen.filter((p) => p[0] === frame);
  if (view === "Shape") {
    for (const [label, group] of G.group(seen, team)) {
      if (label === "Unknown") continue;
      const xy = group.map((p) => project(p, field, w, h)),
        hull = G.hull(xy);
      if (hull.length) {
        c.beginPath();
        hull.forEach(([x, y], i) => (i ? c.lineTo(x, y) : c.moveTo(x, y)));
        c.closePath();
        c.strokeStyle = colors[label];
        c.fillStyle = colors[label] + "29";
        c.fill();
        c.stroke();
      }
      const x = G.mean(xy.map((a) => a[0])),
        y = G.mean(xy.map((a) => a[1]));
      c.fillStyle = colors[label];
      c.fillRect(x - 5, y - 1, 10, 2);
      c.fillRect(x - 1, y - 5, 2, 10);
    }
  }
  if (view === "Spacing" && seen.length > 1) {
    c.setLineDash([4, 4]);
    c.strokeStyle = "#b9c7bc";
    for (const p of seen) {
      let src = point(p, field),
        best = seen
          .filter((q) => q !== p)
          .reduce((o, q) => {
            let xy = point(q, field),
              d = Math.hypot(xy[0] - src[0], xy[1] - src[1]);
            return !o || d < o.d ? { q, d } : o;
          }, null);
      c.beginPath();
      c.moveTo(...project(p, field, w, h));
      c.lineTo(...project(best.q, field, w, h));
      c.stroke();
    }
    c.setLineDash([]);
  }
  for (const p of seen) {
    let [x, y] = project(p, field, w, h);
    c.fillStyle = color(p);
    c.globalAlpha = dim && p[1] !== highlight && !group.has(p[1]) ? 0.22 : 1;
    c.beginPath();
    c.arc(x, y, 4, 0, Math.PI * 2);
    c.fill();
    if (p[1] === highlight || group.has(p[1])) {
      c.strokeStyle = "#b3f36a";
      c.lineWidth = 2;
      c.beginPath();
      c.arc(x, y, 8, 0, Math.PI * 2);
      c.stroke();
      c.fillStyle = "#e5f4e0";
      c.fillText("#" + p[1].split(":")[1], x + 10, y - 3);
    }
    c.globalAlpha = 1;
  }
}
function boardTag() {
  return !activeField()
    ? "Image space · px"
    : m.cal.unit === "m"
      ? "Pitch space · m"
      : "Goal window · normalized";
}
function legend() {
  return (
    '<div class="legend">' +
    Object.entries(colors)
      .map(
        ([k, v]) =>
          '<span><i style="background:' +
          v +
          '"></i>' +
          esc(k === "Unknown" ? k : "Team " + k) +
          "</span>",
      )
      .join("") +
    "</div>"
  );
}
function lens() {
  return panel(
    icon(4) + "Tactical Lens",
    '<div class="boardwrap"><div class="titleRow"><small id="boardTag">' +
      esc(boardTag()) +
      '</small><time id="lensTime"></time></div><canvas id="lens" class="board" width="660" height="400" aria-label="Synchronized position map"></canvas><div id="layers" class="lenslayer">' +
      ["Position", "Trails", "Paths", "Occupancy", "Spacing", "Shape"]
        .map(
          (x) =>
            '<button data-layer="' +
            x +
            '" aria-pressed="' +
            (x === layer) +
            '">' +
            x +
            "</button>",
        )
        .join("") +
      "</div>" +
      legend() +
      '<div class="miniStats"><div class="stat"><span>Visible tracks</span><b id="visible">0</b></div><div class="stat"><span>Mean confidence</span><b id="frameConf">—</b></div></div><small id="lensNote"></small></div>',
    tag("Synced", true),
  );
}
function bindLens() {
  $("layers")
    ?.querySelectorAll("button")
    .forEach(
      (b) =>
        (b.onclick = () => {
          layer = b.dataset.layer;
          $("layers")
            .querySelectorAll("button")
            .forEach((x) => x.setAttribute("aria-pressed", x === b));
          paint();
        }),
    );
}
function timeline() {
  return (
    '<section class="panel section"><div class="panelHead"><h2>' +
    icon(6) +
    "Track timeline</h2>" +
    windowControls() +
    '</div><div class="toolbar"><label>Show <select id="laneFilter">' +
    [
      "Longest tracks",
      "Mean confidence ≥ 0.65",
      "At least 10 observations",
      "With missing intervals",
      "Team A",
      "Team B",
    ]
      .map((v) => op(v, v, ""))
      .join("") +
    '</select></label><small>Click a row to seek to its first sighting.</small></div><div class="axis"><span>' +
    tc(start) +
    "</span><span>" +
    tc(end) +
    '</span></div><div id="lanes" class="timeline"></div></section>'
  );
}
function populateLanes() {
  const filt = $("laneFilter").value;
  const entries = sortedTracks()
    .map(([id, a]) => [id, a.filter(inWindow)])
    .filter(
      ([, a]) =>
        a.length &&
        (filt.startsWith("Mean")
          ? G.mean(a.map((p) => p[6])) >= 0.65
          : filt.startsWith("At least")
            ? a.length >= 10
            : filt.startsWith("With")
              ? G.gaps(a, m).length > 0
              : filt.startsWith("Team")
                ? a.some((p) => team(p) === filt.at(-1))
                : true),
    )
    .sort((a, b) => b[1].length - a[1].length);
  $("lanes").innerHTML = entries.length
    ? entries
        .map(
          ([id, a]) =>
            '<button class="lane" data-track="' +
            esc(id) +
            '"><span>' +
            esc(trackName(id)) +
            '</span><canvas width="880" height="14"></canvas><span>' +
            a.length +
            "</span></button>",
        )
        .join("")
    : '<p class="empty">No matching tracks in this window.</p>';
  for (const b of $("lanes").querySelectorAll("button"))
    b.onclick = () => {
      selection = b.dataset.track;
      seek(byID.get(selection).find(inWindow)[0] / m.fps);
      paint();
    };
  lastLaneFrame = -1;
  drawLanes();
}
function drawLanes() {
  if (!$("lanes")) return;
  for (const b of $("lanes").querySelectorAll("button")) {
    let id = b.dataset.track,
      cv = b.querySelector("canvas"),
      c = cv.getContext("2d");
    c.clearRect(0, 0, cv.width, 14);
    const scale = cv.width / (end - start);
    for (const p of byID.get(id)) {
      if (!inWindow(p)) continue;
      c.fillStyle = id === selection ? "#b3f36a" : color(p);
      c.globalAlpha = 0.32 + 0.68 * p[6];
      c.fillRect(
        (p[0] / m.fps - start) * scale,
        3,
        Math.max(1, (m.stride / m.fps) * scale),
        8,
      );
    }
    c.globalAlpha = 1;
    c.fillStyle = "#fff";
    c.fillRect((t - start) * scale, 0, 2, 14);
    b.classList.toggle("sel", id === selection);
  }
}
function overlayDialog() {
  dialog(
    "Playback overlays",
    '<p class="muted">These controls apply to the live overlay. The exported replay has its annotations baked in.</p><div class="formgrid">' +
      Object.entries({
        boxes: "Bounding boxes",
        ids: "Track IDs",
        ground: "Ground markers",
        trails: "Movement trails",
        confidence: "Confidence",
        team: "Team colors",
        spot: "Spotlight selected track",
      })
        .map(
          ([k, label]) =>
            '<label><input type="checkbox" data-opt="' +
            k +
            '" ' +
            (opts[k] ? "checked" : "") +
            "> " +
            label +
            "</label>",
        )
        .join("") +
      "</div>",
  );
  $("modalBody")
    .querySelectorAll("[data-opt]")
    .forEach(
      (b) =>
        (b.onchange = () => {
          opts[b.dataset.opt] = b.checked;
          store("overlays", opts);
          if (mode === "Original") mode = "Overlay";
          paint();
        }),
    );
}
function film() {
  if (m.kind === "synthetic") {
    choose(runs[0].key, "Film Room");
    return;
  }
  main.innerHTML =
    header(
      page,
      m.category +
        "  ·  " +
        m.width +
        " × " +
        m.height +
        "  ·  " +
        m.fps / m.stride +
        " analyzed fps",
    ) +
    '<div class="split">' +
    panel(
      esc(m.title),
      '<div class="screen" id="screen"><video id="film" playsinline preload="metadata" poster="web/data/' +
        m.key +
        '.jpg"></video><canvas id="overlay" aria-label="Dynamic tracked bounding boxes"></canvas></div><div class="videoFoot"><input type="range" id="scrub" class="scrub" aria-label="Video position" step="any" min="' +
        start +
        '" max="' +
        end +
        '" value="' +
        t +
        '"><div class="controls">' +
        bt("▶", "play") +
        bt("‹", "prev") +
        bt("›", "next") +
        '<time id="clock"></time><select id="rate" aria-label="Playback speed">' +
        [0.25, 0.5, 1, 1.5, 2].map((x) => op(x, x + "×", 1)).join("") +
        "</select>" +
        bt("Layers", "overlays") +
        bt("⛶", "full") +
        "</div></div>",
      '<div class="switch">' +
        ["Original", "Overlay", "Baked"]
          .map(
            (x) =>
              '<button data-mode="' +
              x +
              '" class="' +
              (mode === x ? "on" : "") +
              '">' +
              x +
              "</button>",
          )
          .join("") +
        "</div>",
    ) +
    lens() +
    "</div>" +
    timeline();
  for (const [id, label] of Object.entries({
    play: "Play or pause",
    prev: "Previous analyzed frame",
    next: "Next analyzed frame",
    full: "Full screen",
  })) {
    $(id).setAttribute("aria-label", label);
    $(id).title = label;
  }
  const v = $("film");
  v.src = m.path + "/" + (mode === "Baked" ? "annotated" : "original") + ".mp4";
  v.onloadedmetadata = () => {
    if (!v.isConnected) return;
    v.currentTime = t;
    paint();
  };
  v.onerror = () => {
    if (!v.isConnected) return;
    if ($("clock"))
      $("clock").textContent =
        "Video unavailable; check extracted media files.";
  };
  v.onplay = () => {
    if (!v.isConnected) return;
    $("play").textContent = "Ⅱ";
    tick();
  };
  v.onpause = () => {
    if (!v.isConnected) return;
    $("play").textContent = "▶";
    paint();
  };
  v.onseeked = () => {
    if (!v.isConnected) return;
    t = v.currentTime;
    paint();
  };
  v.onended = () => {
    if (!v.isConnected) return;
    t = Math.min(end, v.duration);
    paint();
  };
  act("play", () => {
    if (v.paused) {
      if (t >= end - 0.04) seek(start);
      v.play().catch((e) => dialog("Playback", esc(e.message)));
    } else v.pause();
  });
  act("prev", () => step(-1));
  act("next", () => step(1));
  act("scrub", (e) => seek(+e.target.value), "input");
  act("rate", (e) => (v.playbackRate = +e.target.value), "change");
  act("full", () => $("screen").requestFullscreen?.());
  act("overlays", overlayDialog);
  main.querySelectorAll("[data-mode]").forEach(
    (b) =>
      (b.onclick = () => {
        const was = mode;
        mode = b.dataset.mode;
        main
          .querySelectorAll("[data-mode]")
          .forEach((x) => x.classList.toggle("on", x === b));
        if (was === "Baked" || mode === "Baked") {
          let at = t,
            playing = !v.paused;
          v.src =
            m.path +
            "/" +
            (mode === "Baked" ? "annotated" : "original") +
            ".mp4";
          v.onloadedmetadata = () => {
    if (!v.isConnected) return;
            v.currentTime = at;
            if (playing) v.play().catch(() => {});
            paint();
          };
        }
        paint();
      }),
  );
  bindLens();
  act("laneFilter", populateLanes, "change");
  populateLanes();
  editionFilm();
  paint();
}
function seek(value) {
  t = Math.max(start, Math.min(end, Number(value) || 0));
  const v = $("film");
  if (v && Number.isFinite(v.duration)) v.currentTime = t;
  if ($("freeze")) $("freeze").value = t;
  paint();
}
function step(dir) {
  const v = $("film");
  v?.pause();
  seek((current() + dir * m.stride + 0.0001) / m.fps);
}
function tick() {
  const v = $("film");
  if (!v || v.paused) return;
  t = v.currentTime;
  if (t >= end) {
    v.pause();
    seek(end);
    return;
  }
  paint();
  pending = requestAnimationFrame(tick);
}
function videoBoxes(pts) {
  const cv = $("overlay");
  if (!cv) return;
  const v = $("film");
  const rect = cv.getBoundingClientRect();
  if (!rect.width) return;
  const w = Math.round(rect.width * devicePixelRatio),
    h = Math.round(rect.height * devicePixelRatio);
  if (cv.width !== w || cv.height !== h) {
    cv.width = w;
    cv.height = h;
  }
  const c = cv.getContext("2d");
  c.clearRect(0, 0, w, h);
  if (mode !== "Overlay") return;
  const scale = Math.min(w / m.width, h / m.height),
    dx = (w - m.width * scale) / 2,
    dy = (h - m.height * scale) / 2;
  c.save();
  c.translate(dx, dy);
  c.scale(scale, scale);
  const lw = (1.5 * devicePixelRatio) / scale;
  c.lineWidth = lw;
  for (const p of pts) {
    const selected = p[1] === selection || spotGroup.has(p[1]);
    c.globalAlpha = opts.spot && !selected ? 0.16 : 1;
    c.strokeStyle = selected ? "#b3f36a" : color(p);
    c.fillStyle = c.strokeStyle;
    let x = p[2],
      y = p[3],
      bw = p[4] - x,
      bh = p[5] - y;
    if (opts.boxes) c.strokeRect(x, y, bw, bh);
    if (opts.ground) {
      c.beginPath();
      c.arc(x + bw / 2, p[5], lw * 1.8, 0, 7);
      c.fill();
    }
    if (opts.ids || opts.confidence) {
      const txt =
        (opts.ids ? "#" + p[1].split(":")[1] : "") +
        (opts.confidence ? " " + fixed(p[6], 2) : "");
      c.font = "bold " + Math.round(lw * 7.7) + "px monospace";
      const tw = c.measureText(txt).width;
      c.fillStyle = "#0c141bdb";
      c.fillRect(x, Math.max(0, y - lw * 10), tw + lw * 3, lw * 10);
      c.fillStyle = c.strokeStyle;
      c.fillText(txt, x + lw, Math.max(lw * 8, y - lw));
    }
    if (opts.trails) {
      let a = byID
        .get(p[1])
        .filter((q) => q[0] <= p[0] && q[0] >= p[0] - m.fps && q[10] === p[10]);
      c.beginPath();
      a.forEach((q, i) => {
        let xy = point(q, false);
        if (i) c.lineTo(...xy);
        else c.moveTo(...xy);
      });
      c.stroke();
    }
  }
  c.restore();
}
function paint() {
  const f = current(),
    visible = byFrame.get(f) || [],
    field = activeField();
  if ($("clock")) {
    $("clock").textContent = tc(t) + " / " + tc(m.duration);
    $("scrub").value = t;
    videoBoxes(visible);
  }
  if ($("lens")) {
    const lower = layer === "Trails" ? Math.max(start, t - 1.5) : start;
    const pts =
      layer === "Occupancy" || layer === "Trails" || layer === "Paths"
        ? data.filter((p) => p[0] >= lower * m.fps && p[0] <= f)
        : visible;
    board($("lens"), pts, field, layer, f);
    $("boardTag").textContent = boardTag();
    $("lensTime").textContent = tc(t);
    $("visible").textContent = visible.filter((p) => point(p, field)).length;
    $("frameConf").textContent = fixed(G.mean(visible.map((p) => p[6])), 2);
    $("lensNote").textContent = field
      ? m.cal.scope || "Calibrated coordinates"
      : m.cal && m.expiry != null && f >= m.expiry
        ? "Calibration expired. Showing image positions."
        : "Positions follow the camera. Distances use pixels.";
  }
  if ($("spotSummary")) spotSummary();
  if ($("snap")) snapshot();
  if (lastLaneFrame !== f || $("film")?.paused) {
    drawLanes();
    lastLaneFrame = f;
  }
}
document.addEventListener("keydown", (e) => {
  if (
    page !== "Film Room" ||
    $("dialog").open ||
    ["INPUT", "TEXTAREA", "SELECT", "BUTTON"].includes(e.target.tagName)
  )
    return;
  const actions = {
    " ": () => $("play").click(),
    ArrowLeft: () => seek(t - 1),
    ArrowRight: () => seek(t + 1),
    ",": () => step(-1),
    ".": () => step(1),
    f: () => $("full").click(),
  };
  if (actions[e.key]) {
    e.preventDefault();
    actions[e.key]();
  }
});
function card(x) {
  return (
    '<article class="card"><div class="thumb"><img loading="lazy" src="web/data/' +
    esc(x.key) +
    '.jpg" alt="' +
    esc(x.title) +
    '"><span class="tag">' +
    tc(x.duration) +
    '</span></div><div class="cardBody"><small>' +
    esc(x.category) +
    "</small><h3>" +
    esc(x.title) +
    '</h3><div class="note">' +
    x.width +
    " × " +
    x.height +
    " · " +
    x.frames +
    " frames · " +
    fixed(100 * x.frameCoverage, 0) +
    '% frames with tracks</div><div class="note">' +
    esc(x.cal ? "Segment calibration" : "Image coordinates") +
    " · " +
    esc(x.source.creator) +
    " · " +
    esc(x.source.license) +
    '</div></div><div class="cardFooter"><small><i class="dot"></i> ' +
    (x.category === "Local upload" ? "Local analysis" : "Processed") +
    '</small><button data-open="' +
    esc(x.key) +
    '">Film Room ↗</button></div></article>'
  );
}
function bindCards() {
  main
    .querySelectorAll("[data-open]")
    .forEach((b) => (b.onclick = () => choose(b.dataset.open, "Film Room")));
}
function library() {
  main.innerHTML =
    header(page, runs.length + " processed clips · real footage", false) +
    '<div class="filters"><input id="query" aria-label="Search footage" placeholder="Search footage or creator"><select id="category" aria-label="Category">' +
    ["All categories", ...new Set(runs.map((x) => x.category))]
      .map((x) => op(x, x, ""))
      .join("") +
    '</select><select id="sourceFilter" aria-label="Footage source">'+['All sources',...new Set(runs.map(x=>x.source.creator))].map(x=>op(x,x,'')).join('')+
    '</select><select id="collectionFilter" aria-label="Featured collection">'+['All collections','University reference','Professional fixtures','Ground-level training','Calibrated window'].map(x=>op(x,x,'')).join('')+
    '</select><select id="sort" aria-label="Sort">' +
    ["Title", "Duration", "Frame coverage", "Recently analyzed"].map((x) => op(x, x, "")).join("") +
    '</select></div><div id="cards" class="cards"></div>';
  function filter() {
    const q = $("query").value.toLowerCase(),
      cat = $("category").value,
      s = $("sort").value;
    const list = runs
      .filter(
        (x) =>
          (cat === "All categories" || x.category === cat) &&
          ($("sourceFilter").value==="All sources" || x.source.creator===$("sourceFilter").value) &&
          ({"All collections":true,"University reference":x.category.startsWith("University"),"Professional fixtures":["Real Madrid","FCUFAN"].includes(x.source.creator),"Ground-level training":x.category==="Ground-level training","Calibrated window":!!x.cal})[$("collectionFilter").value] &&
          (x.title + " " + x.source.creator + " " + x.category)
            .toLowerCase()
            .includes(q),
      )
      .sort((a, b) =>
        s === "Title"
          ? a.title.localeCompare(b.title)
          : s === "Duration"
            ? b.duration - a.duration
            : b.frameCoverage - a.frameCoverage,
      );
    $("cards").innerHTML = list.length
      ? list.map(card).join("")
      : '<p class="empty">No matching clips.</p>';
    bindCards();
  }
  act("query", filter, "input");
  act("category", filter, "change");
  act("sort", filter, "change");
  act("sourceFilter",filter,"change");act("collectionFilter",filter,"change");
  filter();
}
function overview() {
  const sum = (k) => runs.reduce((n, x) => n + x[k], 0);
  main.innerHTML =
    header(page, "Football Intelligence · real-footage workspace", false) +
    '<div class="stats">' +
    [
      ["Processed clips", runs.length],
      ["Analyzed footage", fixed(sum("duration"), 0) + " s"],
      ["Frames", num(sum("frames"))],
      ["Observations", num(sum("observations"))],
      ["Track segments", num(sum("segments"))],
      ["Calibrated clips", runs.filter((x) => x.cal).length],
    ]
      .map((a) => metric(...a))
      .join("") +
    '</div><div class="split">' +
    panel(
      "Featured analysis",
      card(runs.find((x) => x.key === "shooting") || runs[0]),
    ) +
    panel(
      "Frame coverage",
      '<div class="padded">' +
        runs
          .map((x) =>
            bar(
              x.title,
              100 * x.frameCoverage,
              100,
              fixed(100 * x.frameCoverage, 0) + "%",
            ),
          )
          .join("") +
        "<small>Fraction of analyzed frames with at least one confirmed track.</small></div>",
    ) +
    '</div><div class="section">' +
    panel(
      "Available analyses",
      table(
        ["Clip", "Camera / category", "Model", "Track segments"],
        runs.map((x) => [x.title, x.category, x.model, x.segments]),
      ),
    ) +
    "</div>";
  bindCards();
}
function selector(id, sel) {
  return (
    '<select id="' +
    id +
    '" aria-label="Track segment">' +
    sortedTracks()
      .map(([k, a]) => op(k, trackName(k) + " · " + a.length + " obs", sel))
      .join("") +
    "</select>"
  );
}
function player() {
  const rows = (byID.get(selection) || []).filter(inWindow),
    field = !!(m.cal && usePitch && rows.some((p) => p[8] != null)),
    unit = field ? m.cal.unit : "px",
    s = G.stats(rows, m, field),
    valid = rows.filter((p) => point(p, field)),
    gaps = G.gaps(valid, m);
  main.innerHTML =
    header(page, "Individual observed track segments") +
    '<div class="panel padded"><div class="titleRow"><div class="filters"><input id="findTrack" placeholder="Find track ID" aria-label="Find track ID">' +
    selector("playerSel", selection) +
    "</div>" +
    windowControls() +
    '</div><div class="filters">' +
    bt("Spotlight in Film Room", "spot") +
    bt("Correct jersey group", "fix") +
    (m.cal ? bt("Switch coordinates", "switchCoords") : "") +
    '<span class="tag">' +
    esc(unit) +
    "</span><small>Estimated jersey: " +
    esc(valid.length ? team(valid.at(-1)) : "Unknown") +
    '</small></div></div><div class="stats">' +
    [
      ["Observations", s.n],
      [
        "First / last sighting",
        s.n ? fixed(s.first, 1) + " / " + fixed(s.last, 1) + " s" : "—",
      ],
      ["Observed time", fixed(s.seconds, 2) + " s"],
      ["Coverage", s.coverage == null ? "—" : fixed(100 * s.coverage, 1) + "%"],
      ["Mean confidence", fixed(s.confidence, 2)],
      ["Distance · " + unit, fixed(s.dist, 2)],
    ]
      .map((a) => metric(...a))
      .join("") +
    '</div><div class="split equal">' +
    panel(
      "Movement trajectory",
      '<div class="boardwrap"><canvas id="pathChart" class="board" width="700" height="350"></canvas><small>Coordinates in ' +
        unit +
        ". Gaps break the line.</small></div>",
    ) +
    panel(
      "Observed occupancy",
      '<div class="boardwrap"><canvas id="heatChart" class="board" width="700" height="350"></canvas><small>Brighter cells contain more observed positions.</small></div>',
    ) +
    '</div><div class="section">' +
    panel(
      "Observation intervals",
      '<div class="padded"><canvas id="singleLane" width="920" height="15" style="width:100%;height:18px"></canvas><div class="titleRow"><small>' +
        tc(start) +
        "</small><small>" +
        tc(end) +
        "</small></div><p>Missing intervals: " +
        (gaps.length
          ? gaps.map((g) => tc(g[0]) + " – " + tc(g[1])).join(", ")
          : "none inside the selected track span") +
        "</p><small>Mean movement speed " +
        fixed(s.speed, 2) +
        " " +
        unit +
        "/s · peak rolling median " +
        fixed(s.peak, 2) +
        " " +
        unit +
        "/s</small></div>",
    ) +
    "</div>" +
    (unit === "m"
      ? '<div class="section">' +
        panel(
          "Activity time",
          table(
            ["Category", "Seconds"],
            Object.entries(s.cats).map(([k, v]) => [k, fixed(v, 2)]),
          ),
        ) +
        "</div>"
      : "");
  if (field && valid.length) {
    const zones = [0, 0, 0];
    valid.forEach((p) => {
      const fraction = p[8] / m.cal.bounds[0];
      zones[
        Math.min(
          2,
          Math.max(0, Math.floor(3 * (reverse ? 1 - fraction : fraction))),
        )
      ]++;
    });
    main.insertAdjacentHTML(
      "beforeend",
      '<div class="section">' +
        panel(
          "Track zone occupancy",
          table(
            ["Longitudinal zone", "Observed positions", "Share"],
            zones.map((n, i) => [
              ["First third", "Middle third", "Final third"][i],
              n,
              fixed((100 * n) / valid.length, 1) + "%",
            ]),
          ),
        ) +
        "</div>",
    );
  }
  board($("pathChart"), valid, field, "Paths", current());
  board($("heatChart"), valid, field, "Occupancy", current());
  const c = $("singleLane").getContext("2d");
  c.fillStyle = "#20303e";
  c.fillRect(0, 0, 920, 15);
  for (const p of valid) {
    c.fillStyle = "rgba(179,243,106," + (0.25 + 0.75 * p[6]) + ")";
    c.fillRect(
      (920 * (p[0] / m.fps - start)) / (end - start),
      2,
      Math.max(1, (920 * m.stride) / m.fps / (end - start)),
      11,
    );
  }
  act(
    "playerSel",
    (e) => {
      selection = e.target.value;
      render();
    },
    "change",
  );
  act(
    "findTrack",
    (e) => {
      const q = e.target.value;
      for (const o of $("playerSel").options) o.hidden = !o.text.includes(q);
    },
    "input",
  );
  act("switchCoords", () => {
    usePitch = !usePitch;
    render();
  });
  act("spot", () => {
    opts.spot = true;
    mode = "Overlay";
    t = rows[0]?.[0] / m.fps || start;
    nav("Film Room");
  });
  act("fix", () => {
    if (!selection) return;
    dialog(
      "Correct jersey group",
      "<p>Applies only to this browser’s visualizations for " +
        esc(trackName(selection)) +
        '. Raw tracking exports keep the original estimate.</p><select id="fixValue">' +
        ["Automatic", "A", "B", "Unknown"]
          .map((x) => op(x, x, fixes[m.key + "|" + selection] || "Automatic"))
          .join("") +
        "</select> " +
        bt("Save", "saveFix"),
    );
    act("saveFix", () => {
      const key = m.key + "|" + selection;
      if ($("fixValue").value === "Automatic") delete fixes[key];
      else fixes[key] = $("fixValue").value;
      store("teams", fixes);
      $("dialog").close();
      render();
    });
  });
}
function tactical() {
  main.innerHTML =
    header(page, "Visible people in the camera view") +
    '<div class="toolbar">' +
    windowControls() +
    '<label><input type="checkbox" id="field" ' +
    (usePitch ? "checked" : "") +
    " " +
    (m.cal ? "" : "disabled") +
    '> Use valid pitch coordinates</label><label><input type="checkbox" id="reverse" ' +
    (reverse ? "checked" : "") +
    " " +
    (m.cal ? "" : "disabled") +
    '> Reverse attacking direction</label></div><div class="split section">' +
    lens() +
    panel(
      "Frozen moment",
      '<div class="padded"><label class="field">Snapshot time<input type="range" id="freeze" min="' +
        start +
        '" max="' +
        end +
        '" step="' +
        m.stride / m.fps +
        '" value="' +
        t +
        '"></label><div id="snap"></div></div>',
    ) +
    '</div><div id="zones" class="section"></div>';
  bindLens();
  act("freeze", (e) => seek(+e.target.value), "input");
  act(
    "field",
    (e) => {
      usePitch = e.target.checked;
      paint();
    },
    "change",
  );
  act(
    "reverse",
    (e) => {
      reverse = e.target.checked;
      paint();
    },
    "change",
  );
  paint();
}
function snapshot() {
  const f = current(),
    field = activeField(),
    pts = (byFrame.get(f) || []).filter((p) => point(p, field)),
    rows = [];
  for (const [k, arr] of G.group(pts, team)) {
    if (k === "Unknown") continue;
    let xy = arr.map((p) => point(p, field)),
      xs = xy.map((q) => q[0]),
      ys = xy.map((q) => q[1]);
    rows.push([
      k,
      xy.length,
      fixed(G.mean(xs), 2),
      fixed(G.mean(ys), 2),
      field && xy.length > 1
        ? fixed(Math.max(...ys) - Math.min(...ys), 2)
        : "—",
      field && xy.length > 1
        ? fixed(Math.max(...xs) - Math.min(...xs), 2)
        : "—",
    ]);
  }
  $("snap").innerHTML =
    '<div class="filters">' +
    tag("Frame " + f) +
    " " +
    tag(fmtUnit()) +
    "</div>" +
    table(
      ["Team", "Visible", "Centroid x", "Centroid y", "Width", "Depth"],
      rows,
    ) +
    '<p class="note">Only assigned visible tracks contribute to team shape.</p>' +
    table(
      ["Track", "Teammate", "Opponent"],
      pts
        .filter((p) => team(p) !== "Unknown")
        .map((p) => {
          const distance = (same) => {
            const base = point(p, field),
              d = pts
                .filter(
                  (q) =>
                    q !== p &&
                    team(q) !== "Unknown" &&
                    (team(q) === team(p)) === same,
                )
                .map((q) =>
                  Math.hypot(...point(q, field).map((v, i) => v - base[i])),
                );
            return d.length ? fixed(Math.min(...d), 2) : "—";
          };
          return [trackName(p[1]), distance(true), distance(false)];
        }),
    );
  if ($("zones")) {
    const ok = data.filter((p) => inWindow(p) && p[8] != null);
    if (!m.cal || !ok.length) {
      $("zones").innerHTML =
        '<p class="note">Zone occupancy requires a calibrated interval.</p>';
      return;
    }
    const bins = [0, 0, 0];
    ok.forEach((p) => {
      let v = p[8] / m.cal.bounds[0];
      bins[Math.min(2, Math.max(0, Math.floor((reverse ? 1 - v : v) * 3)))]++;
    });
    $("zones").innerHTML = panel(
      "Longitudinal zone occupancy",
      '<div class="padded">' +
        bins
          .map((v, i) =>
            bar(
              ["First third", "Middle third", "Final third"][i],
              v,
              Math.max(...bins),
              fixed((v * 100) / ok.length, 1) + "%",
            ),
          )
          .join("") +
        "<small>Share of valid observed positions in the selected time window.</small></div>",
    );
  }
}
let compareMode = "Clips";
function compare() {
  main.innerHTML =
    header(page, "Compare compatible intervals and measurements") +
    '<div class="filters">' +
    ["Clips", "Tracks", "Time intervals", "Tracker configurations"]
      .map(
        (x) =>
          '<button data-cmp="' +
          x +
          '" aria-pressed="' +
          (x === compareMode) +
          '">' +
          x +
          "</button>",
      )
      .join("") +
    '</div><div id="compareContent" class="stack"></div>';
  main.querySelectorAll("[data-cmp]").forEach(
    (b) =>
      (b.onclick = () => {
        compareMode = b.dataset.cmp;
        render();
      }),
  );
  const area = $("compareContent");
  if (compareMode === "Tracker configurations") {
    const tr = index.trials;
    area.innerHTML =
      '<div class="toolbar"><select aria-label="First configuration" id="ta">' +
      tr.map((a, i) => op(i, a.name, 0)).join("") +
      '</select><select aria-label="Second configuration" id="tb">' +
      tr.map((a, i) => op(i, a.name, 3)).join("") +
      '</select></div><div id="comparison"></div>';
    function show() {
      const a = tr[+$("ta").value],
        b = tr[+$("tb").value];
      $("comparison").innerHTML = panel(
        "Ground-level training · same 12-second excerpt",
        table(
          ["Measure", a.name, b.name],
          [
            ["Track segments", a.segments, b.segments],
            ["Observations", a.observations, b.observations],
            ["Analyzed frames", a.sampled_frames, b.sampled_frames],
            ["Raw candidates", a.raw_candidates, b.raw_candidates],
            ["Median observations per ID", a.median_length, b.median_length],
            [
              "Observed frames (%)",
              fixed(100 * a.frame_coverage, 1),
              fixed(100 * b.frame_coverage, 1),
            ],
            [
              "Association replay (s)",
              fixed(a.association_seconds, 2),
              fixed(b.association_seconds, 2),
            ],
          ],
        ),
      );
    }
    act("ta", show, "change");
    act("tb", show, "change");
    show();
    return;
  }
  const aID = sortedTracks()[0]?.[0],
    bID = sortedTracks()[1]?.[0] || aID;
  let controls =
    compareMode === "Clips"
      ? '<label>Compare against <select id="other">' +
        runs
          .map((x) => op(x.key, x.title, runs.find((y) => y !== m)?.key))
          .join("") +
        "</select></label>"
      : compareMode === "Tracks"
        ? selector("trackA", aID) + selector("trackB", bID)
        : '<label>First interval starts <input id="aStart" type="number" min="0" step=".1" value="0"></label><label>Second starts <input id="bStart" type="number" min="0" step=".1" value="' +
          fixed(m.duration / 2, 1) +
          '"></label>';
  area.innerHTML =
    '<div class="toolbar">' +
    controls +
    '<label>Compare seconds <input id="clen" type="number" min=".1" step=".1" value="' +
    Math.min(
      end - start,
      compareMode === "Time intervals" ? m.duration / 2 : end - start,
    ) +
    '" style="width:75px"></label>' +
    bt("Compare", "compareNow") +
    '</div><div id="comparison"></div>';
  let recalc = 0;
  async function show() {
    const generation = ++recalc,
      screenVersion = version;
    const requested = +$("clen").value;
    if (requested <= 0) return dialog("Interval", "Use a positive duration.");
    let other = m,
      first = start,
      second = start,
      pa = data,
      pb = data,
      labels = [m.title, m.title];
    if (compareMode === "Clips") {
      other = runs.find((x) => x.key === $("other").value);
      pb = await load(other.key);
      labels[1] = other.title;
    } else if (compareMode === "Tracks") {
      pa = byID.get($("trackA").value) || [];
      pb = byID.get($("trackB").value) || [];
      labels = [trackName($("trackA").value), trackName($("trackB").value)];
    } else {
      first = +$("aStart").value;
      second = +$("bStart").value;
      labels = [tc(first), tc(second)];
    }
    if (
      !document.getElementById("comparison") ||
      screenVersion !== version ||
      generation !== recalc
    )
      return;
    const len = Math.min(
      requested,
      m.duration - first,
      other.duration - second,
    );
    if (len <= 0 || first < 0 || second < 0)
      return dialog("Interval", "Both windows must start inside their clip.");
    const slice = (p, meta, at) =>
      p.filter((q) => q[0] / meta.fps >= at && q[0] / meta.fps < at + len);
    const sample = [slice(pa, m, first), slice(pb, other, second)],
      stats = [G.stats(sample[0], m), G.stats(sample[1], other)];
    const vals = (name, fn) => [name, ...stats.map(fn)];
    let detail = [
      ["Window (s)", fixed(len, 2), fixed(len, 2)],
      vals("Observed positions", (s) => s.n),
      vals("Track segments", (s) => s.ids),
      vals("Observations / second", (s) => fixed(s.n / len, 2)),
      vals("Mean confidence", (s) => fixed(s.confidence, 2)),
    ];
    if (compareMode !== "Clips")
      detail.push(
        vals("Observed image distance (px)", (s) => fixed(s.dist, 1)),
      );
    const movies =
      compareMode === "Clips"
        ? '<div class="split equal">' +
          [m, other]
            .map((x, i) =>
              panel(
                esc(x.title),
                '<video controls preload="metadata" style="width:100%;max-height:230px" src="' +
                  x.path +
                  "/annotated.mp4#t=" +
                  [first, second][i] +
                  "," +
                  ([first, second][i] + len) +
                  '"></video>',
              ),
            )
            .join("") +
          "</div>"
        : "";
    $("comparison").innerHTML =
      movies +
      panel(
        "Matched observation windows",
        table(["Measure", ...labels], detail) +
          '<div class="padded">' +
          stats
            .map((s, i) =>
              bar(
                labels[i],
                s.n / len,
                Math.max(...stats.map((s) => s.n / len)),
                fixed(s.n / len, 1),
              ),
            )
            .join("") +
          "<small>Bars show observations per second. Camera viewpoints and sampling rates affect this measure.</small></div>",
      );
  }
  act("compareNow", show);
  for (const id of ["other", "trackA", "trackB"]) act(id, show, "change");
  show();
}
function quality() {
  const tracks = sortedTracks(),
    len = tracks.map(([, a]) => a.length),
    gaps = tracks.flatMap(([, a]) => G.gaps(a, m).map((g) => g[1] - g[0])),
    tr = index.trials;
  main.innerHTML =
    header(page, "Track continuity and detector coverage") +
    '<div class="stats">' +
    [
      ["Segments", tracks.length],
      ["Mean observations / ID", fixed(G.mean(len), 1)],
      ["Median observations / ID", fixed(G.median(len), 1)],
      ["Frames with tracks", fixed(100 * m.frameCoverage, 1) + "%"],
      ["Observations / frame", fixed(data.length / m.frames, 1)],
      ["Analyzed frames/s", fixed(m.speed, 2)],
    ]
      .map((x) => metric(...x))
      .join("") +
    '</div><div class="split equal">' +
    panel(
      "Observations per segment",
      '<div class="padded">' +
        histView(
          len,
          [0, 4, 11, 31, 101, Infinity],
          ["1–3", "4–10", "11–30", "31–100", "101+"],
        ) +
        "<small>Short segments (≤3): " +
        fixed(
          (100 * len.filter((x) => x <= 3).length) / Math.max(1, len.length),
          1,
        ) +
        "%.</small></div>",
    ) +
    panel(
      "Detection confidence",
      '<div class="padded">' +
        histView(
          data.map((p) => p[6]),
          [0, 0.2, 0.4, 0.6, 0.8, 1],
          ["0–0.2", "0.2–0.4", "0.4–0.6", "0.6–0.8", "0.8–1.0"],
        ) +
        "<small>Confirmed person observations only.</small></div>",
    ) +
    '</div><div class="split equal section">' +
    panel(
      "Observation gaps",
      '<div class="padded">' +
        histView(
          gaps,
          [0, 0.25, 0.5, 1, 2, Infinity],
          ["<0.25 s", "0.25–0.5 s", "0.5–1 s", "1–2 s", "≥2 s"],
        ) +
        "</div>",
    ) +
    panel(
      "Short-track filter audit",
      '<div class="padded"><label>Minimum observations <input id="retain" type="number" value="4" min="1" style="width:74px"></label><p id="retained"></p><small>This diagnostic leaves raw records and other pages unchanged.</small></div>',
    ) +
    '</div><div class="section">' +
    panel(
      "Controlled replays · ground-level training",
      table(
        [
          "Configuration",
          "Frames",
          "Segments",
          "Observations",
          "Candidate retention",
          "Median length",
          "Association seconds",
        ],
        tr.map((x) => [
          x.name,
          x.sampled_frames,
          x.segments,
          x.observations,
          fixed((100 * x.observations) / x.raw_candidates, 1) + "%",
          x.median_length,
          fixed(x.association_seconds, 2),
        ]),
      ) +
        '<div class="padded note">Each full-rate comparison uses the same 144 frames. The stride experiment uses every other frame. Default ByteTrack reproduced V1 exactly. Motion compensation changed the association outcome; ground-truth identities are unavailable.</div>',
    ) +
    "</div>";
  function retain() {
    let n = Math.max(1, Math.floor(+$("retain").value || 1)),
      accepted = len.filter((x) => x >= n);
    $("retained").textContent =
      accepted.length +
      " of " +
      len.length +
      " segments retain " +
      num(accepted.reduce((a, b) => a + b, 0)) +
      " of " +
      num(data.length) +
      " observations (" +
      fixed(
        (100 * accepted.reduce((a, b) => a + b, 0)) / Math.max(data.length, 1),
        1,
      ) +
      "%).";
  }
  act("retain", retain, "input");
  retain();
}
function histView(values, bounds, labels) {
  const vals = G.hist(values, bounds);
  return vals
    .map((v, i) => bar(labels[i], v, Math.max(...vals, 1), num(v)))
    .join("");
}
window.PV_EXPORTS = {};
async function saveOffline(event, key, file) {
  if (
    location.protocol !== "file:" ||
    file.endsWith(".mp4") ||
    !window.DecompressionStream
  )
    return;
  event.preventDefault();
  try {
    if (!window.PV_EXPORTS[key])
      await new Promise((ok, no) => {
        let el = document.createElement("script");
        el.src = "web/data/" + key + ".exports.js";
        el.onload = ok;
        el.onerror = no;
        document.head.append(el);
      });
    const raw = atob(window.PV_EXPORTS[key][file]),
      bytes = Uint8Array.from(raw, (v) => v.charCodeAt(0));
    const blob = await new Response(
      new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip")),
    ).blob();
    const url = URL.createObjectURL(blob),
      a = document.createElement("a");
    a.href = url;
    a.download = file;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
  } catch {
    dialog(
      "Export unavailable",
      "Open the selected run folder in outputs to access this file.",
    );
  }
}
function exportsPage() {
  const fileLabels = {
    "tracks.csv": "Raw tracking observations",
    "observations.csv": "Processed movement and spacing",
    "player_metrics.csv": "Track summary",
    "team_metrics.csv": "Visible team metrics",
    "metadata.json": "Run metadata and configuration",
    "report.html": "HTML analysis report",
    "annotated.mp4": "Annotated replay",
    "original.mp4": "Prepared source clip",
    "processing.log": "Frame observation counts",
  };
  main.innerHTML =
    header(page, "Data and media from the selected analysis") +
    panel(
      "Run exports",
      '<div class="padded exports">' +
        m.files
          .filter((f) => f !== "workspace.json")
          .map(
            (f) =>
              '<a class="link" href="' +
              esc(m.path + "/" + f) +
              '" data-file="' +
              esc(f) +
              '" target="_blank" rel="noopener" ' +
              (location.protocol === "file:" && f.endsWith(".mp4")
                ? ""
                : "download") +
              ">" +
              esc(fileLabels[f] || f) +
              " <small>" +
              (location.protocol === "file:" && f.endsWith(".mp4")
                ? "Open "
                : "↓ ") +
              esc(f.split(".").at(-1).toUpperCase()) +
              "</small></a>",
          )
          .join("") +
        "</div>",
    ) +
    '<div class="section">' +
    panel(
      "Tracking experiments",
      '<div class="padded exports"><a class="link" target="_blank" data-evidence download href="evidence/experiments.json">Controlled configurations ↓ JSON</a><a class="link" target="_blank" data-evidence download href="evidence/trial_yolov8s_1280_default.csv">Baseline tracks ↓ CSV</a><a class="link" target="_blank" data-evidence download href="evidence/trial_yolov8s_1280_motion_loose.csv">Revised tracks ↓ CSV</a><a class="link" target="_blank" data-evidence download href="evidence/wide_angle.json">Aerial point check ↓ JSON</a><a class="link" target="_blank" data-evidence download href="evidence/ball.json">Ball candidate audit ↓ JSON</a></div>',
    ) +
    '</div><p class="note">' +
    esc(m.source.creator) +
    " · " +
    esc(m.source.license) +
    " · " +
    (m.source.source_url
      ? '<a href="' + esc(m.source.source_url) + '">Source page</a>'
      : "Local input") +
    "</p>";
  main
    .querySelectorAll("[data-file]")
    .forEach((a) => (a.onclick = (e) => saveOffline(e, m.key, a.dataset.file)));
  main
    .querySelectorAll("[data-evidence]")
    .forEach(
      (a) =>
        (a.onclick = (e) =>
          saveOffline(
            e,
            "experiments",
            a.getAttribute("href").split("/").at(-1),
          )),
    );
}
function method() {
  main.innerHTML =
    header(page, "Methods, source footage and measurement limits", false) +
    '<div class="panel padded guide"><h2>From a box to a track</h2><p>YOLOv8 detects people. A persistent ByteTrack or BoT-SORT tracker associates observations across sampled frames. The footpoint is the lower midpoint of the tracked box. People can leave the frame, cross each other or receive new IDs.</p><h3>Camera motion and identity</h3><p>On the ground-level excerpt, enabling sparse optical-flow compensation changed 131 baseline segments to 99 under default BoT-SORT. A looser association setting reduced the count further to 66. Wider matching can connect the wrong people. The trial tables and original unfiltered records are included.</p><h3>Coordinates and missing observations</h3><p>Image positions are pixels. The overhead clip uses four goal-post landmarks in a normalized local window. The camera guard disables projection once that view moves. The synthetic fixture has known meter coordinates and exercises the physical pitch view. Missing frames break trails, and distance includes only accepted consecutive displacements.</p>' +
    bt("Explore synthetic validation", "openFixture") +
    '<h3>Jersey groups</h3><p>A torso crop, grass rejection and color distance to two supplied kit references produce provisional groups. A rolling vote needs sufficient evidence. Unknown covers ambiguous kits and other people. Display corrections are stored locally and never alter source records.</p><h3>Ball and possession</h3><p id="ballText">YOLOv8s proposed sports balls in 144 of 144 frames at confidence 0.12. It proposed several in 138 frames. These candidates lack verified identities. Possession and event statistics are unavailable.</p><h3>Media credits</h3>' +
    table(
      ["Clip", "Creator", "License"],
      runs.map((x) => [x.title, x.source.creator, x.source.license]),
    ) +
    '<p class="note">Recorded outputs use pretrained models. This December 2026 upgrade was implemented and tested with Codex.</p></div>';
  act("openFixture", () => {
    usePitch = true;
    choose("fixture", "Tactical Board");
  });
}
function configFields() {
  const choices = (key, name, values) =>
    '<label class="field">' +
    name +
    '<select data-setting="' +
    key +
    '">' +
    values.map((v) => op(v, v, cfg[key])).join("") +
    "</select></label>";
  const n = (key, label, min, max, step) =>
    '<label class="field">' +
    label +
    '<input data-setting="' +
    key +
    '" type="number" value="' +
    esc(cfg[key]) +
    '" min="' +
    min +
    '" max="' +
    max +
    '" step="' +
    step +
    '"></label>';
  return (
    '<div class="formgrid">' +
    choices("model", "YOLOv8 model", ["yolov8n", "yolov8s"]) +
    choices("tracker", "Tracker preset", ["motion", "byte", "bot"]) +
    choices("device", "Device", ["cpu", "auto", "mps", "cuda"]) +
    choices("imgsz", "Inference width", [640, 960, 1280]) +
    n("start", "Start (s)", 0, 86400, 0.1) +
    n("duration", "Duration (s)", 0.5, 180, 0.1) +
    n("fps", "Prepared FPS", 2, 30, 1) +
    n("stride", "Frame stride", 1, 8, 1) +
    n("conf", "Confidence", 0.01, 0.95, 0.01) +
    n("smooth_window", "Median speed window", 1, 21, 1) +
    choices("width", "Prepared width", [640, 960, 1280, 1920]) +
    '<label><input id="grassFilter" type="checkbox" '+(cfg.grass_filter?'checked':'')+'> Keep footpoints on visible grass</label>' +
    '</div><fieldset><legend>Jersey references</legend><label><input id="kits" type="checkbox" ' +
    (cfg.jerseys ? "checked" : "") +
    '> Enable color grouping</label> <input id="kitA" type="color" aria-label="Team A kit" value="' +
    esc(cfg.jerseys?.[0] || "#247bb6") +
    '"> <input id="kitB" type="color" aria-label="Team B kit" value="' +
    esc(cfg.jerseys?.[1] || "#d88131") +
    '"></fieldset><label class="field">Optional calibration JSON<textarea id="calCfg" rows="2" placeholder="Landmark configuration for this exact source and segment">' +
    esc(cfg.calibration ? JSON.stringify(cfg.calibration) : "") +
    "</textarea></label>"
  );
}
function readCfg(container) {
  for (const e of container.querySelectorAll("[data-setting]")) {
    if (!e.checkValidity()) throw Error("Invalid " + e.dataset.setting);
    cfg[e.dataset.setting] = ["model", "tracker", "device"].includes(
      e.dataset.setting,
    )
      ? e.value
      : Number(e.value);
  }
  cfg.grass_filter = container.querySelector("#grassFilter").checked;
  cfg.jerseys = container.querySelector("#kits").checked
    ? [
        container.querySelector("#kitA").value,
        container.querySelector("#kitB").value,
      ]
    : null;
  cfg.calibration = container.querySelector("#calCfg").value.trim()
    ? JSON.parse(container.querySelector("#calCfg").value)
    : null;
  store("settings", cfg);
}
function settings() {
  main.innerHTML =
    header(page, "Preferences for this browser", false) +
    '<div class="split">' +
    panel(
      "New analysis defaults",
      '<div class="padded">' +
        configFields() +
        '<div class="filters">' +
        bt("Save defaults", "saveDefaults", "primary") +
        '<span id="savedCfg" role="status"></span></div><small>Model, tracker, timing, kit references and calibration take effect on the next processing job. The motion preset uses BoT-SORT with camera compensation.</small></div>',
    ) +
    panel(
      "Display preferences",
      '<div class="padded">' +
        bt("Edit playback layers", "prefs") +
        '<p class="note">Display layers and jersey corrections use saved observations. They require no inference.</p></div>',
    ) +
    "</div>";
  act("prefs", overlayDialog);
  act("saveDefaults", () => {
    try {
      readCfg(main);
      $("savedCfg").textContent = "Saved.";
    } catch (e) {
      $("savedCfg").textContent = e.message;
    }
  });
}
function newAnalysis() {
  if (!live) {
    dialog(
      "New analysis",
      "<p>This offline workspace plays precomputed results. To process an upload with the same interface, start the local server from the extracted project with its dependencies installed.</p><pre>python -m pitchvision.local_server</pre><p>Open <code>http://127.0.0.1:8765</code> in your browser. Setup commands are in README.md.</p>",
    );
    return;
  }
  if (jobBusy) {
    dialog(
      "Analysis in progress",
      "<p>The current job is still processing. Its result will appear when complete.</p>",
    );
    return;
  }
  dialog(
    "New analysis",
    '<form id="uploadForm"><label class="field">Video file · up to 200 MiB<input type="file" id="file" accept="video/*,.avi,.mkv" required></label><details><summary>Processing settings</summary>' +
      configFields() +
      '</details><div class="filters"><button class="primary" type="submit">Analyze footage</button></div><div id="jobStatus" role="status"></div></form>',
  );
  $("uploadForm").onsubmit = async (e) => {
    e.preventDefault();
    let f = $("file").files[0];
    if (!f) return;
    try {
      readCfg($("uploadForm"));
      if (f.size > 200 * 1024 ** 2)
        throw Error("Video exceeds the 200 MiB limit.");
      jobBusy = true;
      $("uploadForm").querySelector("button[type=submit]").disabled = true;
      const status = (text) => {
        if ($("jobStatus")) $("jobStatus").textContent = text;
      };
      status("Uploading to the local analysis server…");
      let response = await fetch("/api/analyze", {
          method: "POST",
          headers: {
            "X-PitchVision-Options": JSON.stringify(cfg),
            "X-PitchVision-Name": encodeURIComponent(f.name),
          },
          body: f,
        }),
        result = await response.json();
      if (result.error) throw Error(result.error);
      const job = result.job;
      while (result.status === "processing") {
        status(
          "Analyzing footage · " +
            Math.round(100 * (result.progress || 0)) +
            "%",
        );
        await new Promise((r) => setTimeout(r, 550));
        result = await (await fetch("/api/jobs/" + job)).json();
      }
      if (result.status !== "complete")
        throw Error(result.error || "Analysis failed");
      if (!runs.some((x) => x.key === result.item.key))
        runs.unshift(result.item);
      $("dialog").close();
      choose(result.item.key, "Film Room");
    } catch (ex) {
      dialog("Analysis could not finish", "<p>" + esc(ex.message) + "</p>");
    } finally {
      jobBusy = false;
    }
  };
}
(async () => {
  if (location.protocol === "http:" || location.protocol === "https:") {
    try {
      const r = await fetch("/api/runs");
      const items = await r.json();
      if (Array.isArray(items)) {
        live = true;
        runs.push(...items);
        $("runtime").textContent = "Local analysis";
      }
    } catch {}
  }
  await render();
})();
