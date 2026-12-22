const $ = id => document.getElementById(id);
const HINTS = { stock: "Ticker symbol, e.g. AAPL", crypto: "Coin symbol, e.g. BTC", product: "Link to the product page" };
const KINDS = { all: "All", stock: "Stocks", crypto: "Crypto", product: "Products" };
const RANGES = { 1: "1 day", 7: "1 week", 30: "1 month", 90: "3 months", 3650: "All" };
let data = { items: [], events: [] }, tab = "all", openId = null, range = 30, points = [];

function el(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
function svg(tag, attrs, text) { const e = document.createElementNS("http://www.w3.org/2000/svg", tag); for (const k in attrs) e.setAttribute(k, attrs[k]); if (text != null) e.textContent = text; return e; }
function money(v, cur) {
  if (v == null) return "No price";
  const digits = Math.abs(v) >= 1 ? 2 : 6;
  try { return new Intl.NumberFormat(undefined, { style: "currency", currency: cur, minimumFractionDigits: 2, maximumFractionDigits: digits }).format(v); }
  catch { return v.toFixed(digits) + " " + cur; }
}
const when = t => new Date(t * 1000).toLocaleString(undefined, { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" });
async function api(path, body) {
  let r;
  try { r = await fetch("/api/" + path, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {}); }
  catch { throw new Error("Dipperwatch is not running. Start it again, then reload this page."); }
  const out = await r.json();
  if (!r.ok) throw new Error(out.error);
  return out;
}
function say(node, text, err) { node.textContent = text; node.classList.toggle("err", !!err); }

function change(item) {
  const e = el("div", "sub");
  if (item.price == null || !item.previous) return e;
  const pct = (item.price / item.previous - 1) * 100, since = { stock: "today", crypto: "24h", product: "since added" }[item.kind];
  const flat = Math.abs(pct) < 0.005;
  const good = item.kind === "product" ? pct < 0 : pct > 0;  // a cheaper product is good news
  e.append(el("span", flat ? "" : good ? "good" : "bad", flat ? "No change" : `${pct > 0 ? "▲" : "▼"} ${Math.abs(pct).toFixed(2)}%`), " " + since);
  return e;
}
function status(item) {
  if (item.kind !== "product") return item.query;
  return new URL(item.query).hostname.replace(/^www\./, "") + " · " + (item.in_stock == null ? "stock status unknown" : item.in_stock ? "in stock" : "out of stock");
}
function stepPath(pts, x, y) { return pts.map((p, i) => (i ? "L" : "M") + x(p[0]).toFixed(1) + " " + y(p[1]).toFixed(1)).join(""); }
function spark(pts) {
  const s = svg("svg", { viewBox: "0 0 130 34", height: 34, "aria-hidden": "true" });
  if (pts.length < 2) return s;
  const v = pts.map(p => p[1]), lo = Math.min(...v), hi = Math.max(...v), t0 = pts[0][0], t1 = pts.at(-1)[0];
  s.append(svg("path", { d: stepPath(pts, t => 2 + (t - t0) / (t1 - t0) * 126, p => hi === lo ? 17 : 31 - (p - lo) / (hi - lo) * 28), fill: "none", stroke: "var(--series)", "stroke-width": 2, "stroke-linejoin": "round" }));
  return s;
}

function render() {
  $("tabs").replaceChildren(...Object.entries(KINDS).map(([k, label]) => {
    const n = data.items.filter(i => k === "all" || i.kind === k).length, b = el("button", "", `${label} ${n}`);
    b.setAttribute("aria-pressed", tab === k); b.onclick = () => { tab = k; render(); }; return b;
  }));
  const items = data.items.filter(i => tab === "all" || i.kind === tab);
  const focus = document.activeElement?.dataset?.id;
  $("list").replaceChildren(...items.map(item => {
    const b = el("button", "row"), left = el("div"), right = el("div", "num");
    b.dataset.id = item.id;
    left.append(el("div", "name", item.name), el("div", "sub", status(item) + (item.alerts.length ? ` · ${item.alerts.length} alert${item.alerts.length > 1 ? "s" : ""}` : "")));
    if (item.error) left.append(el("div", "sub err", "Last check failed: " + item.error));
    right.append(el("div", "price", money(item.price, item.currency)), change(item));
    b.append(left, spark(item.spark), right); b.onclick = () => show(item.id); return b;
  }));
  if (!items.length) $("list").append(el("div", "empty", data.items.length ? "Nothing here yet." : "Nothing on your list yet. Add a stock, coin or product link above."));
  if (focus) document.querySelector(`[data-id="${focus}"]`)?.focus();
  $("log").hidden = !data.events.length;
  $("events").replaceChildren(...data.events.map(e => { const li = el("li"); li.append(el("span", "", e.message), el("time", "", when(e.t))); return li; }));
  if (openId) renderDetail();
}
function renderDetail() {
  const item = data.items.find(i => i.id === openId);
  if (!item) return $("detail").close();
  $("d-name").textContent = item.name;
  $("d-sub").replaceChildren(status(item), ` · checked ${when(item.checked)}`);
  if (item.kind === "product") { const a = el("a", "", "Open page"); a.href = item.query; a.target = "_blank"; a.rel = "noreferrer"; $("d-sub").append(" · ", a); }
  if (item.error) $("d-sub").append(el("div", "err", "Last check failed: " + item.error));
  $("d-price").textContent = money(item.price, item.currency);
  $("d-change").replaceChildren(change(item));
  $("alerts").replaceChildren(...item.alerts.map(a => {
    const d = el("div", "alert"), x = el("button", "quiet", "Remove");
    const text = a.type === "restock" ? "When it is back in stock" : `When it ${a.type === "below" ? "drops to" : "rises to"} ${money(a.target, item.currency)}`;
    x.onclick = () => act(() => api("alert/delete", { id: a.id }));
    d.append(el("span", "", text + (a.armed ? "" : a.type === "restock" ? " (waiting for it to sell out first)" : " (sent, resets when the price moves back)")), x); return d;
  }));
}
async function act(fn) { say($("a-msg"), ""); try { await fn(); await load(); } catch (e) { say($("a-msg"), e.message, true); } }

async function show(id) {
  openId = id; points = []; $("chart").replaceChildren(); $("table").replaceChildren(); const item = data.items.find(i => i.id === id), sel = $("alert").type;
  const opts = { below: "Drops to", above: "Rises to" }; if (item.kind === "product") opts.restock = "Back in stock";
  $("alert").reset();
  sel.replaceChildren(...Object.entries(opts).map(([v, t]) => { const o = el("option", "", t); o.value = v; return o; }));
  sel.onchange(); say($("a-msg"), ""); renderDetail(); $("detail").showModal(); await loadChart();
}
async function loadChart() {
  $("ranges").replaceChildren(...Object.entries(RANGES).map(([d, label]) => { const b = el("button", "", label); b.setAttribute("aria-pressed", range == d); b.onclick = () => { range = +d; loadChart(); }; return b; }));
  const id = openId, days = range;
  try { const p = await api(`history?id=${id}&days=${days}`); if (id !== openId || days !== range) return; points = p; drawChart(); }
  catch (e) { $("chart").replaceChildren(el("div", "empty", e.message)); }
}
function niceTicks(lo, hi) {
  const raw = (hi - lo) / 4, mag = 10 ** Math.floor(Math.log10(raw)), step = [1, 2, 2.5, 5, 10].find(m => m * mag >= raw) * mag, out = [];
  for (let i = Math.ceil(lo / step); i * step <= hi; i++) out.push(i * step);
  return out;
}
function drawChart() {
  const box = $("chart"), item = data.items.find(i => i.id === openId); if (!item) return;
  $("table").replaceChildren(...points.slice().reverse().map(p => { const r = el("tr"); r.append(el("td", "", when(p[0])), el("td", "num", money(p[1], item.currency))); return r; }));
  if (points.length < 2) return box.replaceChildren(el("div", "empty", "The chart starts after a couple of checks. Leave Dipperwatch running."));
  const W = box.clientWidth, H = 230, v = points.map(p => p[1]); let lo = Math.min(...v), hi = Math.max(...v);
  const pad = (hi - lo) * .08 || hi * .02; lo -= pad; hi += pad;
  const ticks = niceTicks(lo, hi), L = 12 + Math.max(...ticks.map(t => money(t, item.currency).length)) * 7;
  const t0 = points[0][0], t1 = points.at(-1)[0], x = t => L + (t - t0) / (t1 - t0) * (W - L - 8), y = p => 8 + (hi - p) / (hi - lo) * (H - 36);
  const s = svg("svg", { viewBox: `0 0 ${W} ${H}`, height: H, role: "img", "aria-label": `Price history for ${item.name}` });
  for (const t of ticks) s.append(svg("line", { x1: L, x2: W - 8, y1: y(t), y2: y(t), stroke: "var(--line)" }), svg("text", { x: L - 8, y: y(t) + 4, "text-anchor": "end" }, money(t, item.currency)));
  const day = t => new Date(t * 1000).toLocaleString(undefined, t1 - t0 < 172800 ? { hour: "numeric", minute: "2-digit" } : { month: "short", day: "numeric" });
  s.append(svg("line", { x1: L, x2: W - 8, y1: H - 28, y2: H - 28, stroke: "var(--axis)" }));
  [[t0, "start"], [(t0 + t1) / 2, "middle"], [t1, "end"]].forEach(([t, a]) => s.append(svg("text", { x: x(t), y: H - 9, "text-anchor": a }, day(t))));
  s.append(svg("path", { d: stepPath(points, x, y), fill: "none", stroke: "var(--series)", "stroke-width": 2, "stroke-linejoin": "round" }));
  const cross = svg("line", { y1: 8, y2: H - 28, stroke: "var(--axis)", visibility: "hidden" }), dot = svg("circle", { r: 4.5, fill: "var(--series)", stroke: "var(--card)", "stroke-width": 2, visibility: "hidden" }), tip = el("div", "tip"); tip.hidden = true;
  s.append(cross, dot);
  s.onpointermove = e => {
    const mx = e.clientX - s.getBoundingClientRect().left, p = points.reduce((a, b) => Math.abs(x(b[0]) - mx) < Math.abs(x(a[0]) - mx) ? b : a), px = x(p[0]);
    cross.setAttribute("x1", px); cross.setAttribute("x2", px); dot.setAttribute("cx", px); dot.setAttribute("cy", y(p[1]));
    cross.setAttribute("visibility", "visible"); dot.setAttribute("visibility", "visible");
    tip.hidden = false; tip.replaceChildren(el("strong", "", money(p[1], item.currency)), " " + when(p[0]));
    tip.style.left = Math.max(0, Math.min(W - tip.offsetWidth, px > W / 2 ? px - tip.offsetWidth - 10 : px + 10)) + "px";
  };
  s.onpointerleave = () => { cross.setAttribute("visibility", "hidden"); dot.setAttribute("visibility", "hidden"); tip.hidden = true; };
  box.replaceChildren(s, tip);
}
let offline = false;
async function load() {
  try { data = await api("state"); if (offline) { say($("msg"), ""); offline = false; } render(); }
  catch (e) { offline = true; say($("msg"), e.message, true); }
}

const add = $("add"), alertForm = $("alert");
add.kind.onchange = () => { add.query.placeholder = HINTS[add.kind.value]; }; add.kind.onchange();
add.onsubmit = async e => {
  e.preventDefault(); const b = add.querySelector("button"); b.disabled = true; say($("msg"), "Looking it up…");
  try { await api("add", { kind: add.kind.value, query: add.query.value }); add.query.value = ""; say($("msg"), "Added. Click it to set an alert."); tab = "all"; await load(); }
  catch (err) { say($("msg"), err.message, true); }
  b.disabled = false;
};
alertForm.type.onchange = () => { const r = alertForm.type.value === "restock"; alertForm.target.hidden = r; alertForm.target.required = !r; };
alertForm.onsubmit = e => { e.preventDefault(); act(async () => { await api("alert", { id: openId, type: alertForm.type.value, target: alertForm.target.value }); alertForm.target.value = ""; }); };
$("check").onclick = async e => { const b = e.target; b.disabled = true; b.textContent = "Checking…"; try { await api("check", {}); await load(); say($("msg"), ""); } catch (err) { say($("msg"), err.message, true); } b.disabled = false; b.textContent = "Check now"; };
$("close").onclick = () => $("detail").close(); $("detail").onclose = () => { if (!$("detail").open) openId = null; };
$("remove").onclick = () => { if (confirm("Stop watching this and delete its price history?")) act(() => api("delete", { id: openId })); };
addEventListener("resize", () => { if (openId && points.length) drawChart(); });
load(); setInterval(load, 15000);
