// Renders the case file from aggregate-only JSON. No external libraries.
const NS = "http://www.w3.org/2000/svg";
const BLOCKS = { amorim_2526: "Amorim 25/26", carrick_2526: "Carrick 25/26", carrick_2627: "Carrick 26/27" };
const PHASES = {
  outgoing_baseline: "Amorim", incoming_1_5: "C 1–5", incoming_6_10: "C 6–10",
  incoming_11_plus: "C 11–17", post_preseason_1_7: "C 26/27 1–7", post_preseason_8_plus: "C 26/27 8–10",
};
const ZONES = ["six_yard", "central_box", "wide_box", "outside_box"];
const ZONE_LABEL = { six_yard: "Six-yard", central_box: "Central box", wide_box: "Wide box", outside_box: "Outside box" };
const fmt = (v, d = 2) => (v >= 0 ? "+" : "") + Number(v).toFixed(d);
const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();

function svg(tag, attrs = {}, parent) {
  const el = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v);
  if (parent) parent.appendChild(el);
  return el;
}

function canvas(id, w, h) {
  const root = svg("svg", { viewBox: `0 0 ${w} ${h}`, role: "img" });
  document.getElementById(id).replaceChildren(root);
  return root;
}

function verdicts() {
  const items = [
    ["Supported", "Results ran ahead of chances", "+12.7 points over expected in 17 matches; a 0.3% replay probability.", ""],
    ["Real, then lost", "Carrick improved chance prevention", "npxGA fell from 1.32 to 1.15 under the back four in 2025/26, then rose to 1.64 after preseason.", "mixed"],
    ["Consistent, not proven", "Physical output carried over", "Same-player output was within ±0.2 SD of Amorim-era levels. Fitness itself was not measured.", "mixed"],
    ["Not supported", "Delayed physical decline", "No decline in either Carrick season. The fade was defensive and positional.", "no"],
  ];
  document.getElementById("verdicts").innerHTML = items
    .map(([tag, h, p, cls]) => `<div class="verdict ${cls}"><span class="tag">${tag}</span><h4>${h}</h4><p>${p}</p></div>`)
    .join("");
}

function phaseChart(phases) {
  const keys = Object.keys(PHASES), w = 720, h = 260, pad = 36, bw = (w - pad * 2) / keys.length;
  const root = canvas("phase-chart", w, h), y = (v) => h - pad - (v / 3) * (h - pad * 2);
  [0, 1, 2, 3].forEach((t) => {
    svg("line", { x1: pad, x2: w - 8, y1: y(t), y2: y(t), stroke: css("--rule") }, root);
    svg("text", { x: 4, y: y(t) + 4 }, root).textContent = t;
  });
  keys.forEach((k, i) => {
    const p = phases[k], x = pad + i * bw + bw * 0.2, width = bw * 0.6;
    svg("rect", { x, width, y: y(p.points.mean), height: y(0) - y(p.points.mean), fill: k === "outgoing_baseline" ? css("--calm") : css("--signal"), opacity: 0.85 }, root);
    svg("line", { x1: x - 4, x2: x + width + 4, y1: y(p.xpts.mean), y2: y(p.xpts.mean), stroke: css("--ink"), "stroke-width": 3 }, root);
    svg("text", { x: x + width / 2, y: h - 12, "text-anchor": "middle" }, root).textContent = `${PHASES[k]} (${p.matches})`;
    svg("text", { x: x + width / 2, y: y(p.points.mean) - 6, "text-anchor": "middle" }, root).textContent = fmt(p.points_minus_xpts.mean);
  });
}

function decompTable(d) {
  const rows = [
    ["Chances created (npxG)", "att_npxg"], ["Shot placement", "att_placement"], ["Conversion", "att_conversion"],
    ["Chances conceded (npxGA)", "def_npxg"], ["Goals prevented (GK)", "gk_goals_prevented"],
  ];
  const head = `<thead><tr><th></th>${Object.values(BLOCKS).map((b) => `<th>${b}</th>`).join("")}</tr></thead>`;
  const body = rows.map(([label, k]) => `<tr><td>${label}</td>${Object.keys(BLOCKS).map((b) => `<td>${d[b][k].toFixed(2)}</td>`).join("")}</tr>`).join("");
  document.getElementById("decomp").innerHTML = head + `<tbody>${body}</tbody>`;
}

function forest(model) {
  const w = 720, h = 140, x = (v) => 360 + v * 900;
  const root = canvas("forest", w, h);
  svg("rect", { x: x(-0.2), width: x(0.2) - x(-0.2), y: 10, height: h - 40, fill: css("--band") }, root);
  svg("line", { x1: x(0), x2: x(0), y1: 10, y2: h - 30, stroke: css("--ink-soft"), "stroke-dasharray": "3 3" }, root);
  [-0.3, -0.2, -0.1, 0, 0.1, 0.2, 0.3].forEach((t) => (svg("text", { x: x(t), y: h - 12, "text-anchor": "middle" }, root).textContent = t.toFixed(1)));
  ["carrick_2526", "carrick_2627"].forEach((k, i) => {
    const m = model[k], cy = 40 + i * 45;
    svg("line", { x1: x(m.ci95[0]), x2: x(m.ci95[1]), y1: cy, y2: cy, stroke: css("--ink"), "stroke-width": 2 }, root);
    svg("circle", { cx: x(m.estimate), cy, r: 6, fill: css("--signal") }, root);
    svg("text", { x: 8, y: cy + 4 }, root).textContent = `${BLOCKS[k]}  ${fmt(m.estimate)} SD`;
  });
}

function pitch(block, spatial) {
  const root = canvas("pitch-def", 340, 300), sx = (v) => (v - 60) * 7.5, sy = (v) => 8 + v * 4.2;
  const vul = spatial.blocks[block].vulnerability_vs_league;
  const shade = (r) => `rgba(194,65,12,${Math.min(0.85, Math.max(0.08, (r - 0.5) * 0.7))})`;
  const rect = (x0, x1, y0, y1, z) => {
    svg("rect", { x: sx(x0), width: sx(x1) - sx(x0), y: sy(y0), height: sy(y1) - sy(y0), fill: shade(vul[z]), stroke: css("--rule") }, root);
  };
  rect(60, 88.5, 0, 68, "outside_box");
  rect(88.5, 105, 13.84, 24.84, "wide_box");
  rect(88.5, 105, 43.16, 54.16, "wide_box");
  rect(88.5, 99.5, 24.84, 43.16, "central_box");
  rect(99.5, 105, 24.84, 43.16, "six_yard");
  const label = (x, y, z) => (svg("text", { x: sx(x), y: sy(y), "text-anchor": "middle" }, root).textContent = `${vul[z].toFixed(2)}×`);
  label(74, 34, "outside_box"); label(96.7, 19.5, "wide_box"); label(94, 34, "central_box"); label(102.2, 34, "six_yard");
  svg("line", { x1: sx(105), x2: sx(105), y1: sy(30.34), y2: sy(37.66), stroke: css("--ink"), "stroke-width": 5 }, root);
}

function attackMix(block, spatial) {
  const root = canvas("attack-mix", 340, 220), a = spatial.blocks[block].attack, base = spatial.blocks.amorim_2526.attack;
  ZONES.forEach((z, i) => {
    const y = 20 + i * 48, wv = a[z].shot_share * 400;
    svg("text", { x: 0, y: y + 14 }, root).textContent = ZONE_LABEL[z];
    svg("rect", { x: 100, y, width: wv, height: 22, fill: css("--calm") }, root);
    svg("line", { x1: 100 + base[z].shot_share * 400, x2: 100 + base[z].shot_share * 400, y1: y - 3, y2: y + 25, stroke: css("--signal"), "stroke-width": 2 }, root);
    svg("text", { x: 106 + wv, y: y + 15 }, root).textContent = `${Math.round(a[z].shot_share * 100)}%`;
  });
}

function diagTable(spatial) {
  const metrics = [
    ["Central-box xGA / match", (b) => b.defence.central_box.xg_pm],
    ["Central-box xG per shot conceded", (b) => b.defence.central_box.xg_per_shot],
    ["Late (76'+) central xG / shot conceded", (b) => b.defence_late.central_box.xg_per_shot],
    ["Outside-box share of own shots", (b) => b.attack.outside_box.shot_share],
    ["Own central-box shots / match", (b) => b.attack.central_box.shots_pm],
  ];
  const head = `<thead><tr><th></th>${Object.values(BLOCKS).map((b) => `<th>${b}</th>`).join("")}</tr></thead>`;
  const body = metrics.map(([l, f]) => `<tr><td>${l}</td>${Object.keys(BLOCKS).map((k) => `<td>${(f(spatial.blocks[k]) ?? 0).toFixed(2)}</td>`).join("")}</tr>`).join("");
  document.getElementById("diag-table").innerHTML = head + `<tbody>${body}</tbody>`;
}

function blockToggle(spatial) {
  const el = document.getElementById("block-toggle");
  const select = (k) => {
    el.querySelectorAll("button").forEach((b) => b.setAttribute("aria-selected", b.dataset.k === k));
    pitch(k, spatial); attackMix(k, spatial);
  };
  el.innerHTML = Object.entries(BLOCKS).map(([k, v]) => `<button role="tab" data-k="${k}">${v}</button>`).join("");
  el.querySelectorAll("button").forEach((b) => b.addEventListener("click", () => select(b.dataset.k)));
  select("carrick_2627");
}

function simulator(grid, scenarios) {
  const centralSteps = [...new Set(grid.map((g) => g.central_factor))], selectSteps = [...new Set(grid.map((g) => g.selection_level))];
  const c = document.getElementById("central"), s = document.getElementById("select");
  const update = () => {
    const cf = centralSteps[c.value], sl = selectSteps[s.value];
    const g = grid.find((r) => r.central_factor === cf && r.selection_level === sl);
    document.getElementById("central-out").textContent = cf === 1 ? "as now" : `−${Math.round((1 - cf) * 100)}%`;
    document.getElementById("select-out").textContent = ["none", "halfway", "fully"][s.value];
    document.getElementById("gain").textContent = fmt(g.xpts_per_season_gain, 1);
    document.getElementById("gain-ci").textContent = `Match-resampling interval ${g.ci95[0].toFixed(1)} to ${g.ci95[1].toFixed(1)}; ${g.matches} matches.`;
  };
  c.max = centralSteps.length - 1; s.max = selectSteps.length - 1;
  c.addEventListener("input", update); s.addEventListener("input", update); update();
  document.querySelectorAll("[data-scn]").forEach((td) => {
    const r = scenarios[td.dataset.scn];
    td.textContent = `${fmt(r.xpts_per_season_gain, 1)} xPts [${r.ci95[0].toFixed(1)}, ${r.ci95[1].toFixed(1)}]`;
  });
}

function halfLife(h) {
  const w = 340, ht = 200, root = canvas("halflife", w, ht);
  const x = (i) => 30 + (i / (h.grid_days.length - 1)) * (w - 40), y = (v) => 20 + (-v / 4) * (ht - 50);
  svg("line", { x1: 30, x2: w - 10, y1: y(-1.92), y2: y(-1.92), stroke: css("--signal"), "stroke-dasharray": "4 3" }, root);
  svg("polyline", { points: h.profile_loglik.map((v, i) => `${x(i)},${y(Math.max(v, -4))}`).join(" "), fill: "none", stroke: css("--calm"), "stroke-width": 2 }, root);
  h.grid_days.forEach((d, i) => { if (i % 2 === 0) svg("text", { x: x(i), y: ht - 6, "text-anchor": "middle" }, root).textContent = `${d}d`; });
}

function bench(b) {
  if (!b) return;
  const rows = Object.entries(b).sort((p, q) => p[1].log_loss - q[1].log_loss);
  document.getElementById("bench").innerHTML = `<thead><tr><th>Model</th><th>Log loss</th><th>Brier</th></tr></thead><tbody>${rows
    .map(([k, v]) => `<tr><td>${k.replace("_", " ")}</td><td>${v.log_loss.toFixed(3)}</td><td>${v.brier.toFixed(3)}</td></tr>`).join("")}</tbody>`;
}

fetch("data/case_study.json")
  .then((r) => r.json())
  .then((d) => {
    verdicts(); phaseChart(d.phases); decompTable(d.validation.decomposition_per_match);
    forest(d.physical.player_model_pre_match_controls); blockToggle(d.spatial); diagTable(d.spatial);
    simulator(d.scenario_grid, d.scenarios); halfLife(d.half_life); bench(d.benchmark);
  })
  .catch(() => { document.querySelector("main").insertAdjacentHTML("afterbegin", "<p class='note'>Data file not found. Run the export pipeline first.</p>"); });
