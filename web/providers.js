"use strict";
function providerPitch(canvas, dataset, index, detectedOnly = false) {
  const ctx = canvas.getContext("2d"),
    w = canvas.width,
    h = canvas.height;
  const pad = Math.round(w * 0.048),
    sx = w - 2 * pad,
    sy = h - 2 * pad;
  const px = (x) => pad + x * sx,
    py = (y) => pad + y * sy;
  ctx.fillStyle = "#163c30";
  ctx.fillRect(0, 0, w, h);
  for (let i = 0; i < 10; i += 2) {
    ctx.fillStyle = "#1c4235";
    ctx.fillRect(px(i / 10), pad, sx / 10, sy);
  }
  ctx.strokeStyle = "#709280";
  ctx.lineWidth = 1.6;
  const line = (x1, y1, x2, y2) => {
    ctx.beginPath();
    ctx.moveTo(px(x1), py(y1));
    ctx.lineTo(px(x2), py(y2));
    ctx.stroke();
  };
  ctx.strokeRect(pad, pad, sx, sy);
  line(0.5, 0, 0.5, 1);
  ctx.beginPath();
  ctx.ellipse(
    px(0.5),
    py(0.5),
    (sx * 9.15) / dataset.pitch[0],
    (sy * 9.15) / dataset.pitch[1],
    0,
    0,
    2 * Math.PI,
  );
  ctx.stroke();
  for (const side of [0, 1]) {
    for (const [depth, width] of [
      [16.5, 40.32],
      [5.5, 18.32],
    ]) {
      const dx = depth / dataset.pitch[0],
        dy = width / dataset.pitch[1];
      ctx.strokeRect(px(side ? 1 - dx : 0), py((1 - dy) / 2), dx * sx, dy * sy);
    }
  }
  const frame = dataset.frames[index],
    radius = Math.max(7, w * 0.013);
  for (const p of frame.players) {
    if (detectedOnly && !p[4]) continue;
    const ink = p[0] === "H" ? "#daff6c" : "#ffae91";
    ctx.strokeStyle = ink;
    ctx.lineWidth = 2.1;
    ctx.globalAlpha = 0.8;
    ctx.beginPath();
    let previous = false;
    for (let j = Math.max(0, index - 15); j <= index; j++) {
      const q = dataset.frames[j].players.find(
        (a) => a[0] === p[0] && a[1] === p[1] && (!detectedOnly || a[4]),
      );
      if (q) {
        if (previous) ctx.lineTo(px(q[2]), py(q[3]));
        else ctx.moveTo(px(q[2]), py(q[3]));
      }
      previous = !!q;
    }
    ctx.stroke();
    ctx.globalAlpha = p[4] ? 1 : 0.65;
    ctx.beginPath();
    ctx.fillStyle = ink;
    ctx.arc(px(p[2]), py(p[3]), radius, 0, 7);
    ctx.fill();
    ctx.fillStyle = "#102b20";
    ctx.font = "bold " + Math.round(radius * 1.15) + "px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(p[1], px(p[2]), py(p[3]));
  }
  ctx.globalAlpha = 1;
  if (frame.ball) {
    ctx.fillStyle = "#fff";
    ctx.strokeStyle = "#172b23";
    ctx.beginPath();
    ctx.arc(px(frame.ball[0]), py(frame.ball[1]), radius * 0.53, 0, 7);
    ctx.fill();
    ctx.stroke();
  }
}
const homeProvider = window.PV_EXTERNAL.metrica ? "metrica" : "skillcorner";
let providerKey = homeProvider,
  providerFrame = 65,
  providerTimer = 0;
function providerRoom() {
  const sources = window.PV_EXTERNAL,
    d = sources[providerKey];
  providerFrame = Math.min(providerFrame, d.frames.length - 1);
  main.innerHTML =
    header(
      "Data Room",
      "External tracking data · provider coordinates and match clocks",
      false,
    ) +
    '<div class="filters"><label>Source <select id="provider">' +
    Object.keys(sources)
      .map((k) =>
        op(k, sources[k].provider + " / " + sources[k].title, providerKey),
      )
      .join("") +
    '</select></label><label class="importLocal">Import provider JSON <input id="importPositions" type="file" accept=".json"></label></div>' +
    '<div class="editorSplit"><section class="mapSheet"><canvas id="providerMap" width="840" height="510" aria-label="Provider tracking positions"></canvas><div class="controls">' +
    bt("Play", "externalPlay") +
    '<input id="externalSeek" aria-label="Provider frame" type="range" min="0" max="' +
    (d.frames.length - 1) +
    '" value="' +
    providerFrame +
    '"><time id="extTime"></time></div></section><section class="sheet"><div class="eyebrow">' +
    esc(d.provider) +
    "</div><h2>" +
    esc(d.title) +
    "</h2><p>" +
    esc(d.teams.join(" · ")) +
    "</p><p>" +
    d.pitch.map(esc).join(" × ") +
    " m pitch · " +
    d.frames.length +
    ' sampled frames</p><p id="externalCounts"></p>' +
    (providerKey === "skillcorner"
      ? '<label><input id="detectedOnly" type="checkbox"> Detected players only</label><p class="note">Faded markers include provider-extrapolated positions.</p>'
      : "") +
    '<h3>Match events</h3><div id="eventFeed"></div><p class="note">External positions. This view has its own clock and no video pairing.</p><a class="link" href="' +
    esc(/^https:\/\//.test(d.url) ? d.url : "#") +
    '">Provider source ↗</a></section></div>';
  function show() {
    const f = d.frames[providerFrame];
    providerPitch(
      $("providerMap"),
      d,
      providerFrame,
      $("detectedOnly")?.checked,
    );
    $("externalSeek").value = providerFrame;
    $("extTime").textContent = tc(f.t);
    $("externalCounts").textContent =
      f.players.length + " player positions in provider frame " + f.frame;
    let events = d.events
      .filter((e) => e.t <= f.t)
      .slice(-4)
      .reverse();
    $("eventFeed").innerHTML = events.length
      ? events
          .map(
            (e) =>
              "<p><time>" +
              tc(e.t) +
              "</time> " +
              esc(e.side) +
              " · " +
              esc(e.label) +
              "</p>",
          )
          .join("")
      : '<p class="note">' +
        (d.events.length
          ? "No event yet."
          : "No event feed imported for this sequence.") +
        "</p>";
  }
  act(
    "provider",
    (e) => {
      providerKey = e.target.value;
      providerFrame = 0;
      render();
    },
    "change",
  );
  act(
    "externalSeek",
    (e) => {
      providerFrame = +e.target.value;
      show();
    },
    "input",
  );
  act("detectedOnly", show, "change");
  act("externalPlay", () => {
    if (providerTimer) {
      clearInterval(providerTimer);
      providerTimer = 0;
      $("externalPlay").textContent = "Play";
      return;
    }
    if (providerFrame === d.frames.length - 1) providerFrame = 0;
    $("externalPlay").textContent = "Pause";
    const from = d.frames[providerFrame].t,
      at = performance.now();
    providerTimer = setInterval(() => {
      const now = from + (performance.now() - at) / 1000;
      while (
        providerFrame < d.frames.length - 1 &&
        d.frames[providerFrame + 1].t <= now
      )
        providerFrame++;
      show();
      if (providerFrame === d.frames.length - 1) {
        clearInterval(providerTimer);
        providerTimer = 0;
        $("externalPlay").textContent = "Replay";
      }
    }, 80);
  });
  act(
    "importPositions",
    async (e) => {
      try {
        const file = e.target.files[0];
        if (!file || file.size > 20e6)
          throw Error("Choose a provider JSON under 20 MB.");
        const obj = JSON.parse(await file.text());
        if (
          !obj.frames?.length ||
          !obj.frames.every(
            (f, i) =>
              Number.isFinite(f.t) &&
              (!i || f.t >= obj.frames[i - 1].t) &&
              Array.isArray(f.players) &&
              f.players.every(
                (p) =>
                  Array.isArray(p) &&
                  p.length === 5 &&
                  ["H", "A"].includes(p[0]) &&
                  typeof p[1] === "string" &&
                  Number.isFinite(p[2]) &&
                  Number.isFinite(p[3]),
              ) &&
              (!f.ball ||
                (f.ball.length === 2 && f.ball.every(Number.isFinite))),
          ) ||
          !Array.isArray(obj.teams) ||
          !Array.isArray(obj.events) ||
          !obj.events.every((x) => Number.isFinite(x.t)) ||
          obj.pitch?.length !== 2 ||
          !obj.pitch.every((x) => Number.isFinite(x) && x > 0)
        )
          throw Error(
            "Use the JSON exported by python -m pitchvision.providers.",
          );
        sources.imported = obj;
        providerKey = "imported";
        providerFrame = 0;
        render();
      } catch (err) {
        dialog("Import failed", esc(err.message));
      }
    },
    "change",
  );
  show();
}
