"use strict";
const spotGroup = new Set();
const editionPages = [
  "Explore",
  "Film Room",
  "Player Lab",
  "Research Lab",
  "Match Library",
  "Data Room",
  "Match Notebook",
  "Tactical Board",
  "Replay comparison",
  "Comparison Lab",
  "Tracking Quality",
  "Reports & Exports",
  "Methodology",
  "Settings",
  "Overview",
];
function editionNav() {
  const aliases = {
    "Research Lab": "Research",
    "Match Library": "Match collection",
  };
  function menuItem(name) {
    return (
      '<button data-page="' +
      name +
      '" ' +
      (name === page ? 'aria-current="page" class="active"' : "") +
      ">" +
      esc(aliases[name] || name) +
      "</button>"
    );
  }
  $("primaryNav").innerHTML = editionPages.slice(0, 4).map(menuItem).join("");
  $("navigation").innerHTML = editionPages.map(menuItem).join("");
  document.querySelectorAll("[data-page]").forEach((b) => {
    if (b.tagName === "BUTTON") b.onclick = () => nav(b.dataset.page);
  });
}
function explorePage() {
  const featured = runs.find((x) => x.key === "madrid") || runs[0];
  const picks = [
    featured,
    runs.find((x) => x.key === "teamside") ||
      runs.find((x) => x.key === "overhead"),
    runs.find((x) => x.key === "ajax23") || runs[1],
  ];
  main.innerHTML =
    '<div class="hero"><figure class="heroPitch"><div class="eyebrow">TACTICAL VIEW</div><canvas id="heroMap" width="840" height="480" aria-label="Tracking positions from the credited provider"></canvas><figcaption><span>' + esc(window.PV_EXTERNAL[homeProvider].provider + " · " + window.PV_EXTERNAL[homeProvider].title) + '</span><button id="openProvider">Explore positions ↗</button></figcaption></figure><div class="heroCopy"><div class="eyebrow">FOOTBALL INTELLIGENCE / FIELD EDITION</div><h1>Football.<br> Decoded.</h1><p>Follow one player through the footage. See where the tracker keeps up and where it loses them.</p><button id="heroFilm" class="inkButton">Open Film Room →</button><div class="editionLine">' +
    num(runs.length) +
    " sequences · YOLOv8 · OpenCV</div></div></div>" +
    '<div class="sectionHead"><h2>The match collection</h2><button id="allFootage">Browse all footage →</button></div><div class="cards coverCards">' +
    picks.filter(Boolean).map(card).join("") +
    "</div>";
  providerPitch($("heroMap"), window.PV_EXTERNAL[homeProvider], 65);
  act("heroFilm", () => choose(featured.key, "Film Room"));
  act("allFootage", () => nav("Match Library"));
  act("openProvider", () => {
    providerKey = homeProvider;
    providerFrame = 65;
    nav("Data Room");
  });
  bindCards();
}
function spotSummary() {
  const arr = byID.get(selection) || [],
    f = current(),
    p = (byFrame.get(f) || []).find((x) => x[1] === selection);
  $("spotSummary").textContent =
    "Frame " +
    f +
    " · " +
    (arr.length
      ? trackName(selection) +
        " · " +
        arr.length +
        "/" +
        m.frames +
        " frames · " +
        tc(arr[0][0] / m.fps) +
        " to " +
        tc(arr.at(-1)[0] / m.fps) +
        " · " +
        (p ? "confidence " + fixed(p[6], 2) : "outside current frame")
      : "No selected track");
}
function editionFilm() {
  $("screen").style.aspectRatio = String(Math.min(3.2, m.width / m.height));
  const tools = document.createElement("section");
  tools.className = "filmTool";
  tools.innerHTML =
    '<div><div class="eyebrow">PLAYER SPOTLIGHT</div><p id="spotSummary"></p><small>Click a person in the footage or a point on the map.</small></div><div class="controls"><select id="visualPreset" aria-label="Overlay preset"><option value="">Overlay presets</option><option>Clean</option><option>Broadcast</option><option>Research</option><option>Tactical</option></select>' +
    bt("Focus view", "focusFilm") +
    bt("Track heatmap", "spotHeat") +
    bt("First sighting", "firstSeen") +
    bt("Player Lab", "inspectPlayer") +
    bt("Bookmark moment", "bookmarkNow", "primary") +
    "</div>";
  main.querySelector(".split").after(tools);
  act(
    "visualPreset",
    (e) => {
      const preset = e.target.value;
      if (!preset) return;
      main
        .querySelector(
          '[data-mode="' + (preset === "Clean" ? "Original" : "Overlay") + '"]',
        )
        .click();
      Object.assign(opts, {
        boxes: preset === "Research",
        ground: preset !== "Clean",
        ids: preset === "Research",
        confidence: preset === "Research",
        trails: preset === "Broadcast",
        team: true,
      });
      main
        .querySelector(
          '[data-layer="' +
            (preset === "Tactical" ? "Shape" : "Position") +
            '"]',
        )
        .click();
      paint();
    },
    "change",
  );
  act("focusFilm", () => {
    document.body.classList.toggle("focusFilm");
    $("focusFilm").textContent = document.body.classList.contains("focusFilm")
      ? "Exit focus"
      : "Focus view";
  });
  act("spotHeat", () => {
    dialog(
      "Observed positions · " + trackName(selection),
      '<canvas id="spotCanvas" width="600" height="320" style="width:100%" aria-label="Selected track occupancy"></canvas><p>' +
        esc(boardTag()) +
        " · selected time window</p>",
    );
    board(
      $("spotCanvas"),
      (byID.get(selection) || []).filter(inWindow),
      activeField(),
      "Occupancy",
      current(),
    );
  });
  act("firstSeen", () => {
    let a = byID.get(selection);
    if (a) {
      $("film").pause();
      seek(a[0][0] / m.fps);
    }
  });
  act("inspectPlayer", () => nav("Player Lab"));
  act("bookmarkNow", bookmarkDialog);
  function pick(event, lens) {
    const c = lens ? $("lens") : $("screen"),
      r = c.getBoundingClientRect(),
      x = event.clientX - r.left,
      y = event.clientY - r.top;
    const scale = Math.min(r.width / m.width, r.height / m.height),
      ox = (r.width - m.width * scale) / 2,
      oy = (r.height - m.height * scale) / 2;
    let best = null,
      score = Infinity;
    for (const p of byFrame.get(current()) || []) {
      let dist;
      if (lens) {
        const pos = project(p, activeField(), c.width, c.height);
        if (!pos) continue;
        dist = Math.hypot(
          x - (pos[0] * r.width) / c.width,
          y - (pos[1] * r.height) / c.height,
        );
        if (dist > 18) continue;
      } else {
        const bx = (x - ox) / scale,
          by = (y - oy) / scale;
        if (bx < p[2] - 3 || bx > p[4] + 3 || by < p[3] - 3 || by > p[5] + 3)
          continue;
        dist = Math.hypot(bx - (p[2] + p[4]) / 2, by - (p[3] + p[5]) / 2);
      }
      if (dist < score) {
        score = dist;
        best = p;
      }
    }
    if (best) {
      spotGroup.clear();
      selection = best[1];
      opts.spot = true;
      opts.trails = true;
      populateLanes();
      paint();
    }
  }
  $("screen").onclick = (e) => pick(e, false);
  $("lens").onclick = (e) => pick(e, true);
}
let replayKey = "ground";
function comparisonReplay() {
  const pair =
      window.PV_PAIRS.find((x) => x.key === replayKey) || window.PV_PAIRS[0],
    stepSize = 1 / pair.fps,
    last = pair.duration - stepSize;
  main.innerHTML =
    header(
      "Replay comparison",
      "Both panels follow the same source frames and clock.",
      false,
    ) +
    '<div class="filters"><label>Paired experiment <select id="replayPair">' +
    window.PV_PAIRS.map((x) => op(x.key, x.title, pair.key)).join("") +
    "</select></label></div>" +
    '<div class="editorSplit equal">' +
    pair.sides
      .map(
        (v, i) =>
          '<section class="mapSheet"><h2>' +
          esc(v.title) +
          '</h2><video playsinline muted preload="auto" id="dual' +
          i +
          '" src="' +
          esc(v.path) +
          '/annotated.mp4"></video></section>',
      )
      .join("") +
    '</div><div class="controls compareCtl">' +
    bt("Play both", "dualPlay") +
    bt("Previous frame", "dualPrev") +
    bt("Next frame", "dualNext") +
    '<input type="range" id="dualSeek" aria-label="Comparison position" min="0" max="' +
    last +
    '" step="any" value="0"><time id="dualTime">0:00.00</time></div>' +
    table(
      [
        "Method",
        "Observations",
        "Segments",
        "Median length (samples)",
        "Frames with a track",
        "IDF1",
      ],
      pair.sides.map((x) => [
        x.title,
        num(x.observations),
        x.segments,
        x.median,
        x.coverage,
        x.idf1,
      ]),
    ) +
    '<p class="note">Tracker IDs are local to each run. Compare the same person visually across both panels. Full-length run speeds depend on CPU load. Research includes a separate paired timing trial.</p>';
  act(
    "replayPair",
    (e) => {
      replayKey = e.target.value;
      render();
    },
    "change",
  );
  const a = $("dual0"),
    b = $("dual1");
  let frame;
  function set(t) {
    a.currentTime = b.currentTime = Math.max(0, Math.min(last, t));
    $("dualTime").textContent = tc(a.currentTime);
    $("dualSeek").value = a.currentTime;
  }
  function stop() {
    a.pause();
    b.pause();
    cancelAnimationFrame(frame);
    $("dualPlay").textContent = "Play both";
  }
  function tick() {
    if (!a.isConnected || a.paused) return;
    if (Math.abs(a.currentTime - b.currentTime) > 0.08)
      b.currentTime = a.currentTime;
    $("dualTime").textContent = tc(a.currentTime);
    $("dualSeek").value = a.currentTime;
    frame = requestAnimationFrame(tick);
  }
  act("dualPlay", async () => {
    if (!a.paused) return stop();
    if (a.ended || a.currentTime >= last) set(0);
    try {
      await Promise.all([a.play(), b.play()]);
      $("dualPlay").textContent = "Pause both";
      tick();
    } catch (e) {
      stop();
      dialog("Playback", esc(e.message));
    }
  });
  act(
    "dualSeek",
    (e) => {
      stop();
      set(+e.target.value);
    },
    "input",
  );
  act("dualPrev", () => {
    stop();
    set(a.currentTime - stepSize);
  });
  act("dualNext", () => {
    stop();
    set(a.currentTime + stepSize);
  });
  a.onended = stop;
}
function researchPage() {
  const trials = index.trials,
    tests = window.PV_EVAL || [];
  main.innerHTML =
    header(
      "Research Lab",
      "Measured results, paired replays and the frames that explain them.",
      false,
    ) +
    '<div class="researchLead"><div class="eyebrow">EVALUATION LOG</div><h2>Where tracking breaks.</h2><p>In a wide stadium shot, a person can occupy only a few pixels. An ID can also survive a bad match. The tables below distinguish detector matches from track continuity.</p>' +
    bt("Compare the same frames →", "researchReplay", "inkButton") +
    "</div>" +
    (tests.length
      ? panel(
          "Reference evaluation",
          table(
            Object.keys(tests[0]),
            tests.map((r) => Object.values(r)),
          ),
        )
      : "") +
    '<div class="caseGrid">' +
    (window.PV_EXAMPLES || [])
      .map(
        (q) =>
          '<figure class="caseFigure"><img src="web/data/' +
          q.key +
          '-reference.jpg" alt="Reference and prediction boxes on a crop of a university match"><figcaption><strong>' +
          esc(runs.find((r) => r.key === q.key)?.title || q.key) +
          "</strong><br>Frame " +
          q.frame +
          " · " +
          q.time +
          " s · cropped view. Lime outlines show reference players. Pink outlines show predictions.<br>Full frame: " +
          q.reference +
          " reference boxes, " +
          q.predicted +
          " predictions.</figcaption></figure>",
      )
      .join("") +
    "</div>" +
    '<p class="methodNote">TeamTrack test windows are from the same match. Boxes match at IoU ≥ 0.5. IDF1 scores identity agreement over time. Precision and recall use sampled frames at 5 Hz. See the paired CPU timings below. Full-length runs had different host loads.</p>' +
    (window.PV_TIMING?.length
      ? panel(
          "Paired CPU timing · first 5 seconds of each window",
          table(
            ["Window", "Method", "Frames", "CPU threads", "Inference seconds"],
            window.PV_TIMING.map((x) => [
              x.window,
              x.method,
              x.frames,
              x.threads,
              fixed(x.inference_seconds, 2),
            ]),
          ),
        )
      : "") +
    (window.PV_GRASS?.length
      ? panel(
          "Stadium camera / grass-mask audit",
          table(
            [
              "Clip",
              "Raw tracked boxes",
              "Retained",
              "Rejected",
              "Replicates stored boxes",
            ],
            window.PV_GRASS.map((x) => [
              runs.find((r) => r.path === "outputs/" + x.clip)?.title || x.clip,
              x.raw,
              x.retained,
              x.rejected,
              x.replay_matches_stored ? "Yes" : "See evidence/grass",
            ]),
          ),
        ) +
        '<p class="methodNote">Each raw box has a recorded keep/reject decision. A lower count alone does not establish improved accuracy.</p>'
      : "") +
    panel(
      "Controlled tracker and detector trials",
      table(
        [
          "Configuration",
          "Frames",
          "Segments",
          "Observations",
          "Median length",
        ],
        trials.map((x) => [
          x.name,
          x.sampled_frames,
          x.segments,
          x.observations,
          x.median_length,
        ]),
      ),
    ) +
    '<details class="sheet"><summary>Method, hardware and reproduction</summary><p>YOLOv8s predicts person boxes. ByteTrack associates the boxes after duplicate suppression across six overlapping crops. The two panoramic evaluations both use a 960-pixel detector input, 0.12 confidence and every fifth frame of a 25 Hz source. Frames join the MOT labels by one-based source index. The ball is excluded.</p><p>The pro recordings use a BoT-SORT preset with camera motion estimation and a separate grass-based footpoint filter. No surveyed calibration is available for these clips. The Data Room uses separate provider geometry.</p><p>Run <code>python -m scripts.teamtrack_benchmark</code> from the project root. See <code>evidence/field_benchmark.json</code> for misses, false positives and fragmentations. Timing trials used CPU inference on Linux, with three threads per paired run. Package versions and model hashes appear in every run’s metadata.</p></details>' +
    '<div class="sectionHead"><h2>Inspect the evidence</h2></div><div class="controls">' +
    bt("Tracking quality", "researchQuality") +
    bt("Benchmark exports", "researchExports") +
    bt("Open camera study", "researchWide") +
    "</div>";
  act("researchReplay", () => nav("Replay comparison"));
  act("researchQuality", () => nav("Tracking Quality"));
  act("researchExports", () => nav("Reports & Exports"));
  act("researchWide", () => choose("overhead", "Film Room"));
}
