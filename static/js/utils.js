/**
 * Ei Workspace — Shared State, API Client, Live Deadline & Work Timers, Search & UI Helpers
 */
import { avatarColor, avatarInitials, icon } from "./icons.js";

const PIN_KEY = "ei_pinned_tools_v2";
const AUTH_KEY = "ei_user_auth_v2";
const THEME_KEY = "ei_theme_v2";
const TIMER_KEY = "ei_active_work_timer_v2";
const CHK_KEY = "ei_manual_checklist_v2";

function loadJsonStorage(key, fallback) {
  try {
    const raw = localStorage.getItem(key);
    return raw ? JSON.parse(raw) : fallback;
  } catch {
    return fallback;
  }
}

function saveJsonStorage(key, val) {
  try {
    localStorage.setItem(key, JSON.stringify(val));
  } catch {
    /* ignore */
  }
}

export const store = {
  data: null,
  user: loadJsonStorage(AUTH_KEY, null),
  theme: localStorage.getItem(THEME_KEY) || "light",
  product: "ajwine", // 'ajwine' | 'apps'
  page: "overview",  // overview | board | backlog | create | track | insights | workspace | admin | guide
  dirPage: "explore", // explore | manuals | finder | pinned | playbook
  openTicketId: null,
  drawerTab: "overview",
  receipt: null,
  prefillTool: null,
  trackQuery: "",
  selectedGuideTitle: "",
  pinnedTools: new Set(loadJsonStorage(PIN_KEY, [])),
  checklistState: loadJsonStorage(CHK_KEY, {}),
  workTimer: loadJsonStorage(TIMER_KEY, null), // { ticketId, accumulatedSec, startedAtMs, running }
  ui: {
    boardSearch: "",
    boardView: "kanban", // kanban | table
    boardCols: "4",      // '4' | '6'
    boardFocus: "all",   // all | mine | urgent | proposals | critical | bugs | wip | blocked
    boardTeam: "All Teams",
    boardSprint: "All Sprints",
    boardType: "All Types",
    boardPriority: "All Priorities",
    boardAssignee: "All Assignees",
    boardSwimlane: "None",
    boardShowFilters: false,
    backlogTab: "queue", // queue | schedule | epics
    backlogFilter: "all", // all | backlog | unassigned | pending_dl | proposed_dl | blocked
    backlogSearch: "",
    backlogPlanTicketId: "",
    intakeTemplateId: "",
    intakeMode: "quick", // quick | agile
    intakeAssignee: "",
    intakeIssueType: "",
    intakeChecklist: [], // [{ title, included }]
    insightsTab: "capacity", // capacity | analytics | standup | workflow
    capDept: "All Departments",
    capTeam: "All Teams",
    anTeam: "All Teams",
    standupSprint: "All Sprints",
    wsTab: "assigned", // assigned | submitted | checklists | handover
    wsSearch: "",
    wsHideDone: false,
    wsChecklistTarget: "",
    wsChecklistEditType: "",
    wsChecklistEditDesc: "",
    wsChecklistDraftItems: [],
    adminTab: "triage", // triage | leaderboard | users | org | directory | backup
    adminSearch: "",
    adminScope: "All Issues",
    adminSelectedId: "",
    adminEditUserId: "",
    adminManageTeam: "",
    adminEditDirIdx: 0,
    guideTab: "quickstart", // quickstart | sections | rbac | playbooks | glossary
    guideProductFilter: "all",
    dirSearch: "",
    dirLayout: "grid", // grid | table
    dirCat: "All",
    manualSearch: "",
    manualCat: "All Categories",
    manualTab: "steps", // steps | checklist | overview
    finderSearch: "",
    finderAudience: "All",
  },
  callbacks: {
    renderAll: () => {},
    renderHeaderTimers: () => {},
    openTicket: () => {},
    navigate: () => {},
  },
};

export function persistUser(user) {
  store.user = user;
  if (user) saveJsonStorage(AUTH_KEY, user);
  else localStorage.removeItem(AUTH_KEY);
}

export function togglePinTool(title) {
  if (store.pinnedTools.has(title)) store.pinnedTools.delete(title);
  else store.pinnedTools.add(title);
  saveJsonStorage(PIN_KEY, Array.from(store.pinnedTools));
}

export function toggleManualStep(toolTitle, stepIdx) {
  const k = `${toolTitle}::${stepIdx}`;
  store.checklistState[k] = !store.checklistState[k];
  saveJsonStorage(CHK_KEY, store.checklistState);
}

export function isLeaderUser(user = store.user) {
  if (!user) return false;
  if (user.is_admin || user.role === "Administrator" || user.id === "USR-ADMIN") return true;
  const r = String(user.role || "").toLowerCase();
  return ["head", "manager", "lead", "admin"].some((k) => r.includes(k));
}

export function isAdminUser(user = store.user) {
  if (!user) return false;
  return Boolean(user.is_admin || user.role === "Administrator" || user.id === "USR-ADMIN");
}

// ============================================================
// API CLIENT (PREFIX-AWARE FOR /ajwine)
// ============================================================
export const BASE = (document.documentElement.getAttribute("data-base") || "/ajwine").replace(/\/$/, "");

export async function api(path, { method = "GET", body = null } = {}) {
  const headers = { "Content-Type": "application/json" };
  if (store.user?.id) headers["X-Actor-Id"] = store.user.id;
  const opts = { method, headers };
  if (body !== null) opts.body = JSON.stringify(body);
  const url = path.startsWith("/api/") ? `${BASE}${path}` : path;
  const res = await fetch(url, opts);
  const data = await res.json().catch(() => ({}));
  if (!res.ok || data.ok === false) {
    throw new Error(data.error || data.message || `Request failed (${res.status})`);
  }
  return data;
}

export function syncStoreTickets(resp) {
  if (!store.data) return;
  if (Array.isArray(resp?.tickets)) {
    store.data.tickets = resp.tickets;
  } else if (resp?.ticket) {
    const idx = store.data.tickets.findIndex((t) => t.id === resp.ticket.id);
    if (idx >= 0) store.data.tickets[idx] = resp.ticket;
    else store.data.tickets.push(resp.ticket);
  }
}

// ============================================================
// PER-ASSIGNEE ISSUE TYPES & CHECKLIST HELPERS
// ============================================================
export function getAllIssueTypeNames() {
  const builtIn = Object.keys(store.data?.config?.issue_types || {});
  const fromCatalog = store.data?.issue_checklists?.all_issue_types || [];
  const fromTickets = (store.data?.tickets || []).map((t) => t.issue_type).filter(Boolean);
  const out = [];
  const seen = new Set();
  for (const name of [...builtIn, ...fromCatalog, ...fromTickets]) {
    const clean = String(name || "").trim();
    if (clean && !seen.has(clean.toLowerCase())) {
      seen.add(clean.toLowerCase());
      out.push(clean);
    }
  }
  return out;
}

export function getAssigneeIssueTypeOptions(assigneeName) {
  const cat = store.data?.issue_checklists || {};
  const builtIn = Object.keys(store.data?.config?.issue_types || {});
  const globalDefaults = cat.global_defaults || {};
  const globalDescs = cat.global_descriptions || {};
  const assKey = String(assigneeName || "").trim();

  const assigneeRules = assKey && assKey !== "Unassigned" ? cat.by_assignee?.[assKey] || [] : [];
  const customMap = new Map();
  const custom = [];

  for (const r of assigneeRules) {
    const entry = {
      id: r.id,
      name: r.issue_type,
      description: r.description || globalDescs[r.issue_type] || "",
      checklist: Array.isArray(r.checklist) ? [...r.checklist] : [],
      source: "assignee",
      isCustom: !builtIn.includes(r.issue_type),
    };
    custom.push(entry);
    customMap.set(r.issue_type.toLowerCase(), entry);
  }

  const standard = [];
  for (const name of builtIn) {
    if (customMap.has(name.toLowerCase())) continue;
    standard.push({
      id: "",
      name,
      description: globalDescs[name] || store.data?.config?.issue_types?.[name]?.desc || "",
      checklist: Array.isArray(globalDefaults[name]) ? [...globalDefaults[name]] : [],
      source: "default",
      isCustom: false,
    });
  }

  return {
    custom,
    standard,
    hasCustom: custom.length > 0,
    all: [...custom, ...standard],
  };
}

export function getChecklistForAssigneeType(assigneeName, issueType) {
  const itClean = String(issueType || "").trim();
  if (!itClean) return { items: [], source: "default", description: "" };
  const opts = getAssigneeIssueTypeOptions(assigneeName);
  const found = opts.all.find((x) => x.name.toLowerCase() === itClean.toLowerCase());
  if (found) {
    return {
      items: [...found.checklist],
      source: found.source,
      description: found.description || "",
    };
  }
  return { items: [], source: "default", description: "" };
}

// ============================================================
// ESCAPE, CLIPBOARD, TOASTS & DOWNLOADS
// ============================================================
export function esc(val) {
  return String(val ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

export function toast(msg, type = "success") {
  const stack = document.getElementById("toast-stack");
  if (!stack) return;
  const el = document.createElement("div");
  el.className = `ei-toast ${type}`;
  const ic = type === "error" ? icon("alert_circle", 16) : icon("check_circle", 16);
  el.innerHTML = `${ic}<span>${esc(msg)}</span>`;
  stack.appendChild(el);
  setTimeout(() => {
    el.style.opacity = "0";
    el.style.transition = "opacity 0.25s";
    setTimeout(() => el.remove(), 260);
  }, 3400);
}

export async function copyText(txt, label = "Copied to clipboard") {
  try {
    await navigator.clipboard.writeText(txt);
    toast(label);
  } catch {
    const ta = document.createElement("textarea");
    ta.value = txt;
    document.body.appendChild(ta);
    ta.select();
    document.execCommand("copy");
    ta.remove();
    toast(label);
  }
}

export function downloadTextFile(filename, content, mime = "text/plain;charset=utf-8") {
  const blob = new Blob([content], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export function objectsToCsv(rows) {
  if (!rows || !rows.length) return "";
  const keys = Object.keys(rows[0]);
  const cell = (v) => {
    const s = typeof v === "object" && v !== null ? JSON.stringify(v) : String(v ?? "");
    return `"${s.replace(/"/g, '""')}"`;
  };
  return [keys.map(cell).join(","), ...rows.map((r) => keys.map((k) => cell(r[k])).join(","))].join("\n");
}

// ============================================================
// LIVE DEADLINE COUNTDOWN ENGINE
// ============================================================
export function parseDeadlineMs(dueStr) {
  if (!dueStr) return null;
  const s = String(dueStr).trim();
  if (!s) return null;
  if (/^\d{4}-\d{2}-\d{2}$/.test(s)) {
    const [y, m, d] = s.split("-").map(Number);
    return new Date(y, m - 1, d, 23, 59, 59).getTime();
  }
  const normalized = s.includes("T") ? s : s.replace(" ", "T");
  const dt = new Date(normalized);
  return Number.isNaN(dt.getTime()) ? null : dt.getTime();
}

export function formatFriendlyDate(dueStr) {
  if (!dueStr) return "Not set";
  const s = String(dueStr).trim();
  const ms = parseDeadlineMs(s);
  if (!ms) return s;
  const d = new Date(ms);
  const opts = { month: "short", day: "2-digit", year: "numeric" };
  if (s.length > 10) {
    return d.toLocaleDateString("en-US", opts) + " " + s.slice(11, 16);
  }
  return d.toLocaleDateString("en-US", opts);
}

function pad2(n) {
  return String(Math.floor(Math.max(0, n))).padStart(2, "0");
}

export function computeDeadlineInfo(ticket, nowMs = Date.now()) {
  const dueStr = ticket?.due_date || "";
  const isDone = ticket?.status === "Done";
  const targetMs = parseDeadlineMs(dueStr);
  if (!targetMs) {
    return {
      cls: "ei-cd-none",
      bucket: "none",
      compact: "No deadline",
      full: "No deadline set",
      diffMs: Infinity,
    };
  }
  if (isDone) {
    return {
      cls: "ei-cd-done",
      bucket: "done",
      compact: `Done · ${dueStr.slice(0, 10)}`,
      full: `Completed · Target was ${formatFriendlyDate(dueStr)}`,
      diffMs: targetMs - nowMs,
    };
  }
  const diff = targetMs - nowMs;
  const absSec = Math.floor(Math.abs(diff) / 1000);
  const days = Math.floor(absSec / 86400);
  const hrs = Math.floor((absSec % 86400) / 3600);
  const mins = Math.floor((absSec % 3600) / 60);
  const secs = absSec % 60;

  if (diff < 0) {
    const compact = days > 0 ? `${days}d ${pad2(hrs)}h overdue` : `${pad2(hrs)}h ${pad2(mins)}m ${pad2(secs)}s overdue`;
    const full = `Overdue by ${days}d ${pad2(hrs)}h ${pad2(mins)}m ${pad2(secs)}s`;
    return { cls: "ei-cd-overdue", bucket: "overdue", compact, full, diffMs: diff };
  }

  const isSoon = diff <= 48 * 3600 * 1000;
  const cls = isSoon ? "ei-cd-soon" : "ei-cd-ok";
  const bucket = diff <= 24 * 3600 * 1000 ? "today" : diff <= 7 * 86400 * 1000 ? "week" : "upcoming";
  const compact = days > 0 ? `${days}d ${pad2(hrs)}h ${pad2(mins)}m` : `${pad2(hrs)}h ${pad2(mins)}m ${pad2(secs)}s`;
  const full = `${days}d ${pad2(hrs)}h ${pad2(mins)}m ${pad2(secs)}s left`;
  return { cls, bucket, compact, full, diffMs: diff };
}

export function renderCountdownBadge(ticket, large = false) {
  const info = computeDeadlineInfo(ticket);
  const mode = large ? "full" : "compact";
  const ic = info.bucket === "overdue" ? icon("alert_triangle", large ? 15 : 12) : info.bucket === "done" ? icon("check_circle", large ? 15 : 12) : icon("clock", large ? 15 : 12);
  return `<span class="ei-cd ${info.cls}${large ? " lg" : ""}" data-live-deadline="${esc(ticket.due_date || "")}" data-live-status="${esc(ticket.status || "")}" data-live-mode="${mode}" title="Deadline: ${esc(formatFriendlyDate(ticket.due_date))}">${ic}<span class="cd-txt">${esc(large ? info.full : info.compact)}</span></span>`;
}

export function renderDeadlineStatusPill(ticket) {
  if (ticket?.status === "Done") return "";
  const ds = ticket?.deadline_status || "Pending Acceptance";
  if (ds === "Proposed") {
    return `<span class="pill tone-violet" title="Proposed: ${esc(ticket.proposed_due_date)}">${icon("swap", 11)}<span>Proposed: ${esc(ticket.proposed_due_date)}</span></span>`;
  }
  if (ds === "Accepted") {
    return `<span class="pill tone-emerald">${icon("check", 11)}<span>Accepted</span></span>`;
  }
  return `<span class="pill tone-amber">${icon("clock", 11)}<span>Awaiting Accept</span></span>`;
}

// ============================================================
// LIVE ACTIVE WORK TIMER (STOPWATCH)
// ============================================================
export function getWorkTimerElapsedSec(nowMs = Date.now()) {
  const wt = store.workTimer;
  if (!wt) return 0;
  const extra = wt.running && wt.startedAtMs ? Math.max(0, Math.floor((nowMs - wt.startedAtMs) / 1000)) : 0;
  return (wt.accumulatedSec || 0) + extra;
}

export function formatHMS(totalSec) {
  const s = Math.max(0, Math.floor(totalSec));
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const sec = s % 60;
  return `${pad2(h)}:${pad2(m)}:${pad2(sec)}`;
}

export function startWorkTimer(ticketId) {
  const cur = store.workTimer;
  if (cur && cur.ticketId === ticketId) {
    if (!cur.running) {
      cur.running = true;
      cur.startedAtMs = Date.now();
    }
  } else {
    store.workTimer = {
      ticketId,
      accumulatedSec: 0,
      startedAtMs: Date.now(),
      running: true,
    };
  }
  saveJsonStorage(TIMER_KEY, store.workTimer);
  store.callbacks.renderHeaderTimers();
}

export function pauseWorkTimer() {
  const cur = store.workTimer;
  if (!cur || !cur.running) return;
  cur.accumulatedSec = getWorkTimerElapsedSec();
  cur.running = false;
  cur.startedAtMs = null;
  saveJsonStorage(TIMER_KEY, cur);
  store.callbacks.renderHeaderTimers();
}

export function clearWorkTimer() {
  store.workTimer = null;
  localStorage.removeItem(TIMER_KEY);
  store.callbacks.renderHeaderTimers();
}

export function tickLiveTimers() {
  const now = Date.now();
  document.querySelectorAll("[data-live-deadline]").forEach((el) => {
    const due = el.getAttribute("data-live-deadline") || "";
    const status = el.getAttribute("data-live-status") || "";
    const mode = el.getAttribute("data-live-mode") || "compact";
    const info = computeDeadlineInfo({ due_date: due, status }, now);
    const isLg = el.classList.contains("lg");
    el.className = `ei-cd ${info.cls}${isLg ? " lg" : ""}`;
    const span = el.querySelector(".cd-txt");
    if (span) span.textContent = mode === "full" ? info.full : info.compact;
  });

  if (store.workTimer) {
    const txt = formatHMS(getWorkTimerElapsedSec(now));
    document.querySelectorAll("[data-live-worktimer]").forEach((el) => {
      el.textContent = txt;
    });
  }
}

// ============================================================
// TONE MAPPERS
// ============================================================
export function statusTone(st) {
  return (
    {
      Backlog: "tone-slate",
      "To Do": "tone-indigo",
      "In Progress": "tone-teal",
      "In Review": "tone-violet",
      Blocked: "tone-rose",
      Done: "tone-emerald",
    }[st] || "tone-indigo"
  );
}

export function statusIcon(st) {
  return (
    {
      Backlog: "inbox",
      "To Do": "layers",
      "In Progress": "bolt",
      "In Review": "eye",
      Blocked: "alert_triangle",
      Done: "check_circle",
    }[st] || "layers"
  );
}

export function priorityTone(p) {
  return { Critical: "tone-rose", High: "tone-orange", Medium: "tone-amber", Low: "tone-emerald" }[p] || "tone-amber";
}

export function priorityColor(p) {
  return { Critical: "#e11d48", High: "#ea580c", Medium: "#d97706", Low: "#059669" }[p] || "#d97706";
}

export function issueTypeTone(it) {
  return (
    {
      Story: "tone-teal",
      Bug: "tone-rose",
      Task: "tone-indigo",
      Campaign: "tone-orange",
      Epic: "tone-violet",
      "Sub-task": "tone-slate",
    }[it] || "tone-indigo"
  );
}

export function issueTypeIcon(it) {
  return { Story: "sparkles", Bug: "bug", Task: "bolt", Campaign: "megaphone", Epic: "rocket", "Sub-task": "clipboard_check" }[it] || "bolt";
}

export function categoryTone(cat) {
  return (
    {
      Application: "tone-indigo",
      "Internal Dashboard": "tone-teal",
      "Dashboard for School": "tone-emerald",
      "Content & Campaign": "tone-orange",
      Other: "tone-violet",
    }[cat] || "tone-violet"
  );
}

// ============================================================
// CLIENT-SIDE INSTANT TICKET ID & SYNONYM SEARCH ENGINE
// ============================================================
const SYNONYMS = {
  ats: ["asset", "talent", "search", "qualifiers", "conversion"],
  crm: ["lead", "management", "leads", "sales", "prospects"],
  lms: ["lead", "management", "system"],
  jira: ["ajwine", "tickets", "ticket", "issues", "board", "task"],
  sales: ["commercial", "revenue", "checkout", "proposal", "b2b"],
  email: ["mail", "mailer", "automation"],
  badge: ["mailer", "credentials", "verifiable", "badges"],
  skillbook: ["skill", "book", "analytics", "revenue", "headroom"],
  webinar: ["academy", "calendar", "workshops", "misconception"],
  school: ["schools", "retention", "pan"],
  p1: ["critical", "1"],
  p2: ["high", "2"],
  p3: ["medium", "3"],
  p4: ["low", "4"],
  wip: ["in progress", "progress"],
};

function cleanTxt(s) {
  return String(s || "").toLowerCase().replace(/[^a-z0-9\s]/g, " ");
}

export function searchTicketsClient(tickets, query = "", filters = {}) {
  let list = Array.isArray(tickets) ? [...tickets] : [];
  if (filters.team && filters.team !== "All Teams") list = list.filter((t) => t.team === filters.team);
  if (filters.sprint && filters.sprint !== "All Sprints") list = list.filter((t) => t.sprint === filters.sprint);
  if (filters.type && filters.type !== "All Types") list = list.filter((t) => t.issue_type === filters.type);
  if (filters.priority && filters.priority !== "All Priorities") list = list.filter((t) => t.priority_str === filters.priority);
  if (filters.assignee && filters.assignee !== "All Assignees") list = list.filter((t) => t.assigned_to === filters.assignee);

  const qRaw = String(query || "").trim().toLowerCase().replace(/^#/, "");
  if (!qRaw) return list;

  const qCompact = qRaw.replace(/[^a-z0-9]/g, "");
  const qClean = cleanTxt(qRaw).trim();
  const rawTokens = qClean.split(/\s+/).filter(Boolean);
  const expanded = new Set(rawTokens);
  rawTokens.forEach((tok) => {
    if (SYNONYMS[tok]) SYNONYMS[tok].forEach((s) => expanded.add(s));
  });

  const scored = [];
  for (const t of list) {
    const rawId = String(t.id || "").toLowerCase();
    const compactId = rawId.replace(/[^a-z0-9]/g, "");
    const numId = rawId.replace(/[^0-9]/g, "");
    const blob = cleanTxt(
      [
        t.id,
        t.summary,
        t.assigned_to,
        t.name,
        t.email,
        t.status,
        t.priority_str,
        t.issue_type,
        t.team,
        t.component,
        t.epic,
        t.blocked_by,
        t.due_date,
        (t.labels || []).join(" "),
        t.requirements,
        t.description,
      ].join(" ")
    );

    let score = 0;
    if (qRaw === rawId || (qCompact && (qCompact === compactId || qCompact === numId))) {
      score += 1000;
    } else if (qCompact && (compactId.includes(qCompact) || rawId.startsWith(qRaw))) {
      score += 450;
    }

    if (qClean && cleanTxt(t.summary).includes(qClean)) score += 120;
    if (qClean && String(t.email || "").toLowerCase().includes(qRaw)) score += 140;

    let matchedRaw = 0;
    for (const rt of rawTokens) {
      const variants = [rt, ...(SYNONYMS[rt] || [])];
      if (variants.some((v) => blob.includes(v) || compactId.includes(v))) {
        matchedRaw += 1;
        score += 30;
      }
    }

    const cov = rawTokens.length ? matchedRaw / rawTokens.length : score > 0 ? 1 : 0;
    if (score >= 400 || cov >= 0.5) {
      scored.push({ t, score: score + cov * 50 });
    }
  }

  scored.sort((a, b) => b.score - a.score);
  return scored.map((x) => x.t);
}

export function searchDirectoryClient(items, query = "", cat = "All", pinnedSet = store.pinnedTools) {
  let pool = Array.isArray(items) ? [...items] : [];
  if (cat === "Pinned") pool = pool.filter((d) => pinnedSet.has(d.title));
  else if (cat && cat !== "All" && cat !== "All Categories") pool = pool.filter((d) => d.type === cat);

  const qClean = cleanTxt(query).trim();
  if (!qClean) return pool;
  const rawTokens = qClean.split(/\s+/).filter(Boolean);

  const scored = [];
  for (const it of pool) {
    const titleC = cleanTxt(it.title);
    const blob = cleanTxt([it.title, it.type, it.url, it.description, it.usage].join(" "));
    let score = titleC.includes(qClean) ? 120 : 0;
    let hits = 0;
    for (const rt of rawTokens) {
      const variants = [rt, ...(SYNONYMS[rt] || [])];
      if (variants.some((v) => blob.includes(v))) {
        hits += 1;
        score += variants.some((v) => titleC.includes(v)) ? 40 : 15;
      }
    }
    if (hits / rawTokens.length >= 0.5) scored.push({ it, score });
  }
  scored.sort((a, b) => b.score - a.score);
  return scored.map((x) => x.it);
}

export function parseUsageSteps(usageText) {
  if (!usageText || !String(usageText).trim()) {
    return [{ heading: "Getting Started", body: "Open the live link to explore this platform." }];
  }
  const blocks = String(usageText).replace(/\r\n/g, "\n").split("\n\n").map((b) => b.trim()).filter(Boolean);
  const steps = [];
  let pendingHeading = null;

  for (const blk of blocks) {
    const lines = blk.split("\n").map((l) => l.trim()).filter(Boolean);
    if (!lines.length) continue;
    const first = lines[0];
    if (
      lines.length === 1 &&
      ["to use", "to navigate", "to check", "to perform", "usage instructions"].some((p) => first.toLowerCase().startsWith(p))
    ) {
      continue;
    }
    if (lines.length === 1 && first.endsWith(":") && first.length <= 65) {
      pendingHeading = first.slice(0, -1);
      continue;
    }
    if (lines.length > 1 && first.endsWith(":") && first.length <= 70) {
      steps.push({ heading: first.slice(0, -1), body: lines.slice(1).join("\n") });
      pendingHeading = null;
    } else if (pendingHeading) {
      steps.push({ heading: pendingHeading, body: lines.join("\n") });
      pendingHeading = null;
    } else if (first.includes(":") && first.indexOf(":") <= 42 && !first.toLowerCase().startsWith("http")) {
      const idx = first.indexOf(":");
      const h = first.slice(0, idx).trim();
      const rest = [first.slice(idx + 1).trim(), ...lines.slice(1)].filter(Boolean).join("\n");
      steps.push({ heading: h, body: rest });
    } else {
      steps.push({ heading: `Step ${steps.length + 1}`, body: lines.join("\n") });
    }
  }
  return steps.length ? steps : [{ heading: "Operating Steps", body: String(usageText).trim() }];
}

// ============================================================
// REUSABLE COMPONENT HTML BUILDERS
// ============================================================
export function personHtml(name, lg = false) {
  const n = name && name !== "Unassigned" ? name : "Unassigned";
  return `<span class="ei-person"><span class="ei-avatar${lg ? " lg" : ""}" style="background:${avatarColor(n)}">${esc(avatarInitials(n))}</span><span class="name">${esc(n)}</span></span>`;
}

export function renderPageHead({ iconName = "sparkles", tone = "tone-teal", title, subtitle = "", stats = [], actionsHtml = "" }) {
  const statsHtml = stats
    .map(([val, lbl]) => `<div class="ei-mini-stat"><b>${esc(val)}</b><span>${esc(lbl)}</span></div>`)
    .join("");
  return `
    <div class="ei-page-head">
      <div class="ei-page-head-main">
        <div class="ei-page-icon ${tone}">${icon(iconName, 22)}</div>
        <div>
          <h1>${esc(title)}</h1>
          ${subtitle ? `<p>${esc(subtitle)}</p>` : ""}
        </div>
      </div>
      <div class="ei-page-head-side">
        ${statsHtml}
        ${actionsHtml}
      </div>
    </div>
  `;
}

export function renderKpiGrid(items) {
  return `<div class="grid-4">${items
    .map(
      (m) => `
      <div class="ei-kpi ${m.tone || "tone-teal"}${m.action ? " clickable" : ""}" ${m.action ? `data-kpi-action="${esc(m.action)}"` : ""}>
        <div class="ei-kpi-top">
          <span class="ei-kpi-label">${esc(m.label)}</span>
          <span class="ei-kpi-icon">${icon(m.icon || "chart_bar", 16)}</span>
        </div>
        <div class="ei-kpi-value">${esc(m.value)}</div>
        <div class="ei-kpi-sub">${esc(m.sub || "")}</div>
      </div>`
    )
    .join("")}</div>`;
}

export function renderSectionHelp(_sectionKey) {
  // Contextual guides live cleanly in the dedicated Guide & Tour page to keep daily workspaces clutter-free.
  return "";
}

export function renderStoryPointGuide(open = false) {
  return `
    <details class="ei-details" ${open ? "open" : ""}>
      <summary>
        ${icon("layers", 15)}
        <span>Story Point Estimation Guide (Fibonacci Scale: Estimated Hours = Points × 2)</span>
        <span class="chev">${icon("chevron_down", 15)}</span>
      </summary>
      <div class="body">
        <div class="ei-table-wrap mt-8">
          <table class="ei-table">
            <thead><tr><th>Points</th><th>Typical Duration</th><th>Complexity</th><th>Real-World Examples</th></tr></thead>
            <tbody>
              <tr><td><b>1 pt</b></td><td>1–2 hours</td><td>Very Low</td><td>Copy fix, minor CSS tweak, config flag</td></tr>
              <tr><td><b>2 pts</b></td><td>2–4 hours</td><td>Low</td><td>SQL export, social poster, routine field update</td></tr>
              <tr><td><b>3 pts</b></td><td>4–8 hours (1 day)</td><td>Medium</td><td>Standard dashboard filter, bug fix, email blast</td></tr>
              <tr><td><b>5 pts</b></td><td>2–3 days</td><td>High</td><td>New dashboard view, multi-component workflow</td></tr>
              <tr><td><b>8 pts</b></td><td>4–5 days (1 week)</td><td>Very High</td><td>Cross-system integration, architectural update</td></tr>
              <tr><td><b>13 pts</b></td><td>2+ weeks (Epic)</td><td>Critical</td><td>Split into smaller stories before sprint execution</td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </details>
  `;
}

export function renderStepperHtml(status, blockedBy = "") {
  const stages = ["Backlog", "To Do", "In Progress", "In Review", "Done"];
  const isBlocked = status === "Blocked";
  const activeIdx = stages.includes(status) ? stages.indexOf(status) : 2;

  const parts = [];
  stages.forEach((stg, i) => {
    let cls = "";
    let dot = String(i + 1);
    let lbl = stg;
    if (isBlocked && i === activeIdx) {
      cls = "blocked";
      dot = icon("alert_triangle", 12);
      lbl = `${stg} (Blocked)`;
    } else if (i < activeIdx || (status === "Done" && i === activeIdx)) {
      cls = "done";
      dot = icon("check", 12);
    } else if (i === activeIdx) {
      cls = "active";
    }
    parts.push(`<div class="ei-step ${cls}"><span class="ei-step-dot">${dot}</span><span>${esc(lbl)}</span></div>`);
    if (i < stages.length - 1) {
      parts.push(`<div class="ei-step-line${i < activeIdx ? " done" : ""}"></div>`);
    }
  });

  const blockerHtml =
    isBlocked || blockedBy
      ? `<div class="ei-banner tone-rose mt-8" style="margin-bottom:0; width:100%;">
          ${icon("alert_triangle", 16)}
          <div><div class="t">Blocker Alert: ${blockedBy ? `Blocked by ${esc(blockedBy)}` : "Marked as Blocked — requires intervention"}</div></div>
        </div>`
      : "";

  return `<div class="ei-stepper">${parts.join("")}${blockerHtml}</div>`;
}

export function renderDeliveryRowsHtml(report = []) {
  if (!report || !report.length) return "";
  return `<div class="stack-sm">${report
    .map((item) => {
      const st = item.status || (item.sent ? "sent" : "failed");
      const tone = st === "sent" ? "tone-emerald" : st === "skipped" ? "tone-slate" : "tone-amber";
      const lbl = st === "sent" ? "Sent" : st === "skipped" ? "Skipped" : "Notice";
      const ic = st === "sent" ? "check_circle" : st === "skipped" ? "clock" : "alert_triangle";
      return `
        <div class="ei-delivery-row">
          <div>
            <strong>${esc(item.recipient || "Recipient")}</strong>
            ${item.email ? `<span class="muted"> (${esc(item.email)})</span>` : ""}
            ${item.from_email && st !== "skipped" ? `<span class="chip">From: ${esc(item.from_email)}</span>` : ""}
            ${item.detail && st !== "sent" ? `<span class="muted"> · ${esc(item.detail)}</span>` : ""}
          </div>
          <span class="pill ${tone}">${icon(ic, 12)}<span>${lbl}</span></span>
        </div>`;
    })
    .join("")}</div>`;
}

export function nextStageSpec(status) {
  const map = {
    Backlog: { label: "Move To Do", next: "To Do", note: "Moved from Backlog to To Do", primary: false, ic: "arrow_right" },
    "To Do": { label: "Start Work", next: "In Progress", note: "Started work", primary: true, ic: "play" },
    "In Progress": { label: "Send Review", next: "In Review", note: "Submitted for review", primary: true, ic: "eye" },
    "In Review": { label: "Complete", next: "Done", note: "Verified & completed", primary: true, ic: "check_circle" },
    Blocked: { label: "Unblock", next: "In Progress", note: "Blocker cleared, resumed work", primary: true, ic: "unlock" },
    Done: { label: "Reopen", next: "To Do", note: "Reopened ticket", primary: false, ic: "refresh" },
  };
  return map[status] || { label: "Advance", next: "In Progress", note: "Updated stage", primary: false, ic: "arrow_right" };
}

export function renderTicketCardHtml(t, { draggable = true, showActions = true } = {}) {
  const prTone = priorityTone(t.priority_str);
  const subs = Array.isArray(t.subtasks) ? t.subtasks : [];
  const doneSub = subs.filter((s) => s.done).length;
  const nxt = nextStageSpec(t.status);
  const timerActive = store.workTimer?.ticketId === t.id && store.workTimer?.running;
  const showDlPill = t.status !== "Done" && t.deadline_status !== "Accepted";

  return `
    <div class="tk-card" style="--pri:${priorityColor(t.priority_str)}" ${draggable ? `draggable="true"` : ""} data-ticket-card="${esc(t.id)}">
      <div class="tk-top">
        <span class="tk-id-plain">${esc(t.id)} · ${esc(t.issue_type || "Task")}</span>
        <div class="row" style="gap:6px;">
          <span class="tk-pri-dot ${prTone}">${esc(t.priority_str)}</span>
          <button type="button" class="ei-icon-btn sm" data-card-timer="${esc(t.id)}" title="${timerActive ? "Pause work timer" : "Start work timer"}">
            ${icon(timerActive ? "pause" : "timer", 13)}
          </button>
        </div>
      </div>

      <div class="tk-title">${esc(t.summary)}</div>

      ${t.blocked_by ? `<div class="mb-8"><span class="blocker-chip">${icon("alert_triangle", 12)}<span>Blocked by ${esc(t.blocked_by)}</span></span></div>` : ""}

      <div class="tk-deadline">
        ${renderCountdownBadge(t, false)}
        ${showDlPill ? renderDeadlineStatusPill(t) : ""}
      </div>

      <div class="tk-meta">
        ${personHtml(t.assigned_to)}
        <div class="row" style="gap:5px;">
          ${subs.length ? `<span class="small muted mono">${doneSub}/${subs.length}</span>` : ""}
          <span class="chip">${esc(t.story_points || 2)}p</span>
        </div>
      </div>

      ${
        showActions
          ? `<div class="tk-actions">
              <button type="button" class="ei-btn ei-btn-xs ${nxt.primary ? "ei-btn-primary" : ""}" data-advance-ticket="${esc(t.id)}" data-next-status="${esc(nxt.next)}" data-next-note="${esc(nxt.note)}">
                ${icon(nxt.ic, 12)}<span>${esc(nxt.label)}</span>
              </button>
              ${
                t.status !== "Done" && t.deadline_status === "Pending Acceptance"
                  ? `<button type="button" class="ei-btn ei-btn-xs" data-quick-accept-dl="${esc(t.id)}" title="Accept Target Deadline">${icon("check", 12)}<span>Accept Date</span></button>`
                  : t.status !== "Done" && t.deadline_status === "Proposed"
                  ? `<button type="button" class="ei-btn ei-btn-xs ei-btn-indigo" data-open-ticket="${esc(t.id)}" title="Review Proposed Deadline">${icon("swap", 12)}<span>Review Date</span></button>`
                  : ""
              }
            </div>`
          : ""
      }
    </div>
  `;
}

export function renderWorkflowSvg() {
  return `
    <div class="ei-card" style="overflow-x:auto;">
      <svg class="wf-svg" viewBox="0 0 920 190" width="100%" style="max-width:920px; display:block; margin:0 auto;" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <marker id="wf-arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#64748b"/>
          </marker>
          <marker id="wf-red" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#e11d48"/>
          </marker>
        </defs>
        <rect x="15" y="28" width="130" height="52" rx="12" fill="#f1f5f9" stroke="#94a3b8" stroke-width="1.8"/>
        <text x="80" y="59" text-anchor="middle" font-size="13" font-weight="700" fill="#334155">Backlog</text>

        <rect x="200" y="28" width="130" height="52" rx="12" fill="#eef2ff" stroke="#4f46e5" stroke-width="1.8"/>
        <text x="265" y="59" text-anchor="middle" font-size="13" font-weight="700" fill="#3730a3">To Do</text>

        <rect x="385" y="28" width="140" height="52" rx="12" fill="#ccfbf1" stroke="#0d9488" stroke-width="2.2"/>
        <text x="455" y="59" text-anchor="middle" font-size="13" font-weight="700" fill="#0f766e">In Progress</text>

        <rect x="580" y="28" width="135" height="52" rx="12" fill="#f3e8ff" stroke="#7c3aed" stroke-width="1.8"/>
        <text x="647" y="59" text-anchor="middle" font-size="13" font-weight="700" fill="#6d28d9">In Review</text>

        <rect x="770" y="28" width="130" height="52" rx="12" fill="#d1fae5" stroke="#059669" stroke-width="2.2"/>
        <text x="835" y="59" text-anchor="middle" font-size="13" font-weight="700" fill="#047857">Done</text>

        <rect x="385" y="126" width="140" height="46" rx="12" fill="#ffe4e6" stroke="#e11d48" stroke-width="1.8"/>
        <text x="455" y="154" text-anchor="middle" font-size="13" font-weight="700" fill="#be123c">Blocked</text>

        <line x1="145" y1="54" x2="195" y2="54" stroke="#64748b" stroke-width="2" marker-end="url(#wf-arr)"/>
        <line x1="330" y1="54" x2="380" y2="54" stroke="#64748b" stroke-width="2" marker-end="url(#wf-arr)"/>
        <line x1="525" y1="54" x2="575" y2="54" stroke="#64748b" stroke-width="2" marker-end="url(#wf-arr)"/>
        <line x1="715" y1="54" x2="765" y2="54" stroke="#64748b" stroke-width="2" marker-end="url(#wf-arr)"/>

        <path d="M 647 28 C 647 6, 455 6, 455 24" fill="none" stroke="#7c3aed" stroke-width="1.5" stroke-dasharray="4 3" marker-end="url(#wf-arr)"/>
        <line x1="435" y1="80" x2="435" y2="122" stroke="#e11d48" stroke-width="1.8" marker-end="url(#wf-red)"/>
        <line x1="475" y1="126" x2="475" y2="85" stroke="#0d9488" stroke-width="1.8" marker-end="url(#wf-arr)"/>
        <path d="M 835 80 C 835 162, 265 162, 265 85" fill="none" stroke="#94a3b8" stroke-width="1.5" stroke-dasharray="4 3" marker-end="url(#wf-arr)"/>
      </svg>
    </div>
  `;
}
