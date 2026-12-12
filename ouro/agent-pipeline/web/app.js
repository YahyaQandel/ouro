// Live pipeline dashboard.
//
// State arrives over SSE; agent and artifact bodies are fetched on demand so a
// 700 KB transcript never rides along with the poll.
//
// Agents write markdown and run tools, so neither is shown as a monospace
// dump: prose is rendered, and each tool call is coloured by what it did to
// the repo (edit/run change it, read/search do not). Six inline token roles,
// and no more -- the restraint is what keeps the colour meaningful.

const $ = (id) => document.getElementById(id);
let selected = null;      // {kind:'agent'|'artifact', id|name}
let lastState = null;
let openTab = "dispatch";
// task key pinning every request; null = newest. `?task=KEY` in the page URL
// (the link `ouro web --background` prints) opens with that ticket selected.
let currentTask = new URLSearchParams(location.search).get("task") || null;

/* ── escaping ───────────────────────────────────────────── */

function esc(s) {
  return String(s ?? "").replace(/[&<>"]/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
}

/* ── code highlighting ──────────────────────────────────── */

const KEYWORDS = [
  "SELECT", "FROM", "WHERE", "JOIN", "LEFT", "RIGHT", "INNER", "OUTER", "AS",
  "ON", "AND", "OR", "NOT", "NULL", "ORDER", "GROUP", "BY", "LIMIT", "OFFSET",
  "INSERT", "INTO", "UPDATE", "DELETE", "SET", "VALUES", "RETURNING", "DISTINCT",
  "def", "class", "return", "import", "from", "if", "elif", "else", "for",
  "while", "try", "except", "finally", "with", "in", "is", "None", "True",
  "False", "async", "await", "lambda", "raise", "yield", "pass", "assert",
  "function", "const", "let", "var", "export", "new", "this", "typeof",
];

const TOKEN_RE = new RegExp(
  "('[^'\\n]*'|&quot;[^\\n]*?&quot;)" +               // 1 strings
  "|(#[^\\n]*|//[^\\n]*|--[^\\n]*)" +                 // 2 comments
  "|\\b(" + KEYWORDS.join("|") + ")\\b" +             // 3 keywords
  "|\\b(\\d+(?:\\.\\d+)?)\\b",                        // 4 numbers
  "g");

function tint(src) {
  return esc(src).replace(TOKEN_RE, (m, str, com, kw, num) => {
    if (str) return `<span class="str">${str}</span>`;
    if (com) return `<span class="com">${com}</span>`;
    if (kw) return `<span class="kw">${kw}</span>`;
    if (num) return `<span class="num">${num}</span>`;
    return m;
  });
}

function codeBlock(lang, code) {
  const lines = code.split("\n");
  const isDiff = lang === "diff" ||
    (lines.length > 1 && lines.some((l) => /^[+-][^+-]/.test(l)));

  let body;
  if (isDiff) {
    body = '<pre class="diff">' + lines.map((l) => {
      const cls = /^\+[^+]/.test(l) ? " add" : /^-[^-]/.test(l) ? " del" : "";
      return `<span class="dl${cls}">${esc(l) || "&nbsp;"}</span>`;
    }).join("") + "</pre>";
  } else {
    body = `<pre>${tint(code)}</pre>`;
  }

  const head = lang
    ? `<div class="code-head"><span>${esc(lang)}</span></div>` : "";
  return `<div class="code">${head}${body}</div>`;
}

/* ── inline markdown ────────────────────────────────────── */

const TICKET = /^[A-Z][A-Z0-9]{1,9}-\d{2,}$/;

function codeClass(text) {
  if (TICKET.test(text)) return " class=\"ticket\"";
  if (/^[~.]?\/?[\w.-]*\/[\w./-]+$/.test(text)) return " class=\"path\"";
  return "";
}

function inline(text) {
  let s = esc(text);

  // `code` first, so nothing below rewrites its innards
  const spans = [];
  s = s.replace(/`([^`]+)`/g, (m, body) => {
    spans.push(`<code${codeClass(body)}>${body}</code>`);
    return `@@C${spans.length - 1}@@`;
  });

  s = s.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g,
    '<a href="$2" target="_blank" rel="noreferrer">$1</a>');
  s = s.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
  s = s.replace(/(^|[\s(])\*([^*\n]+)\*/g, "$1<em>$2</em>");
  s = s.replace(/(^|[\s(])_([^_\n]+)_(?=[\s.,;:)!?]|$)/g, "$1<em>$2</em>");

  // bare ticket keys and paths, so an agent that didn't use backticks
  // still gets the same reading cues
  s = s.replace(/\b([A-Z][A-Z0-9]{1,9}-\d{2,})\b/g,
    '<span class="tok ticket">$1</span>');
  s = s.replace(/(^|[\s(])((?:~|\.{0,2})\/[\w./-]+|[\w-]+\/[\w./-]*\.\w+)/g,
    '$1<span class="tok path">$2</span>');

  return s.replace(/@@C(\d+)@@/g, (m, i) => spans[+i]);
}

/* ── block markdown ─────────────────────────────────────── */

function md(src) {
  if (!src || !src.trim()) return "";

  const fences = [];
  let s = String(src).replace(/```([\w+-]*)\n?([\s\S]*?)```/g, (m, lang, code) => {
    fences.push(codeBlock(lang, code.replace(/\n$/, "")));
    return `@@F${fences.length - 1}@@`;
  });

  const out = [];
  let para = [], list = null, quote = [], table = null;

  const flushPara = () => {
    if (para.length) { out.push(`<p>${inline(para.join(" "))}</p>`); para = []; }
  };
  const flushList = () => {
    if (list) {
      out.push(`<${list.type}>` +
        list.items.map((i) => `<li><span>${inline(i)}</span></li>`).join("") +
        `</${list.type}>`);
      list = null;
    }
  };
  const flushQuote = () => {
    if (quote.length) {
      out.push(`<blockquote>${md(quote.join("\n"))}</blockquote>`);
      quote = [];
    }
  };
  const flushTable = () => {
    if (!table) return;
    const cells = (r) => r.replace(/^\||\|$/g, "").split("|").map((c) => c.trim());
    const [head, ...rows] = table;
    out.push("<table><thead><tr>" +
      cells(head).map((c) => `<th>${inline(c)}</th>`).join("") +
      "</tr></thead><tbody>" +
      rows.map((r) => "<tr>" + cells(r).map((c) => `<td>${inline(c)}</td>`).join("") + "</tr>").join("") +
      "</tbody></table>");
    table = null;
  };
  const flushAll = () => { flushPara(); flushList(); flushQuote(); flushTable(); };

  for (const raw of s.split("\n")) {
    const line = raw.replace(/\s+$/, "");
    let m;

    if ((m = line.trim().match(/^@@F(\d+)@@$/))) {
      flushAll();
      out.push(fences[+m[1]]);
    } else if (!line.trim()) {
      flushAll();
    } else if ((m = line.match(/^(#{1,6})\s+(.*)$/))) {
      flushAll();
      const h = Math.min(3, m[1].length);
      out.push(`<h${h}>${inline(m[2])}</h${h}>`);
    } else if (/^\s*(-{3,}|_{3,}|\*{3,})\s*$/.test(line)) {
      flushAll();
      out.push("<hr>");
    } else if ((m = line.match(/^>\s?(.*)$/))) {
      flushPara(); flushList(); flushTable();
      quote.push(m[1]);
    } else if (/^\s*\|.*\|\s*$/.test(line)) {
      flushPara(); flushList(); flushQuote();
      if (/^\s*\|[\s:|-]+\|\s*$/.test(line)) continue;   // separator row
      (table = table || []).push(line.trim());
    } else if ((m = line.match(/^\s*[-*+]\s+(.*)$/))) {
      flushPara(); flushQuote(); flushTable();
      if (!list || list.type !== "ul") { flushList(); list = { type: "ul", items: [] }; }
      list.items.push(m[1]);
    } else if ((m = line.match(/^\s*\d+[.)]\s+(.*)$/))) {
      flushPara(); flushQuote(); flushTable();
      if (!list || list.type !== "ol") { flushList(); list = { type: "ol", items: [] }; }
      list.items.push(m[1]);
    } else if (list && /^\s{2,}\S/.test(raw)) {
      list.items[list.items.length - 1] += " " + line.trim();   // wrapped item
    } else {
      flushList(); flushQuote(); flushTable();
      para.push(line.trim());
    }
  }
  flushAll();
  return `<div class="md">${out.join("")}</div>`;
}

/* ── header + step spine ────────────────────────────────── */

function renderHeader(s) {
  $("project").textContent = s.project;
  currentTask = s.task || currentTask;

  // The picker is the join: choosing a task repoints agents, artifacts and
  // steps together, instead of each being resolved by recency on its own.
  const sel = $("task");
  const want = s.tasks.map((t) => t.key).join("|");
  if (sel.dataset.keys !== want) {
    sel.dataset.keys = want;
    sel.innerHTML = s.tasks.map((t) =>
      `<option value="${esc(t.key)}">${esc(t.key)}${t.live ? " ·  live" : ""}</option>`
    ).join("");
  }
  if (s.task) sel.value = s.task;

  $("run").textContent = s.run || "no run directory";
  $("session").textContent = s.sessions.length
    ? `${s.session ? s.session.slice(0, 8) : "—"}${s.tasks.find((t) => t.key === s.task)?.sessions > 1 ? " +" + (s.tasks.find((t) => t.key === s.task).sessions - 1) : ""}`
    : "";

  const live = s.agents.filter((a) => a.live).length;
  $("running").textContent = live
    ? `live · ${live} agent${live > 1 ? "s" : ""} running`
    : "idle";

  const spans = s.agents.filter((a) => a.start_ts);
  if (spans.length) {
    const secs = Math.max(...spans.map((a) => a.end_ts)) -
                 Math.min(...spans.map((a) => a.start_ts));
    $("elapsed").textContent = dur(secs) + " elapsed";
  } else {
    $("elapsed").textContent = "";
  }
}

function dur(secs) {
  if (!isFinite(secs) || secs <= 0) return "—";
  const h = Math.floor(secs / 3600), m = Math.floor((secs % 3600) / 60);
  if (h) return `${h}h ${m}m`;
  const sec = Math.round(secs % 60);
  return m ? `${m}m ${String(sec).padStart(2, "0")}s` : `${sec}s`;
}

function durShort(secs) {
  if (!isFinite(secs) || secs <= 0) return "—";
  const h = Math.floor(secs / 3600), m = Math.round((secs % 3600) / 60);
  if (h) return `${h}h ${m}m`;
  const mm = Math.floor(secs / 60);
  return mm ? `${mm}m` : `${Math.round(secs)}s`;
}

const CHECK = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" ' +
  'stroke="#5ac57f" stroke-width="2.4" stroke-linecap="round" ' +
  'stroke-linejoin="round"><path d="M20 6 9 17l-5-5"></path></svg>';

// Match steps to the agents that ran them. Walking forward through both lists
// keeps duplicate-prefixed steps apart (two "Architect (...)" steps, one
// "Architect Reviewer" agent), and a step with neither its artifact nor a live
// agent claims nobody -- that is what a SKIPPED step looks like.
const GENERIC = new Set(["agent", "the", "a", "and"]);
const words = (t) => t.toLowerCase().replace(/[^a-z0-9]+/g, " ").split(" ")
  .filter((w) => w && !GENERIC.has(w));

function assignAgents(steps, agents) {
  const pool = agents
    .filter((a) => a.depth <= 1 && a.role !== "Orchestrator")
    .sort((x, y) => (x.start_ts || 0) - (y.start_ts || 0));
  const out = new Array(steps.length).fill(null);
  let cursor = 0;

  steps.forEach((st, i) => {
    const want = words(st.name);
    for (let j = cursor; j < pool.length; j++) {
      const a = pool[j];
      if (!want.some((w) => words(a.role).includes(w))) continue;
      // A step with no artifact was only really run if its agent is still going.
      if (!st.done && !a.live) continue;
      out[i] = a;
      cursor = j + 1;
      return;
    }
  });
  return out;
}

function renderSpine(s) {
  const owners = assignAgents(s.steps, s.agents);
  const lastDone = s.steps.reduce((acc, st, i) => (st.done ? i : acc), -1);

  $("spine").innerHTML = s.steps.map((st, i) => {
    const a = owners[i];
    const active = !!(a && a.live);
    const skipped = !st.done && !active && i < lastDone;
    const cls = active ? "active" : st.done ? "done" : skipped ? "skipped" : "";

    const icon = st.done ? CHECK
      : active ? '<span class="ring spin"></span>'
      : skipped ? '<span class="ring skipped"></span>'
      : '<span class="ring"></span>';

    const sub = active ? "running"
      : st.done && a ? durShort(a.end_ts - a.start_ts)
      : skipped ? "skipped"
      : "";

    const link = i < s.steps.length - 1
      ? `<span class="link${st.done ? " done" : ""}"></span>` : "";

    return `<div class="step ${cls}" title="${esc(a ? a.role : "no agent matched")}">
      ${icon}<div class="step-text">
        <span class="step-name">${esc(st.name)}</span>
        ${sub ? `<span class="step-sub">${esc(sub)}</span>` : ""}
      </div></div>${link}`;
  }).join("");
}

/* ── agents, with duration bars ─────────────────────────── */

function renderAgents(s) {
  const spans = s.agents.filter((a) => a.start_ts);
  const t0 = spans.length ? Math.min(...spans.map((a) => a.start_ts)) : 0;
  const t1 = spans.length ? Math.max(...spans.map((a) => a.end_ts)) : 1;
  const total = Math.max(1, t1 - t0);
  const pct = (t) => ((t - t0) / total) * 100;

  $("agent-count").textContent = s.agents.length || "";
  $("agent-span").textContent = spans.length
    ? `${s.agents[0].start} → ${s.agents.some((a) => a.live) ? "now" : s.agents[s.agents.length - 1].end}`
    : "";

  // The bar answers WHEN this agent ran within the task; the label answers
  // HOW LONG. At ~2 min per pixel a bar alone cannot separate a 10s helper
  // from a 2m one, so the number carries the precision and the bar carries
  // the placement. Children are NOT drawn on a parent's bar -- each has its
  // own row, and overlaying them made a spanning parent look randomly filled.
  const TRACK_PX = 72, MIN_PX = 4;
  const MIN_W = (MIN_PX / TRACK_PX) * 100;   // never smaller than 4px

  $("agent-list").innerHTML = s.agents.map((a) => {
    const kids = s.agents.filter((k) => k.parent === a.id).length;
    const secs = a.start_ts ? a.end_ts - a.start_ts : 0;
    const bar = a.start_ts
      ? `<i class="self${a.depth === 0 ? " root" : ""}${a.live ? " live" : ""}"
            style="left:${Math.min(pct(a.start_ts), 100 - MIN_W)}%;
                   width:${Math.max(MIN_W, pct(a.end_ts) - pct(a.start_ts))}%"></i>`
      : "";
    const tip = a.start_ts
      ? `${a.start} → ${a.live ? "now" : a.end} · ${durShort(secs)} · ${a.tools} tool calls`
      : `${a.tools} tool calls`;

    return `<li class="agent${selected?.kind === "agent" && selected.id === a.id ? " selected" : ""}"
                data-id="${esc(a.id)}" data-depth="${a.depth}" title="${esc(tip)}"
                style="margin-left:${a.depth * 16}px">
      <span class="dot${a.live ? " on" : ""}"></span>
      <span class="who">
        <span class="role">${esc(a.role)}</span>
        <span class="sub">${esc(a.last || (kids ? `spawned ${kids} agents` : "—"))}</span>
      </span>
      <span class="track">${bar}</span>
      <span class="dur">${a.live ? "live" : esc(durShort(secs))}</span>
      <span class="tools-n">${a.tools}</span>
    </li>`;
  }).join("") || `<li class="sub" style="padding:8px 10px">No agents yet.</li>`;

  for (const li of document.querySelectorAll("li.agent")) {
    li.onclick = () => openAgent(li.dataset.id);
  }
}

const FILE_ICON = (color) =>
  `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="${color}" ` +
  'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">' +
  '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"></path>' +
  '<path d="M14 3v5h5"></path></svg>';

function renderArtifacts(s) {
  $("artifact-count").textContent = s.artifacts.length || "";
  $("artifact-list").innerHTML = s.artifacts.map((a) => `
    <li class="artifact" data-name="${esc(a.name)}">
      ${FILE_ICON(a.fresh ? "#5ac57f" : "#5f6b7a")}
      <span class="sub" style="flex:1;font-size:12px;color:${a.fresh ? "#dde3ea" : "#c3ccd7"}">${esc(a.name)}</span>
      <span class="tools-n" style="color:${a.fresh ? "#5ac57f" : "#5f6b7a"}">${a.lines} L</span>
    </li>`).join("") || `<li class="sub" style="padding:8px 10px">No artifacts yet.</li>`;

  for (const li of document.querySelectorAll("li.artifact")) {
    li.onclick = () => openArtifact(li.dataset.name);
  }
}

/* ── detail ─────────────────────────────────────────────── */

function apply(s) {
  lastState = s;
  renderHeader(s); renderSpine(s); renderAgents(s); renderArtifacts(s);
  if (selected?.kind === "agent") {
    const a = s.agents.find((x) => x.id === selected.id);
    if (a?.live) openAgent(selected.id, true);
  }
}

function tab(name) {
  openTab = name;
  for (const b of $("tabs").querySelectorAll("button")) {
    b.classList.toggle("active", b.dataset.tab === name);
  }
  for (const p of ["dispatch", "activity", "report"]) {
    $("pane-" + p).hidden = p !== name;
  }
}
for (const b of $("tabs").querySelectorAll("button")) {
  b.onclick = () => tab(b.dataset.tab);
}

const LEGEND = `<div class="legend">
  <h3>Token key</h3>
  <div class="row">
    <span class="tok">identifier</span>
    <span class="tok path" style="background:none;border:none;padding:2px 4px">path</span>
    <span class="tok ticket">TICKET-12</span>
    <span style="font-size:11.5px;font-weight:600;color:var(--text);padding:2px 4px">emphasis</span>
    <span style="font-family:var(--mono);font-size:11.5px;color:var(--teal);padding:2px 4px">added</span>
    <span style="font-family:var(--mono);font-size:11.5px;color:var(--rose);padding:2px 4px">removed</span>
  </div>
  <span class="note">Six roles, one hue each. Anything not on this list stays body text.</span>
</div>`;

function renderActivity(tools) {
  if (!tools.length) return `<div class="empty">No tool calls yet.</div>`;
  return `<div class="acts">` + tools.map((t) => {
    // Only commands get their output inlined -- a read's "result" is the file
    // it just read, which buries the timeline it is supposed to summarise.
    const failed = /error|traceback|failed|exit code [1-9]/i.test(t.result || "");
    const show = t.result && (t.kind === "run" || failed);
    let body = "";
    if (show) {
      const lines = t.result.split("\n");
      body = lines.slice(0, 6).join("\n").replace(/\s+$/, "");
      if (lines.length > 6) body += "\n…";
    }
    const result = body
      ? `<div class="act-result"><span class="gutter"></span>
           <pre class="${failed ? "err" : ""}">${esc(body)}</pre></div>`
      : "";
    return `<div class="act" title="${esc(t.detail)}">
      <time>${esc(t.time)}</time>
      <span class="kind ${esc(t.kind)}">${esc(t.kind)}</span>
      <span class="subject">${esc(t.summary || t.name)}</span>
    </div>${result}`;
  }).join("") + `</div>` + LEGEND;
}

async function openAgent(id, keepTab = false) {
  const r = await fetch("/api/agent/" + encodeURIComponent(id) + q());
  if (!r.ok) return;
  const a = await r.json();
  selected = { kind: "agent", id };

  $("detail-empty").hidden = true;
  $("detail").hidden = false;
  $("d-role").textContent = a.role;
  $("d-state").textContent = a.live ? "running" : "done";
  $("d-state").className = "state" + (a.live ? " live" : "");
  $("d-meta").textContent =
    `${a.start} → ${a.live ? "now" : a.end} · ${a.messages} messages · ${a.tools.length} tool calls`;
  $("d-tools").textContent = a.tools.length;
  $("d-hint").textContent = "the prompt its parent sent";

  $("pane-dispatch").innerHTML = md(a.dispatch) ||
    `<div class="empty">No dispatch prompt.</div>`;
  $("pane-activity").innerHTML = renderActivity(a.tools);
  $("pane-report").innerHTML = md(a.report) ||
    `<div class="empty">Still running — no report yet.</div>`;

  if (!keepTab) tab("dispatch");
  if (lastState) renderAgents(lastState);
}

async function openArtifact(name) {
  const r = await fetch("/api/artifact/" + encodeURIComponent(name) + q());
  if (!r.ok) return;
  const a = await r.json();
  selected = { kind: "artifact", name };

  $("detail-empty").hidden = true;
  $("detail").hidden = false;
  $("d-role").textContent = a.name;
  $("d-state").textContent = "artifact";
  $("d-state").className = "state";
  $("d-meta").textContent = "";
  $("d-tools").textContent = "";
  $("d-hint").textContent = "written by the pipeline";

  $("pane-dispatch").innerHTML = md(a.content);
  $("pane-activity").innerHTML = `<div class="empty">Artifacts have no activity timeline.</div>`;
  $("pane-report").innerHTML = `<div class="empty">Artifacts have no report.</div>`;
  tab("dispatch");
  if (lastState) renderAgents(lastState);
}

/* ── live connection ────────────────────────────────────── */

let stream = null;

function reconnect() {
  if (stream) { stream.close(); stream = null; }
  connect();
}

function connect() {
  const es = new EventSource("/api/events" + q());
  stream = es;
  es.onopen = () => $("conn").classList.add("on");
  es.onmessage = (e) => apply(JSON.parse(e.data));
  es.onerror = () => {
    $("conn").classList.remove("on");
    es.close();
    setTimeout(connect, 3000);   // server restarted, or the laptop slept
  };
}

function q() { return currentTask ? "?task=" + encodeURIComponent(currentTask) : ""; }

function reload() {
  fetch("/api/state" + q()).then((r) => r.json()).then(apply);
}

$("task").onchange = (e) => {
  currentTask = e.target.value;
  history.replaceState(null, "", "?task=" + encodeURIComponent(currentTask));
  selected = null;
  $("detail").hidden = true;
  $("detail-empty").hidden = false;
  reload();
  reconnect();
};

$("brief").onclick = async () => {
  if (!currentTask) return;
  const r = await fetch("/api/resume/" + encodeURIComponent(currentTask));
  if (!r.ok) return;
  const b = await r.json();
  selected = null;
  $("detail-empty").hidden = true;
  $("detail").hidden = false;
  $("d-role").textContent = "Resume brief";
  $("d-state").textContent = b.key;
  $("d-state").className = "state";
  $("d-meta").textContent = "";
  $("d-tools").textContent = "";
  $("d-hint").textContent = "paste into a fresh session, or run: ouro resume " + b.key;
  $("pane-dispatch").innerHTML = md(b.brief);
  $("pane-activity").innerHTML = `<div class="empty">Not an agent.</div>`;
  $("pane-report").innerHTML = `<div class="empty">Not an agent.</div>`;
  tab("dispatch");
  if (lastState) renderAgents(lastState);
};

reload();
connect();
