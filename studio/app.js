import { twin } from "./twin.js";
const $ = (id) => document.getElementById(id);
const icons = {
  table: "M3 4h18v16H3zM3 10h18M3 15h18M10 10v10",
  save: "M12 3v12M7 10l5 5 5-5M4 15v5h16v-5",
  fit: "M9 3H3v6M15 3h6v6M9 21H3v-6M15 21h6v-6M8 12a4 4 0 1 0 8 0a4 4 0 1 0-8 0",
  expand: "M14 4h6v6M20 4l-7 7M10 20H4v-6M4 20l7-7",
  reset: "M4 4v6h6M4 10a8.5 8.5 0 1 1 1 7",
  tune: "M3 7h6M13 7h8M9 4v6h4V4zM21 17h-6M11 17H3M11 14h4v6h-4z",
  play: "M6 4v16l13-8z",
  pause: "M6 4h4v16H6zM14 4h4v16h-4z",
  ok: "M9 12l2 2 5-5M3 12a9 9 0 1 0 18 0a9 9 0 1 0-18 0",
  wait: "M12 7v5l3 2M3 12a9 9 0 1 0 18 0a9 9 0 1 0-18 0",
  alert: "M12 3l10 18H2zM12 10v4m0 3v.2",
};
const icon = (k) =>
  '<svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="' +
  (["play", "pause"].includes(k) ? "currentColor" : "none") +
  '" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round"><path d="' +
  icons[k] +
  '"/></svg>';
for (const e of document.querySelectorAll("[data-i]"))
  e.outerHTML = icon(e.dataset.i);
const desc = {
  nominal: "Seat the plug and confirm the latch with a controlled pull.",
  partial:
    "The terminals conduct before the housing locks. Check the seating depth.",
  offset:
    "The plug starts off axis. Watch for a withdrawal and a second attempt.",
  block: "An obstruction stops the plug before the contacts meet.",
  broken: "A click is audible, but the latch cannot retain the plug.",
  drag: "Increasing insertion resistance tests the axial force cutoff.",
  mute: "Background noise masks the latch impulse. Check the remaining evidence.",
};
const summary = BENCH;
async function init() {
  const bytes = Uint8Array.from(atob($("records").textContent), (v) =>
    v.charCodeAt(0),
  );
  const data = await new Response(
    new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip")),
  ).json();
  let sim;
  try {
    sim = twin($("scene"), data);
  } catch (e) {
    console.error(e);
    $("fail").hidden = false;
  }
  let clip,
    frames,
    pos = 0,
    playing = false,
    prev = 0,
    cursor = -1;
  const scenario = $("scenario"),
    slider = $("scrub");
  const fmt = (n) => n.toFixed(2);
  for (const [id, c] of Object.entries(data.cases))
    scenario.add(new Option(c.title, id));
  function rewind(c) {
    clip = c;
    frames = c.frames;
    pos = 0;
    cursor = -1;
    $("seed").textContent = "Seed " + clip.seed;
    $("desc").textContent = desc[clip.case];
    slider.max = frames.length - 1;
    play(false);
    render();
  }
  function play(on) {
    playing = on;
    prev = performance.now();
    $("run").innerHTML =
      icon(on ? "pause" : "play") +
      (on
        ? "Pause"
        : pos >= frames.length - 1
          ? "Replay"
          : pos
            ? "Resume"
            : "Run cycle");
  }
  function toggle() {
    if (pos >= frames.length - 1) pos = 0;
    play(!playing);
  }
  $("run").onclick = toggle;
  $("reset").onclick = () => rewind(clip);
  scenario.onchange = () => rewind(data.cases[scenario.value]);
  slider.oninput = () => {
    pos = +slider.value;
    play(false);
    render();
  };
  $("view").onchange = () => sim?.aim($("view").value);
  $("fit").onclick = () => sim?.aim($("view").value);
  $("expand").onclick = () =>
    document.querySelector("main").classList.toggle("big");
  document.addEventListener("keydown", (e) => {
    if (
      e.code === "Space" &&
      !$("modal").open &&
      !/INPUT|BUTTON|SELECT/.test(e.target.tagName)
    ) {
      e.preventDefault();
      toggle();
    }
  });
  document.querySelectorAll("[data-tab]").forEach(
    (el) =>
      (el.onclick = () => {
        document.querySelectorAll("[data-tab]").forEach((b) => {
          b.classList.toggle("active", b === el);
          $(b.dataset.tab).hidden = b !== el;
        });
        cursor = -1;
        render();
      }),
  );
  const plot = $("chart");
  function chart() {
    if (!plot.clientWidth) return;
    const w = plot.clientWidth,
      h = plot.clientHeight,
      r = 2;
    plot.width = w * r;
    plot.height = h * r;
    const ctx = plot.getContext("2d");
    ctx.scale(r, r);
    const x = (i) => 25 + ((w - 39) * i) / (frames.length - 1),
      y = (v) => 8 + ((h - 33) * (30 - v)) / 40;
    ctx.font = "10px monospace";
    function path(pts, c, line = 1) {
      ctx.beginPath();
      for (const [i, j] of pts) ctx.lineTo(i, j);
      ctx.lineWidth = line;
      ctx.strokeStyle = c;
      ctx.stroke();
    }
    ctx.fillStyle = "#9faebb";
    for (const v of [-10, 0, 10, 20, 30]) {
      ctx.fillText(v, 2, y(v) + 3);
      path(
        [
          [25, y(v)],
          [w - 14, y(v)],
        ],
        v === 0 ? "#46505e" : "#2d353f",
      );
    }
    ctx.textAlign = "center";
    for (let t = 0; t < frames.length; t += frames.length > 650 ? 200 : 100)
      ctx.fillText(t / 100 + "s", x(t), h - 4);
    ctx.setLineDash([3, 4]);
    path(
      [
        [25, y(26)],
        [w - 14, y(26)],
      ],
      "#ca7254",
    );
    ctx.setLineDash([]);
    const points = frames.map((f, i) => [x(i), y(f[5])]);
    path(points, "#55616d", 1.35);
    path(points.slice(0, cursor + 1), "#ff8454", 2);
    const [xx, yy] = points[cursor];
    path(
      [
        [xx, 6],
        [xx, h - 23],
      ],
      "#ff865668",
    );
    ctx.beginPath();
    ctx.arc(xx, yy, 3.5, 0, Math.PI * 2);
    ctx.fillStyle = "#ff8759";
    ctx.fill();
  }
  new ResizeObserver(() => {
    if (frames) chart();
  }).observe(plot);
  plot.onclick = (e) => {
    slider.value = Math.round(
      ((e.offsetX - 25) / (plot.clientWidth - 39)) * (frames.length - 1),
    );
    slider.oninput();
  };
  function render() {
    const n = Math.floor(pos);
    const f = frames[n];
    sim?.draw(f);
    if (n === cursor) return;
    cursor = n;
    const [time, phase, attempt, , depth, force, side, , , q, tau] = f;
    const ready = !playing && n === 0;
    $("clock").textContent = fmt(time) + " / " + fmt(frames.at(-1)[0]) + " s";
    $("phase").textContent = ready ? "Ready" : phase;
    $("attempt").textContent = "Attempt 0" + attempt;
    slider.value = n;
    $("depth").textContent = fmt(Math.max(0, depth)) + " mm";
    $("force").textContent = fmt(force);
    $("side").textContent = fmt(side) + " N";
    $("elec").textContent = f[8] ? "Closed" : "Open";
    $("elec").className = f[8] ? "good" : "";
    const history = frames.slice(0, n + 1);
    const clicked = history.some((row) => row[2] === attempt && row[7] > 0.42);
    $("click").textContent = clicked ? "Detected" : "—";
    $("click").className = clicked ? "good" : "";
    const assessed = ["Evaluate", "Accept", "Hold", "Withdraw"].includes(phase);
    const a = clip.attempts[attempt - 1];
    const tag = assessed ? a.action : "pending";
    const verdict = $("state");
    verdict.className = tag === "accept" ? "good" : assessed ? "warn" : "";
    verdict.innerHTML =
      icon(tag === "accept" ? "ok" : assessed ? "alert" : "wait") +
      {
        hold: "Hold for review",
        accept: "Accepted",
        realign: "Retry alignment",
        pending: ready ? "Awaiting cycle" : "Inspecting",
      }[tag];
    $("reason").textContent = assessed
      ? a.reason + " · " + data.cases[a.diagnosis].title
      : ready
        ? "Run the cycle to evaluate this connection."
        : phase === "Verify"
          ? "Measuring slip under a reverse load."
          : "Checking position, force and contact signals.";
    if (!$("signals").hidden) chart();
    if (!$("joints").hidden)
      $("jointlist").innerHTML = data.joints
        .map(
          (j, i) =>
            '<div class="joint"><span>' +
            j +
            "</span><span>" +
            ((q[i] * 180) / Math.PI).toFixed(1) +
            "°</span><span>" +
            fmt(tau[i]) +
            "</span></div>",
        )
        .join("");
    if (!$("events").hidden)
      $("log").innerHTML = history
        .filter(
          (v, i) =>
            i === 0 ||
            v[1] !== history[i - 1][1] ||
            v[8] !== history[i - 1][8] ||
            v[7] > 0.42,
        )
        .reverse()
        .map(
          (v) =>
            '<div class="trace">' +
            fmt(v[0]) +
            "s <strong>" +
            (v[7] > 0.42
              ? "Click impulse"
              : v[1] === "Evaluate"
                ? clip.attempts[v[2] - 1].reason
                : v[1] === "Insert" && v[8]
                  ? "Electrical contact"
                  : v[1]) +
            "</strong> " +
            fmt(v[5]) +
            " N</div>",
        )
        .join("");
  }
  function tick(now) {
    if (playing) {
      pos = Math.min(
        frames.length - 1,
        pos + Math.max(0, now - prev) * 0.1 * Number($("speed").value),
      );
      if (pos >= frames.length - 1) play(false);
    }
    prev = now;
    render();
    requestAnimationFrame(tick);
  }
  function modal(title, html) {
    play(false);
    $("mtitle").textContent = title;
    $("content").innerHTML = html;
    $("modal").showModal();
  }
  $("close").onclick = () => $("modal").close();
  $("results").onclick = () =>
    modal(
      "Synthetic benchmark",
      "<p>50 runs per scenario with varying fit and noise. Diagnosis counts use the first attempt. Accepted counts include recovery.</p><table><tr><th>Scenario</th><th>Identified</th><th>Retried</th><th>Accepted</th></tr>" +
        Object.entries(summary)
          .map(
            ([k, v]) =>
              "<tr><td>" +
              data.cases[k].title +
              "</td><td>" +
              v.correct_diagnosis +
              "</td><td>" +
              v.retried +
              "</td><td>" +
              v.accepted +
              "</td></tr>",
          )
          .join("") +
        "</table><p>Model-generated data only. Hardware performance remains unverified.</p>",
    );
  function save(type, text, ext) {
    const url = URL.createObjectURL(new Blob([text], { type })),
      a = document.createElement("a");
    a.href = url;
    a.download = "forge-" + clip.case + "-" + clip.seed + "." + ext;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 5000);
  }
  $("download").onclick = () => {
    modal(
      "Export cycle",
      "<p>" +
        clip.title +
        " · " +
        frames.length +
        ' frames at 100 Hz</p><button id="json">Full inspection record · JSON</button><button id="csv">Signals and joint history · CSV</button>',
    );
    $("json").onclick = () =>
      save(
        "application/json",
        JSON.stringify({
          joints: data.joints,
          features: data.features,
          ...clip,
        }),
        "json",
      );
    $("csv").onclick = () =>
      save(
        "text/csv",
        [
          [
            "time_s",
            "phase",
            "attempt",
            "gap_mm",
            "depth_mm",
            "axial_N",
            "lateral_N",
            "click",
            "contact",
            ...data.joints.map((k) => k + "_rad"),
            ...data.joints.map((k) => k + "_Nm"),
          ],
          ...frames.map((f) => f.flat()),
        ]
          .map((r) => r.join(","))
          .join("\n"),
        "csv",
      );
  };
  $("tune").onclick = () => {
    const local =
      ["127.0.0.1", "localhost"].includes(location.hostname) &&
      location.port === "8787";
    modal(
      "Cycle setup",
      "<p>Current scenario · " +
        clip.title +
        "</p><p>100 Hz sensing · 26 N axial stop · 6 N lateral stop · 8 N retention target · 1 retry</p>" +
        "<p>Orange shows the elapsed force trace. Gray shows the remaining samples. The dashed line marks the axial stop.</p>" +
        (local
          ? '<form id="form"><div class="setup"><label for="newSeed">Random seed</label><input type="number" min="0" max="999999" required id="newSeed" value="' +
            clip.seed +
            '"><label for="load">Fit and noise scale</label><input id="load" type="number" required min="0.8" max="1.25" step=".01" value="' +
            clip.variation +
            '"></div><button class="primary" id="gen">Simulate new cycle</button><p id="error"></p></form>'
          : "<p>Using the bundled MuJoCo trajectories. To run new seeds and change the fit, start <code>python -m forge.server</code> in the project directory and visit <code>http://127.0.0.1:8787</code>.</p>") +
        '<button id="default">Restore reference run</button>',
    );
    $("default").onclick = () => {
      rewind(data.cases[clip.case]);
      $("modal").close();
    };
    if (local)
      $("form").onsubmit = async (e) => {
        e.preventDefault();
        const gen = $("gen"),
          err = $("error");
        gen.disabled = true;
        gen.textContent = "Solving…";
        try {
          const res = await fetch(
            "/api/run?" +
              new URLSearchParams({
                case: clip.case,
                seed: $("newSeed").value,
                load: $("load").value,
              }),
          );
          if (!res.ok) throw Error();
          const record = await res.json();
          if (gen.isConnected && $("modal").open) {
            rewind(record);
            $("modal").close();
          }
        } catch {
          err.textContent =
            "Could not solve this run. Check the server or choose another seed.";
        } finally {
          gen.disabled = false;
          gen.textContent = "Simulate new cycle";
        }
      };
  };
  rewind(data.cases.nominal);
  requestAnimationFrame(tick);
}
init().catch((e) => {
  $("fail").hidden = false;
  $("fail").textContent = "Cannot load simulation. Use an up-to-date browser.";
  console.error(e);
});
