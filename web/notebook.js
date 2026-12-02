"use strict";
const notebookKey = "pitchvision-field-notebook-v1";
function notesRead() {
  try {
    const a = JSON.parse(localStorage.getItem(notebookKey) || "[]");
    return Array.isArray(a) ? a : [];
  } catch {
    return [];
  }
}
function persistNote(items) {
  try {
    localStorage.setItem(notebookKey, JSON.stringify(items));
    return true;
  } catch {
    dialog(
      "Could not save moment",
      "Browser storage is full or unavailable. Export existing notes before clearing site data.",
    );
    return false;
  }
}
function bookmarkDialog() {
  $("film")?.pause();
  const frame = current(),
    visible = byFrame.get(frame) || [],
    active = visible.find((p) => p[1] === selection);
  dialog(
    "Bookmark this moment",
    "<p>" +
      esc(m.title) +
      " · " +
      tc(t) +
      " · frame " +
      frame +
      '</p><form id="momentForm"><label class="field">Observation<textarea id="noteText" required maxlength="1200" placeholder="What happened in this frame?"></textarea></label><label class="field">Group<input id="noteGroup" maxlength="60" value="Match review" required></label><label class="field">Highlight tracks<select id="noteTracks" multiple size="4">' +
      visible.map((p) => op(p[1], trackName(p[1]), active?.[1])).join("") +
      '</select></label><button class="primary" type="submit">Save moment</button></form>',
  );
  $("momentForm").onsubmit = (e) => {
    e.preventDefault();
    let note = $("noteText").value.trim();
    if (!note) return;
    const canvas = document.createElement("canvas");
    canvas.width = 440;
    canvas.height = 266;
    const chosen = [...$("noteTracks").selectedOptions].map((o) => o.value);
    const history = ["Trails", "Paths", "Occupancy"].includes(layer);
    const from = layer === "Trails" ? Math.max(start, t - 1.5) : start;
    const points = history
      ? data.filter((p) => p[0] >= from * m.fps && p[0] <= frame)
      : visible;
    board(
      canvas,
      points,
      activeField(),
      layer,
      frame,
      chosen[0] || null,
      new Set(chosen),
      chosen.length > 0,
    );
    const row = {
      id: crypto.randomUUID?.() || String(Date.now()) + "-" + Math.random(),
      clip: m.key,
      title: m.title,
      seconds: t,
      frame,
      layer,
      selection,
      tracks: chosen,
      group: $("noteGroup").value.trim(),
      note,
      snapshot: canvas.toDataURL("image/png"),
      coordinates: boardTag(),
    };
    if (persistNote([row, ...notesRead()])) {
      dialog(
        "Moment saved",
        "<p>" +
          esc(row.group) +
          " · " +
          tc(t) +
          "</p>" +
          bt("Open Match Notebook", "viewNotes"),
      );
      act("viewNotes", () => {
        $("dialog").close();
        nav("Match Notebook");
      });
    }
  };
}
function notebookPage() {
  const rows = notesRead();
  main.innerHTML =
    header(
      "Match Notebook",
      "Timestamped observations saved in this browser profile.",
      false,
    ) +
    '<div class="filters">' +
    bt("Bookmark in Film Room", "goBook", "inkButton") +
    (rows.length ? bt("Export shown notes", "exportNotes") : "") +
    '<label>Group <select id="groupFilter">' +
    ["All groups", ...new Set(rows.map((r) => r.group))]
      .map((x) => op(x, x, ""))
      .join("") +
    '</select></label></div><div id="noteList"></div>';
  function show() {
    const group = $("groupFilter").value,
      filtered = rows.filter(
        (r) => group === "All groups" || r.group === group,
      );
    $("noteList").innerHTML = filtered.length
      ? filtered
          .map(
            (r) =>
              '<article class="savedNote"><img alt="Saved tactical positions" src="' +
              esc(r.snapshot) +
              '"><div><small>' +
              esc(r.group) +
              " · " +
              esc(r.coordinates) +
              "</small><h2>" +
              esc(r.title) +
              " · " +
              tc(r.seconds) +
              "</h2><p>" +
              esc(r.note) +
              "</p><small>" +
              esc(r.tracks.map(trackName).join(", ")) +
              '</small><div class="controls"><button data-return="' +
              esc(r.id) +
              '">Return to moment →</button><button data-remove="' +
              esc(r.id) +
              '">Delete</button></div></div></article>',
          )
          .join("")
      : '<p class="sheet">Your notebook is empty. Pause a clip and choose “Bookmark moment” to save its positions and your observation.</p>';
    $("noteList")
      .querySelectorAll("[data-return]")
      .forEach(
        (b) =>
          (b.onclick = () => {
            const r = rows.find((n) => n.id === b.dataset.return);
            const match = all().find((x) => x.key === r.clip);
            if (!match)
              return dialog(
                "Clip unavailable",
                "This notebook entry belongs to a local analysis that is unavailable in this workspace.",
              );
            m = match;
            start = 0;
            end = m.duration;
            t = r.seconds;
            spotGroup.clear();
            r.tracks.forEach((id) => spotGroup.add(id));
            selection = r.tracks[0] || r.selection;
            layer = r.layer || "Position";
            opts.spot = !!selection;
            nav("Film Room");
          }),
      );
    $("noteList")
      .querySelectorAll("[data-remove]")
      .forEach(
        (b) =>
          (b.onclick = () => {
            dialog(
              "Delete this moment?",
              bt("Delete saved moment", "confirmDelete"),
            );
            act("confirmDelete", () => {
              if (persistNote(rows.filter((n) => n.id !== b.dataset.remove))) {
                $("dialog").close();
                render();
              }
            });
          }),
      );
  }
  act("groupFilter", show, "change");
  act("goBook", () => nav("Film Room"));
  act("exportNotes", () => {
    const url = URL.createObjectURL(
      new Blob(
        [
          JSON.stringify(
            rows.filter(
              (r) =>
                $("groupFilter").value === "All groups" ||
                r.group === $("groupFilter").value,
            ),
            null,
            2,
          ),
        ],
        { type: "application/json" },
      ),
    );
    const a = document.createElement("a");
    a.href = url;
    a.download = "pitchvision-notebook.json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 2000);
  });
  show();
}
