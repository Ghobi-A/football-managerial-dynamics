// Renders the case file from aggregate-only JSON. No external libraries.
const NS = "http://www.w3.org/2000/svg";
const BLOCKS = { amorim_2526: "Amorim 25/26", carrick_2526: "Carrick 25/26", carrick_2627: "Carrick 26/27" };
const PHASES = {
  outgoing_baseline: "Amorim", incoming_1_5: "C 1–5", incoming_6_10: "C 6–10",
  incoming_11_plus: "C 11–17", post_preseason_1_7: "C 26/27 1–7", post_preseason_8_plus: "C 26/27 8–10",
};
const ZONES = ["six_yard", "central_box", "wide_box", "outside_box"];
const ZONE_LABEL = { six_yard: "Six-yard box", central_box: "Central box", wide_box: "Wide box", outside_box: "Outside box" };
const fmt = (v, d = 2) => (v >= 0 ? "+" : "") + Number(v).toFixed(d);
const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
const $ = (id) => document.getElementById(id);

function svg(tag, attrs = {}, parent) {
  const el = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v);
  if (parent) parent.appendChild(el);
  return el;
}
function text(parent, x, y, value, anchor = "start") {
  const el = svg("text", { x, y, "text-anchor": anchor }, parent);
  el.textContent = value;
  return el;
}
function canvas(id, w, h) {
  const root = svg("svg", { viewBox: `0 0 ${w} ${h}`, focusable: "false" });
  $(id).replaceChildren(root);
  return root;
}
function toggle(id, options, onSelect, initial) {
  const el = $(id);
  el.innerHTML = Object.entries(options).map(([k, v]) => `<button type="button" data-k="${k}" aria-pressed="false">${v}</button>`).join("");
  const select = (k) => {
    el.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.k === k)));
    onSelect(k);
  };
  el.querySelectorAll("button").forEach((b) => b.addEventListener("click", () => select(b.dataset.k)));
  select(initial);
}

function verdicts() {
  const items = [
    ["Supported", "Results ran ahead of chances", "+12.7 points over expected in 17 matches, and about +0.7 goals a match from finishing and saves.", ""],
    ["Real, then lost", "Carrick tightened the defence", "Chances conceded fell from 1.32 to 1.15 a match in 2025/26, then rose to 1.64 after preseason.", "mixed"],
    ["Continuity, not proof", "Physical output carried over", "The same players' running was equivalent to Amorim-era levels in 2025/26. Fitness itself is not measured.", "mixed"],
    ["Not found", "Delayed physical decline", "No decline was detected. The 2026/27 estimate is too wide to rule a small one out.", "no"],
  ];
  $("verdicts").innerHTML = items
    .map(([tag, h, p, cls]) => `<div class="verdict ${cls}"><span class="tag">${tag}</span><h3>${h}</h3><p>${p}</p></div>`).join("");
}

function phaseChart(phases) {
  const keys = Object.keys(PHASES), w = 720, h = 260, pad = 36, bw = (w - pad * 2) / keys.length;
  const root = canvas("phase-chart", w, h), y = (v) => h - pad - (v / 3) * (h - pad * 2);
  [0, 1, 2, 3].forEach((t) => { svg("line", { x1: pad, x2: w - 8, y1: y(t), y2: y(t), stroke: css("--rule") }, root); text(root, 4, y(t) + 4, t); });
  keys.forEach((k, i) => {
    const p = phases[k], x = pad + i * bw + bw * 0.2, width = bw * 0.6;
    const bar = svg("rect", { x, width, y: y(p.points.mean), height: y(0) - y(p.points.mean), fill: k === "outgoing_baseline" ? css("--calm") : css("--signal"), opacity: 0.85 }, root);
    svg("title", {}, bar).textContent = `${PHASES[k]}: ${p.points.mean.toFixed(2)} points, ${p.xpts.mean.toFixed(2)} expected`;
    svg("line", { x1: x - 4, x2: x + width + 4, y1: y(p.xpts.mean), y2: y(p.xpts.mean), stroke: css("--ink"), "stroke-width": 3 }, root);
    text(root, x + width / 2, h - 12, `${PHASES[k]} (${p.matches})`, "middle");
    text(root, x + width / 2, Math.min(y(p.points.mean), y(p.xpts.mean)) - 6, fmt(p.points_minus_xpts.mean), "middle");
  });
}

function decompTable(d) {
  const rows = [
    ["Chances created (npxG)", "att_npxg"], ["Shot placement", "att_placement"], ["Conversion", "att_conversion"],
    ["Chances conceded (npxGA)", "def_npxg"], ["Goals prevented (keeper)", "gk_goals_prevented"], ["Goals scored", "goals_for"],
  ];
  const per = (b, k) => (k.startsWith("goals") ? d[b][k] : d[b][k]);
  $("decomp").insertAdjacentHTML("beforeend", `<thead><tr><th scope="col"></th>${Object.values(BLOCKS).map((b) => `<th scope="col">${b}</th>`).join("")}</tr></thead><tbody>${rows
    .map(([label, k]) => `<tr><th scope="row">${label}</th>${Object.keys(BLOCKS).map((b) => `<td>${per(b, k).toFixed(2)}</td>`).join("")}</tr>`).join("")}</tbody>`);
}

function transitions(list) {
  const sorted = [...list].sort((a, b) => b.bounce_points_minus_xpts - a.bounce_points_minus_xpts);
  const w = 480, rowH = 22, h = sorted.length * rowH + 20, x = (v) => 300 + v * 160;
  const root = canvas("transitions", w, h);
  svg("line", { x1: x(0), x2: x(0), y1: 0, y2: h - 10, stroke: css("--ink-soft") }, root);
  sorted.forEach((t, i) => {
    const y = 8 + i * rowH, v = t.bounce_points_minus_xpts, utd = t.team === "Manchester United";
    svg("rect", { x: Math.min(x(0), x(v)), y, width: Math.abs(x(v) - x(0)), height: rowH - 5, fill: utd ? css("--signal") : css("--calm"), opacity: utd ? 1 : 0.55 }, root);
    text(root, 4, y + 12, `${t.team.replace(" Hotspur", "").replace(" Wanderers", "").replace("Manchester", "Man").replace("Nottingham", "Nott'm")} → ${t.incoming.split(" ").slice(-1)[0]}`);
    text(root, x(v) + (v >= 0 ? 4 : -4), y + 10, fmt(v), v >= 0 ? "start" : "end");
  });
  const mean = list.reduce((s, t) => s + t.bounce_points_minus_xpts, 0) / list.length;
  $("tr-mean").textContent = fmt(mean);
}

function systems(phases, d, spatial) {
  const amorim = ["outgoing_baseline"], c1 = ["incoming_1_5", "incoming_6_10", "incoming_11_plus"], c2 = ["post_preseason_1_7", "post_preseason_8_plus"];
  const wmean = (keys, m) => keys.reduce((s, k) => s + phases[k][m].mean * phases[k].matches, 0) / keys.reduce((s, k) => s + phases[k].matches, 0);
  const rows = [
    ["Chances created (npxG)", Object.keys(BLOCKS).map((b) => d[b].att_npxg), "high"],
    ["Chances conceded (npxGA)", Object.keys(BLOCKS).map((b) => d[b].def_npxg), "low"],
    ["Opponent-adjusted xG difference", [amorim, c1, c2].map((k) => wmean(k, "xgd_adj")), "high"],
    ["Central-box xG conceded", Object.keys(BLOCKS).map((b) => spatial.blocks[b].defence.central_box.xg_pm), "low"],
    ["Outside-box share of own shots", Object.keys(BLOCKS).map((b) => spatial.blocks[b].attack.outside_box.shot_share), "low"],
    ["Finishing (placement + conversion)", Object.keys(BLOCKS).map((b) => d[b].att_placement + d[b].att_conversion), "high"],
    ["Goals prevented by keeper", Object.keys(BLOCKS).map((b) => d[b].gk_goals_prevented), "high"],
    ["Points minus expected points", [amorim, c1, c2].map((k) => wmean(k, "points_minus_xpts")), "high"],
  ];
  $("systems-body").innerHTML = rows.map(([label, vals, dir]) => {
    const best = dir === "high" ? Math.max(...vals) : Math.min(...vals), worst = dir === "high" ? Math.min(...vals) : Math.max(...vals);
    return `<tr><th scope="row">${label}</th>${vals.map((v) => `<td class="${v === best ? "best" : v === worst ? "worst" : ""}">${v.toFixed(2)}</td>`).join("")}</tr>`;
  }).join("");
}

function forest(phys, bound) {
  const model = phys.player_model_pre_match_controls, rob = phys.robustness;
  const w = 720, h = 150, x = (v) => 360 + v * 800, root = canvas("forest", w, h);
  svg("rect", { x: x(-bound), width: x(bound) - x(-bound), y: 10, height: h - 40, fill: css("--band") }, root);
  svg("line", { x1: x(0), x2: x(0), y1: 10, y2: h - 30, stroke: css("--ink-soft"), "stroke-dasharray": "3 3" }, root);
  [-0.4, -0.2, 0, 0.2, 0.4].forEach((t) => text(root, x(t), h - 12, t.toFixed(1), "middle"));
  const notes = [];
  ["carrick_2526", "carrick_2627"].forEach((k, i) => {
    const m = model[k], cl = rob[`cluster_bootstrap_${k}`].ci95, cy = 45 + i * 45;
    svg("line", { x1: x(cl[0]), x2: x(cl[1]), y1: cy, y2: cy, stroke: css("--ink-soft"), "stroke-width": 1.5 }, root);
    svg("line", { x1: x(m.ci95[0]), x2: x(m.ci95[1]), y1: cy, y2: cy, stroke: css("--ink"), "stroke-width": 5 }, root);
    svg("circle", { cx: x(m.estimate), cy, r: 6, fill: css("--signal") }, root);
    text(root, 8, cy - 10, `${BLOCKS[k]}  ${fmt(m.estimate)} SD`);
    const inside = cl[0] > -bound && cl[1] < bound;
    notes.push(`${BLOCKS[k]}: ${inside ? "inside" : "not inside"} ±${bound} SD when matches are resampled (${cl[0].toFixed(2)} to ${cl[1].toFixed(2)})`);
  });
  $("forest-note").textContent = `${notes.join(". ")}. Based on 395 starts by 23 players, controlled for position, venue and opponent.`;
}

function pitchView(spatial, side, block) {
  const b = spatial.blocks[block], data = b[side === "attack" ? "attack" : "defence"];
  const league = spatial.league_zone_xg_pm;
  const ratio = (z) => (league ? data[z].xg_pm / league[z] : side === "defence" ? b.vulnerability_vs_league[z] : null);
  const root = canvas("pitch", 340, 300), sx = (v) => (v - 60) * 7.5, sy = (v) => 8 + v * 4.2;
  const colour = side === "attack" ? "29,78,110" : "194,65,12";
  const shade = (r) => (r == null ? css("--card") : `rgba(${colour},${Math.min(0.85, Math.max(0.08, (r - 0.5) * 0.7))})`);
  const rect = (x0, x1, y0, y1, z) => {
    const r = svg("rect", { x: sx(x0), width: sx(x1) - sx(x0), y: sy(y0), height: sy(y1) - sy(y0), fill: shade(ratio(z)), stroke: css("--rule"), tabindex: 0 }, root);
    svg("title", {}, r).textContent = `${ZONE_LABEL[z]}: ${data[z].shots_pm.toFixed(1)} shots, ${data[z].xg_pm.toFixed(2)} xG a match`;
  };
  rect(60, 88.5, 0, 68, "outside_box"); rect(88.5, 105, 13.84, 24.84, "wide_box"); rect(88.5, 105, 43.16, 54.16, "wide_box");
  rect(88.5, 99.5, 24.84, 43.16, "central_box"); rect(99.5, 105, 24.84, 43.16, "six_yard");
  const lab = (x, y, z) => { const r = ratio(z); text(root, sx(x), sy(y), r == null ? "" : `${r.toFixed(2)}×`, "middle"); };
  lab(74, 34, "outside_box"); lab(96.7, 19.5, "wide_box"); lab(94, 34, "central_box"); lab(102.2, 30, "six_yard");
  svg("line", { x1: sx(105), x2: sx(105), y1: sy(30.34), y2: sy(37.66), stroke: css("--ink"), "stroke-width": 5 }, root);
  $("zone-table").innerHTML = `<caption class="sr-only">Zones</caption><thead><tr><th scope="col">Zone</th><th scope="col">Shots / match</th><th scope="col">Share</th><th scope="col">xG / match</th><th scope="col">xG / shot</th></tr></thead><tbody>${ZONES
    .map((z) => `<tr><th scope="row">${ZONE_LABEL[z]}</th><td>${data[z].shots_pm.toFixed(2)}</td><td>${Math.round(data[z].shot_share * 100)}%</td><td>${data[z].xg_pm.toFixed(2)}</td><td>${(data[z].xg_per_shot ?? 0).toFixed(2)}</td></tr>`).join("")}</tbody>`;
}

function shotSection(spatial) {
  let side = "defence", block = "carrick_2627";
  toggle("side-toggle", { attack: "Our shots", defence: "Shots conceded" }, (k) => { side = k; pitchView(spatial, side, block); }, side);
  toggle("block-toggle", BLOCKS, (k) => { block = k; pitchView(spatial, side, block); }, block);
}

function simulator(grid, scenarios) {
  const centralSteps = [...new Set(grid.map((g) => g.central_factor))], selectSteps = [...new Set(grid.map((g) => g.selection_level))];
  const c = $("central"), s = $("select");
  c.max = centralSteps.length - 1; s.max = selectSteps.length - 1;
  const update = () => {
    const cf = centralSteps[c.value], sl = selectSteps[s.value];
    const g = grid.find((r) => r.central_factor === cf && r.selection_level === sl);
    const centralText = cf === 1 ? "as now" : `${Math.round((1 - cf) * 100)}% fewer`;
    $("central-out").textContent = centralText;
    c.setAttribute("aria-valuetext", centralText);
    $("select-out").textContent = ["none", "halfway", "all the way"][s.value];
    s.setAttribute("aria-valuetext", $("select-out").textContent);
    $("gain").textContent = fmt(g.xpts_per_season_gain, 1);
    $("gain-ci").textContent = `Projection range ${g.ci95[0].toFixed(1)} to ${g.ci95[1].toFixed(1)} (match-to-match variation in ${g.matches} matches).`;
  };
  c.addEventListener("input", update); s.addEventListener("input", update); update();
  document.querySelectorAll("[data-scn]").forEach((td) => {
    const r = scenarios[td.dataset.scn];
    td.textContent = `${fmt(r.xpts_per_season_gain, 1)} xPts a season (range ${r.ci95[0].toFixed(1)} to ${r.ci95[1].toFixed(1)})`;
  });
}

function bench(b, ci, rel) {
  const label = { market: "Market (no margin)", elo_logit: "Elo", logistic: "Logistic", dixon_coles: "Dixon-Coles", poisson: "Poisson", lightgbm: "LightGBM", base_rate: "Base rate" };
  const rows = Object.entries(b).sort((p, q) => p[1].log_loss - q[1].log_loss);
  $("bench").insertAdjacentHTML("beforeend", `<thead><tr><th scope="col">Model</th><th scope="col">Log loss</th><th scope="col">Brier</th><th scope="col">Gap to market (95%)</th></tr></thead><tbody>${rows
    .map(([k, v]) => `<tr><th scope="row">${label[k] ?? k}</th><td>${v.log_loss.toFixed(3)}</td><td>${v.brier.toFixed(3)}</td><td>${ci[k] ? `${ci[k][0].toFixed(3)} to ${ci[k][1].toFixed(3)}` : "—"}</td></tr>`).join("")}</tbody>`);
  const w = 300, h = 220, pad = 30, root = canvas("calibration", w, h);
  const x = (v) => pad + v * (w - pad - 10) / 0.8, y = (v) => h - pad - v * (h - pad - 10) / 0.8;
  svg("line", { x1: x(0), y1: y(0), x2: x(0.8), y2: y(0.8), stroke: css("--rule") }, root);
  [0, 0.4, 0.8].forEach((t) => { text(root, x(t), h - 10, t.toFixed(1), "middle"); text(root, 4, y(t) + 4, t.toFixed(1)); });
  [["market", css("--ink")], ["elo_logit", css("--calm")], ["lightgbm", css("--signal")]].forEach(([k, colour], i) => {
    const pts = rel[k].home;
    svg("polyline", { points: pts.map(([p, o]) => `${x(p)},${y(o)}`).join(" "), fill: "none", stroke: colour, "stroke-width": 2 }, root);
    text(root, w - 8, 16 + i * 14, label[k], "end").setAttribute("fill", colour);
  });
}

function halfLife(h) {
  const w = 340, ht = 200, root = canvas("halflife", w, ht);
  const x = (i) => 30 + (i / (h.grid_days.length - 1)) * (w - 40), y = (v) => 20 + (-v / 4) * (ht - 50);
  svg("line", { x1: 30, x2: w - 10, y1: y(-1.92), y2: y(-1.92), stroke: css("--signal"), "stroke-dasharray": "4 3" }, root);
  svg("polyline", { points: h.profile_loglik.map((v, i) => `${x(i)},${y(Math.max(v, -4))}`).join(" "), fill: "none", stroke: css("--calm"), "stroke-width": 2 }, root);
  h.grid_days.forEach((d, i) => { if (i % 2 === 0) text(root, x(i), ht - 6, `${d}d`, "middle"); });
}

const PRESS = {
  opp_pass_completion: ["Opponents' pass completion", "higher means less pressure on the ball"],
  ppda_proxy: ["PPDA (proxy)", "higher means less pressing"],
  high_speed_m: ["High-speed running", "running plus sprinting distance"],
  sprint_count: ["Sprints", "number of sprints"],
};

function pressChart(f, metric) {
  const blocks = f.block_means[metric], keys = Object.keys(blocks), w = 720, h = 240, pad = 40;
  const lo = -2, hi = 2, root = canvas("press-chart", w, h), y = (v) => pad / 2 + ((hi - v) / (hi - lo)) * (h - pad * 1.5);
  const bw = (w - pad) / keys.length;
  [-2, -1, 0, 1, 2].forEach((t) => { svg("line", { x1: pad, x2: w - 4, y1: y(t), y2: y(t), stroke: t === 0 ? css("--ink-soft") : css("--rule") }, root); text(root, 4, y(t) + 4, t); });
  keys.forEach((k, i) => {
    const b = blocks[k], cx = pad + bw * i + bw / 2;
    svg("line", { x1: cx, x2: cx, y1: y(Math.min(hi, b.ci95[1])), y2: y(Math.max(lo, b.ci95[0])), stroke: css("--ink-soft"), "stroke-width": 2 }, root);
    const dot = svg("circle", { cx, cy: y(b.mean), r: 7, fill: i === 0 ? css("--calm") : css("--signal") }, root);
    svg("title", {}, dot).textContent = `${k}: ${fmt(b.mean)} SD (${b.n} matches)`;
    text(root, cx, h - 8, k.replace("Carrick", "C"), "middle");
    text(root, cx + 10, y(b.mean) + 4, fmt(b.mean));
  });
  const s = f.step_changes[metric].amorim_to_carrick_2526;
  $("press-note").textContent = `${PRESS[metric][0]} (${PRESS[metric][1]}). Amorim to Carrick 2025/26: ${fmt(s.difference)} SD, interval ${s.ci95[0].toFixed(2)} to ${s.ci95[1].toFixed(2)}, permutation p = ${s.p_permutation.toFixed(3)}.`;
}

function render(d, rerender = false) {
  if (rerender) { ["decomp", "bench"].forEach((id) => $(id).replaceChildren()); }
  verdicts(); phaseChart(d.phases); decompTable(d.validation.decomposition_per_match);
  transitions(d.transitions); systems(d.phases, d.validation.decomposition_per_match, d.spatial);
  toggle("bound-toggle", { "0.1": "±0.1 SD", "0.2": "±0.2 SD (pre-set)", "0.3": "±0.3 SD" }, (k) => forest(d.physical, Number(k)), "0.2");
  if (d.falloff) toggle("press-toggle", Object.fromEntries(Object.entries(PRESS).map(([k, v]) => [k, v[0]])), (k) => pressChart(d.falloff, k), "opp_pass_completion");
  shotSection(d.spatial); simulator(d.scenario_grid, d.scenarios);
  if (d.benchmark) bench(d.benchmark, d.benchmark_ci, d.benchmark_reliability);
  halfLife(d.half_life);
}

fetch("data/case_study.json")
  .then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); })
  .then((d) => { render(d); document.addEventListener("themechange", () => render(d, true)); $("status").remove(); document.querySelector("main").setAttribute("aria-busy", "false"); })
  .catch((e) => { $("status").textContent = `Could not load the data (${e.message}). Run the export pipeline first.`; $("status").classList.add("error"); });
