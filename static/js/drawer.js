/**
 * Ei Workspace — Slide-Over Issue Command Drawer & Interactive Modals
 */
import { icon, toolIconName } from "./icons.js";
import {
  api,
  categoryTone,
  clearWorkTimer,
  copyText,
  esc,
  formatFriendlyDate,
  formatHMS,
  getAllIssueTypeNames,
  getAssigneeIssueTypeOptions,
  getChecklistForAssigneeType,
  getWorkTimerElapsedSec,
  issueTypeIcon,
  issueTypeTone,
  parseUsageSteps,
  pauseWorkTimer,
  persistUser,
  personHtml,
  priorityTone,
  renderCountdownBadge,
  renderDeliveryRowsHtml,
  renderStepperHtml,
  renderStoryPointGuide,
  startWorkTimer,
  statusIcon,
  statusTone,
  store,
  syncStoreTickets,
  toast,
} from "./utils.js";
import { renderVideoRequestSummaryHtml } from "./video_request_form.js";

// ============================================================
// REUSABLE INLINE DEADLINE NEGOTIATION PANEL
// ============================================================
export function renderDeadlineNegotiationHtml(t, prefix = "drw") {
  const ds = t.deadline_status || "Pending Acceptance";
  const isDone = t.status === "Done";
  const priMeta = store.data?.config?.priorities?.[t.priority_str] || {};
  const tone = isDone ? "tone-emerald" : ds === "Proposed" ? "tone-violet" : ds === "Accepted" ? "tone-teal" : "tone-amber";
  const statusLbl = isDone
    ? "Completed"
    : ds === "Proposed"
    ? "New Deadline Proposed"
    : ds === "Accepted"
    ? `Accepted${t.deadline_accepted_by ? ` by ${t.deadline_accepted_by}` : ""}`
    : "Awaiting Assignee Acceptance";

  return `
    <div class="dl-panel ${tone}" data-dl-box="${esc(t.id)}">
      <div class="dl-panel-head">
        <div>
          <div class="row" style="gap:8px;">
            <span class="dl-date">${icon("calendar", 17)}<span>Target Deadline: ${esc(formatFriendlyDate(t.due_date))}</span></span>
            <span class="pill ${tone}">${esc(statusLbl)}</span>
            ${priMeta.sla_resolve ? `<span class="chip">SLA: ${esc(priMeta.sla_resolve)}</span>` : ""}
          </div>
        </div>
        <div>${renderCountdownBadge(t, true)}</div>
      </div>

      ${
        !isDone && ds === "Proposed" && t.proposed_due_date
          ? `<div class="dl-proposal">
              <div class="row-between">
                <div>
                  <strong>${esc(t.deadline_proposed_by || t.assigned_to || "Team Member")}</strong> proposed a revised deadline:
                  <span class="mono" style="text-decoration:line-through; opacity:0.75; margin:0 4px;">${esc(t.due_date)}</span>
                  ${icon("arrow_right", 13)}
                  <strong class="mono" style="color:var(--violet); font-size:0.92rem;"> ${esc(t.proposed_due_date)}</strong>
                </div>
                ${t.deadline_proposed_at ? `<span class="small muted">${esc(t.deadline_proposed_at)}</span>` : ""}
              </div>
              <div class="mt-8"><strong>Reason:</strong> ${esc(t.deadline_proposal_reason || "Schedule / dependency constraint")}</div>
              <div class="dl-actions">
                <button type="button" class="ei-btn ei-btn-sm ei-btn-primary" data-dl-approve="${esc(t.id)}">
                  ${icon("check_circle", 14)}<span>Accept Proposed Deadline (${esc(t.proposed_due_date)})</span>
                </button>
                <button type="button" class="ei-btn ei-btn-sm" data-dl-toggle-counter="${esc(prefix)}_${esc(t.id)}">
                  ${icon("edit", 14)}<span>Counter / Keep Original</span>
                </button>
              </div>
              <div id="dl-counter-form-${esc(prefix)}_${esc(t.id)}" class="ei-soft mt-12 hidden">
                <div class="ei-form-grid">
                  <div class="ei-field c-4">
                    <label class="ei-label">Counter Date (leave current to decline)</label>
                    <input type="date" class="ei-input" data-dl-counter-date value="${esc((t.due_date || "").slice(0, 10))}" />
                  </div>
                  <div class="ei-field c-8">
                    <label class="ei-label">Response Note <span class="req">*</span></label>
                    <input type="text" class="ei-input" data-dl-counter-reason placeholder="Explain why original date is needed or suggest compromise..." />
                  </div>
                </div>
                <div class="row-between mt-8">
                  <label class="ei-check"><input type="checkbox" data-dl-counter-notify checked /><span>Email Assignee</span></label>
                  <button type="button" class="ei-btn ei-btn-sm ei-btn-indigo" data-dl-submit-counter="${esc(t.id)}" data-dl-prefix="${esc(prefix)}_${esc(t.id)}">
                    ${icon("send", 13)}<span>Send Decision</span>
                  </button>
                </div>
              </div>
            </div>`
          : ""
      }

      ${
        !isDone
          ? `<div class="dl-actions">
              ${
                ds === "Pending Acceptance"
                  ? `<button type="button" class="ei-btn ei-btn-sm ei-btn-primary" data-dl-accept="${esc(t.id)}">
                      ${icon("check", 14)}<span>Accept Deadline (${esc(t.due_date)})</span>
                    </button>`
                  : ""
              }
              <button type="button" class="ei-btn ei-btn-sm" data-dl-toggle-propose="${esc(prefix)}_${esc(t.id)}">
                ${icon("swap", 14)}<span>${ds === "Proposed" ? "Update Proposed Date" : "Propose New Deadline"}</span>
              </button>
            </div>
            <div id="dl-propose-form-${esc(prefix)}_${esc(t.id)}" class="ei-soft mt-12 hidden">
              <div class="ei-form-grid">
                <div class="ei-field c-4">
                  <label class="ei-label">Proposed New Deadline <span class="req">*</span></label>
                  <input type="date" class="ei-input" data-dl-prop-date value="${esc((t.proposed_due_date || t.due_date || "").slice(0, 10))}" />
                </div>
                <div class="ei-field c-8">
                  <label class="ei-label">Reason / Blocker Context <span class="req">*</span></label>
                  <input type="text" class="ei-input" data-dl-prop-reason value="${esc(t.deadline_proposal_reason || "")}" placeholder="e.g., Waiting on upstream data sync or higher P1 priority..." />
                </div>
              </div>
              <div class="row-between mt-8">
                <label class="ei-check"><input type="checkbox" data-dl-prop-notify checked /><span>Email Requester about proposed deadline</span></label>
                <button type="button" class="ei-btn ei-btn-sm ei-btn-indigo" data-dl-submit-propose="${esc(t.id)}" data-dl-prefix="${esc(prefix)}_${esc(t.id)}">
                  ${icon("send", 13)}<span>Submit New Deadline Proposal</span>
                </button>
              </div>
            </div>`
          : ""
      }
    </div>
  `;
}

export function bindDeadlinePanelEvents(rootEl, onUpdated) {
  if (!rootEl) return;

  rootEl.querySelectorAll("[data-dl-toggle-propose]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const key = btn.getAttribute("data-dl-toggle-propose");
      document.getElementById(`dl-propose-form-${key}`)?.classList.toggle("hidden");
    });
  });

  rootEl.querySelectorAll("[data-dl-toggle-counter]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const key = btn.getAttribute("data-dl-toggle-counter");
      document.getElementById(`dl-counter-form-${key}`)?.classList.toggle("hidden");
    });
  });

  rootEl.querySelectorAll("[data-dl-accept]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const tid = btn.getAttribute("data-dl-accept");
      btn.disabled = true;
      try {
        const res = await api(`/api/tickets/${encodeURIComponent(tid)}/deadline`, {
          method: "POST",
          body: { action: "accept", notify_email: false },
        });
        syncStoreTickets(res);
        toast(`Accepted deadline on ${tid}`);
        onUpdated?.(res.ticket);
      } catch (e) {
        toast(e.message, "error");
        btn.disabled = false;
      }
    });
  });

  rootEl.querySelectorAll("[data-dl-approve]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const tid = btn.getAttribute("data-dl-approve");
      btn.disabled = true;
      try {
        const res = await api(`/api/tickets/${encodeURIComponent(tid)}/deadline`, {
          method: "POST",
          body: { action: "approve_proposal", notify_email: true },
        });
        syncStoreTickets(res);
        toast(`Approved new deadline (${res.ticket.due_date}) on ${tid}`);
        onUpdated?.(res.ticket);
      } catch (e) {
        toast(e.message, "error");
        btn.disabled = false;
      }
    });
  });

  rootEl.querySelectorAll("[data-dl-submit-propose]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const tid = btn.getAttribute("data-dl-submit-propose");
      const key = btn.getAttribute("data-dl-prefix");
      const box = document.getElementById(`dl-propose-form-${key}`);
      const proposed_due_date = box?.querySelector("[data-dl-prop-date]")?.value?.trim() || "";
      const reason = box?.querySelector("[data-dl-prop-reason]")?.value?.trim() || "";
      const notify_email = Boolean(box?.querySelector("[data-dl-prop-notify]")?.checked);
      if (!proposed_due_date || !reason) {
        toast("Select a proposed date and enter a reason.", "error");
        return;
      }
      btn.disabled = true;
      try {
        const res = await api(`/api/tickets/${encodeURIComponent(tid)}/deadline`, {
          method: "POST",
          body: { action: "propose", proposed_due_date, reason, notify_email },
        });
        syncStoreTickets(res);
        toast(`Proposed new deadline (${proposed_due_date}) for ${tid}`);
        onUpdated?.(res.ticket);
      } catch (e) {
        toast(e.message, "error");
        btn.disabled = false;
      }
    });
  });

  rootEl.querySelectorAll("[data-dl-submit-counter]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const tid = btn.getAttribute("data-dl-submit-counter");
      const key = btn.getAttribute("data-dl-prefix");
      const box = document.getElementById(`dl-counter-form-${key}`);
      const counter_due_date = box?.querySelector("[data-dl-counter-date]")?.value?.trim() || "";
      const reason = box?.querySelector("[data-dl-counter-reason]")?.value?.trim() || "";
      const notify_email = Boolean(box?.querySelector("[data-dl-counter-notify]")?.checked);
      if (!reason) {
        toast("Please enter a brief response note.", "error");
        return;
      }
      btn.disabled = true;
      try {
        const res = await api(`/api/tickets/${encodeURIComponent(tid)}/deadline`, {
          method: "POST",
          body: { action: "counter", counter_due_date, reason, notify_email },
        });
        syncStoreTickets(res);
        toast(`Updated deadline decision for ${tid}`);
        onUpdated?.(res.ticket);
      } catch (e) {
        toast(e.message, "error");
        btn.disabled = false;
      }
    });
  });
}

// ============================================================
// SLIDE-OVER ISSUE COMMAND DRAWER
// ============================================================
export function openTicketDrawer(ticketId, tab = null) {
  store.openTicketId = ticketId;
  if (tab) store.drawerTab = tab;
  renderTicketDrawer();
}

export function closeTicketDrawer() {
  store.openTicketId = null;
  document.getElementById("drawer-backdrop")?.classList.add("hidden");
  document.getElementById("ticket-drawer")?.classList.add("hidden");
}

export function renderTicketDrawer() {
  const backdrop = document.getElementById("drawer-backdrop");
  const drawer = document.getElementById("ticket-drawer");
  if (!backdrop || !drawer) return;

  if (!store.openTicketId || !store.data) {
    backdrop.classList.add("hidden");
    drawer.classList.add("hidden");
    return;
  }

  const t = store.data.tickets.find((x) => x.id.toUpperCase() === store.openTicketId.toUpperCase());
  if (!t) {
    toast(`Ticket ${store.openTicketId} not found`, "error");
    closeTicketDrawer();
    return;
  }

  backdrop.classList.remove("hidden");
  drawer.classList.remove("hidden");

  const cfg = store.data.config;
  const activeUsers = (store.data.users || []).filter((u) => u.status !== "Inactive").map((u) => u.name);
  const assignOpts = ["Unassigned", ...activeUsers];
  const teams = store.data.org?.teams || [];
  const tab = store.drawerTab || "overview";

  const wt = store.workTimer;
  const isMyTimer = wt && wt.ticketId === t.id;
  const timerElapsed = isMyTimer ? formatHMS(getWorkTimerElapsedSec()) : "00:00:00";

  const subs = t.subtasks || [];
  const doneSubs = subs.filter((s) => s.done).length;
  const subPct = subs.length ? Math.round((doneSubs / subs.length) * 100) : 0;
  const loggedH = Number(t.logged_hours || 0);
  const estH = Math.max(0.5, Number(t.estimated_hours || 4));
  const hrsPct = Math.min(100, Math.round((loggedH / estH) * 100));

  drawer.innerHTML = `
    <div class="ei-drawer-head">
      <div class="grow">
        <div class="row" style="gap:6px;">
          <button type="button" class="key-badge ${issueTypeTone(t.issue_type)}" style="cursor:pointer;" id="drw-copy-id" title="Click to copy Ticket ID">
            ${icon(issueTypeIcon(t.issue_type), 12)}<span>${esc(t.id)}</span>${icon("copy", 11)}
          </button>
          <span class="pill ${statusTone(t.status)}">${icon(statusIcon(t.status), 12)}<span>${esc(t.status)}</span></span>
          <span class="pill ${priorityTone(t.priority_str)}">${icon("flag", 11)}<span>${esc(t.priority_str)}</span></span>
          <span class="chip">${esc(t.story_points || 2)} pts</span>
          <span class="chip">${esc(t.sprint || "Backlog")}</span>
          <button type="button" class="ei-btn ei-btn-xs ei-btn-ghost" id="drw-copy-link" title="Copy direct ticket link">
            ${icon("external_link", 12)}<span>Copy Link</span>
          </button>
        </div>
        <h2>${esc(t.summary)}</h2>
      </div>
      <button type="button" class="ei-icon-btn" id="drw-close-btn" title="Close (Esc)">${icon("close", 18)}</button>
    </div>

    <div class="ei-drawer-body">
      <!-- Live Deadline & Accept / Propose Negotiation Panel -->
      ${renderDeadlineNegotiationHtml(t, "drw")}

      <!-- Active Work Stopwatch & Logged Hours Bar -->
      <div class="ei-soft row-between">
        <div class="row" style="gap:10px;">
          ${icon("timer", 18)}
          <div>
            <div style="font-weight:700; font-size:0.84rem;">Active Work Timer &amp; Effort</div>
            <div class="small muted">Logged <strong>${loggedH.toFixed(1)}h</strong> of <strong>${estH.toFixed(1)}h</strong> estimated (${hrsPct}%)</div>
          </div>
        </div>
        <div class="row" style="gap:6px;">
          ${
            isMyTimer
              ? `<span class="ei-worktimer"><span class="ei-rec-dot"></span><span data-live-worktimer>${timerElapsed}</span></span>
                 <button type="button" class="ei-btn ei-btn-sm" id="drw-timer-toggle">${icon(wt.running ? "pause" : "play", 13)}<span>${wt.running ? "Pause" : "Resume"}</span></button>
                 <button type="button" class="ei-btn ei-btn-sm ei-btn-primary" id="drw-timer-log">${icon("stop", 13)}<span>Stop &amp; Log</span></button>`
              : `<button type="button" class="ei-btn ei-btn-sm ei-btn-indigo" id="drw-timer-start">${icon("play", 13)}<span>Start Work Timer</span></button>`
          }
        </div>
      </div>

      ${renderStepperHtml(t.status, t.blocked_by)}

      <!-- Drawer Sub-Tabs -->
      <div class="ei-tabs" style="margin-bottom:4px;">
        <button type="button" class="ei-tab ${tab === "overview" ? "active" : ""}" data-drw-tab="overview">${icon("file_text", 14)}<span>Overview &amp; Status</span></button>
        <button type="button" class="ei-tab ${tab === "checklist" ? "active" : ""}" data-drw-tab="checklist">${icon("clipboard_check", 14)}<span>Checklist &amp; Time</span><span class="count">${doneSubs}/${subs.length}</span></button>
        <button type="button" class="ei-tab ${tab === "discussion" ? "active" : ""}" data-drw-tab="discussion">${icon("forum", 14)}<span>Discussion &amp; History</span><span class="count">${(t.comments || []).length}</span></button>
        <button type="button" class="ei-tab ${tab === "edit" ? "active" : ""}" data-drw-tab="edit">${icon("edit", 14)}<span>Edit All Fields</span></button>
      </div>

      ${
        tab === "overview"
          ? `
          <div class="ei-card tight">
            <div class="ei-card-head"><h4>Quick Workflow Update</h4></div>
            <div class="ei-form-grid">
              <div class="ei-field c-4">
                <label class="ei-label">Workflow Stage</label>
                <select class="ei-select" id="drw-q-status">
                  ${cfg.statuses.map((s) => `<option value="${esc(s)}" ${s === t.status ? "selected" : ""}>${esc(s)}</option>`).join("")}
                </select>
              </div>
              <div class="ei-field c-4">
                <label class="ei-label">Assignee</label>
                <select class="ei-select" id="drw-q-assignee">
                  ${assignOpts.map((a) => `<option value="${esc(a)}" ${a === t.assigned_to ? "selected" : ""}>${esc(a)}</option>`).join("")}
                </select>
              </div>
              <div class="ei-field c-4">
                <label class="ei-label">Priority</label>
                <select class="ei-select" id="drw-q-priority">
                  ${Object.keys(cfg.priorities).map((p) => `<option value="${esc(p)}" ${p === t.priority_str ? "selected" : ""}>${esc(p)}</option>`).join("")}
                </select>
              </div>
              <div class="ei-field c-12">
                <input type="text" class="ei-input" id="drw-q-note" placeholder="Optional transition note, blocker update, or review note..." />
              </div>
            </div>
            <div class="row-between mt-12">
              <div class="row" style="gap:14px;">
                <label class="ei-check"><input type="checkbox" id="drw-q-nrep" /><span>Email Reporter</span></label>
                <label class="ei-check"><input type="checkbox" id="drw-q-nass" /><span>Email Assignee</span></label>
              </div>
              <button type="button" class="ei-btn ei-btn-primary ei-btn-sm" id="drw-q-save">${icon("check", 14)}<span>Save Status</span></button>
            </div>
          </div>

          ${renderVideoRequestSummaryHtml(t.custom_form)}

          <div class="grid-main-side">
            <div class="stack">
              <div class="ei-card tight">
                <h4 class="mb-8">Requirements &amp; Acceptance Criteria</h4>
                <div style="white-space:pre-line; font-size:0.86rem; color:var(--ink-2);">${esc(t.requirements || "No specific requirements documented.")}</div>
              </div>
              <div class="ei-card tight">
                <h4 class="mb-8">Detailed Context</h4>
                <div style="white-space:pre-line; font-size:0.86rem; color:var(--ink-2);">${esc(t.description || "No description provided.")}</div>
                ${
                  t.url && /^https?:\/\//i.test(t.url)
                    ? `<div class="mt-12"><a class="ei-btn ei-btn-sm" href="${esc(t.url)}" target="_blank" rel="noopener">${icon("external_link", 13)}<span>Open Reference URL</span></a></div>`
                    : ""
                }
              </div>
              ${
                (t.delivery_log || []).length
                  ? `<div class="ei-card tight">
                      <h4 class="mb-8">Email Notification Receipts</h4>
                      ${renderDeliveryRowsHtml([...t.delivery_log].reverse().slice(0, 6))}
                    </div>`
                  : ""
              }
            </div>

            <div class="stack">
              <div class="ei-card tight">
                <h4 class="mb-12">Ticket Metadata</h4>
                <dl class="ei-kv">
                  <dt>Reporter</dt><dd>${esc(t.name || "Unknown")} <span class="muted small">(${esc(t.email || "")})</span></dd>
                  <dt>Assignee</dt><dd>${personHtml(t.assigned_to)}</dd>
                  <dt>Team</dt><dd>${esc(t.team || "Unassigned")}</dd>
                  <dt>Component</dt><dd>${esc(t.component || "General")}</dd>
                  <dt>Epic</dt><dd>${esc(t.epic || "General")}</dd>
                  <dt>Category</dt><dd>${esc(t.type || "General")}</dd>
                  <dt>Deadline</dt><dd>${esc(formatFriendlyDate(t.due_date))}</dd>
                  <dt>Created</dt><dd>${esc(t.timestamp || "-")}</dd>
                  ${t.resolution ? `<dt>Resolution</dt><dd><span class="chip">${esc(t.resolution)}</span></dd>` : ""}
                </dl>
                ${
                  (t.labels || []).length
                    ? `<div class="row mt-12" style="gap:5px;">${t.labels.map((lb) => `<span class="chip">#${esc(lb)}</span>`).join("")}</div>`
                    : ""
                }
              </div>

              <div class="ei-card tight">
                <h4 class="mb-8">Blocker Dependency</h4>
                <div class="row" style="gap:6px;">
                  <input type="text" class="ei-input grow" id="drw-blk-input" value="${esc(t.blocked_by || "")}" placeholder="e.g. EI-1001 or external dependency" />
                  <button type="button" class="ei-btn ei-btn-sm" id="drw-blk-save">Save</button>
                </div>
              </div>
            </div>
          </div>
        `
          : ""
      }

      ${
        tab === "checklist"
          ? `
          <div class="grid-2">
            <div class="ei-card tight stack">
              <div>
                <h4>Acceptance Checklist</h4>
                <div class="ei-progress-label mt-8"><span>Completed</span><span>${doneSubs} / ${subs.length} (${subPct}%)</span></div>
                <div class="ei-progress"><div style="width:${subPct}%"></div></div>
              </div>
              <div class="stack-sm">
                ${
                  subs.length
                    ? (() => {
                        const grouped = new Map();
                        subs.forEach((s, idx) => {
                          const rawTitle = String(s.title || "");
                          const m = rawTitle.match(/^\[([^\]]+)\]\s*(.*)$/);
                          const cat = m ? m[1] : "";
                          const label = m ? m[2] : rawTitle;
                          if (!grouped.has(cat)) grouped.set(cat, []);
                          grouped.get(cat).push({ s, idx, label });
                        });
                        const hasNamedGroups = [...grouped.keys()].some((k) => k !== "");
                        return [...grouped.entries()]
                          .map(([cat, rows]) => {
                            const doneInGroup = rows.filter((r) => r.s.done).length;
                            const headHtml =
                              hasNamedGroups && cat
                                ? `<div class="ei-subtask-group-head">
                                    <span>${esc(cat)}</span>
                                    <span class="mono small">${doneInGroup}/${rows.length}</span>
                                  </div>`
                                : "";
                            const rowsHtml = rows
                              .map(
                                ({ s, idx, label }) => `
                                <div class="ei-subtask ${s.done ? "done" : ""}">
                                  <input type="checkbox" ${s.done ? "checked" : ""} data-sub-toggle="${idx}" style="width:16px;height:16px;accent-color:var(--brand);cursor:pointer;" />
                                  <span class="t">${esc(label)}</span>
                                  <button type="button" class="ei-icon-btn sm" data-sub-del="${idx}" title="Remove item">${icon("close", 13)}</button>
                                </div>`
                              )
                              .join("");
                            return `${headHtml}${rowsHtml}`;
                          })
                          .join("");
                      })()
                    : `<div class="ei-empty">No checklist items yet. Add steps below.</div>`
                }
              </div>
              <div class="row" style="gap:6px;">
                <input type="text" class="ei-input grow" id="drw-sub-new" placeholder="Add a verification or delivery step..." />
                <button type="button" class="ei-btn ei-btn-primary ei-btn-sm" id="drw-sub-add">${icon("plus", 14)}<span>Add</span></button>
              </div>
            </div>

            <div class="ei-card tight stack">
              <div>
                <h4>Time Tracking &amp; Work Logs</h4>
                <div class="ei-progress-label mt-8"><span>Logged ${loggedH.toFixed(1)}h</span><span>Est. ${estH.toFixed(1)}h</span></div>
                <div class="ei-progress"><div style="width:${hrsPct}%"></div></div>
              </div>

              <div class="ei-soft stack-sm">
                <div class="ei-form-grid">
                  <div class="ei-field c-4">
                    <label class="ei-label">Hours</label>
                    <input type="number" class="ei-input" id="drw-wl-hrs" min="0.1" max="24" step="0.25" value="1" />
                  </div>
                  <div class="ei-field c-8">
                    <label class="ei-label">Work Note</label>
                    <input type="text" class="ei-input" id="drw-wl-note" placeholder="What did you complete?" />
                  </div>
                </div>
                <button type="button" class="ei-btn ei-btn-primary ei-btn-sm" id="drw-wl-save">${icon("clock", 14)}<span>Log Hours</span></button>
              </div>

              ${
                (t.work_logs || []).length
                  ? `<div class="ei-table-wrap">
                      <table class="ei-table">
                        <thead><tr><th>Member</th><th>Hrs</th><th>Note</th><th>Date</th></tr></thead>
                        <tbody>
                          ${[...t.work_logs]
                            .reverse()
                            .map((w) => `<tr><td><b>${esc(w.author)}</b></td><td class="mono">${esc(w.hours)}h</td><td>${esc(w.description)}</td><td class="small muted nowrap">${esc(w.date)}</td></tr>`)
                            .join("")}
                        </tbody>
                      </table>
                    </div>`
                  : `<div class="ei-empty">No hours logged yet. Start the live Work Timer above or log hours manually.</div>`
              }
            </div>
          </div>
        `
          : ""
      }

      ${
        tab === "discussion"
          ? `
          <div class="grid-2">
            <div class="ei-card tight stack">
              <h4>Discussion &amp; Updates</h4>
              <div class="stack-sm">
                ${
                  (t.comments || []).length
                    ? t.comments
                        .map(
                          (cm) => `
                        <div class="ei-comment">
                          <div><span class="who">${esc(cm.author || "Member")}</span><span class="when">${esc(cm.timestamp || "")}</span></div>
                          <div class="mt-8" style="white-space:pre-line;">${esc(cm.text || "")}</div>
                        </div>`
                        )
                        .join("")
                    : `<div class="ei-empty">No comments yet. Start the conversation below.</div>`
                }
              </div>
              <textarea class="ei-textarea" id="drw-cm-text" placeholder="Share an update, question, or deliverable link..."></textarea>
              <div class="row-between">
                <label class="ei-check"><input type="checkbox" id="drw-cm-email" /><span>Email Reporter &amp; Assignee</span></label>
                <button type="button" class="ei-btn ei-btn-primary ei-btn-sm" id="drw-cm-send">${icon("send", 13)}<span>Post Comment</span></button>
              </div>
            </div>

            <div class="stack">
              <div class="ei-card tight">
                <h4 class="mb-12">Deadline Negotiation History</h4>
                ${
                  (t.deadline_history || []).length
                    ? `<div class="ei-timeline">
                        ${[...t.deadline_history]
                          .reverse()
                          .map(
                            (dh) => `
                            <div class="ei-tl-item tone-violet">
                              <div><b>${esc(dh.action)}</b> · <span class="mono">${esc(dh.to_date)}</span>${dh.from_date && dh.from_date !== dh.to_date ? ` <span class="muted">(was ${esc(dh.from_date)})</span>` : ""}</div>
                              <div class="small muted">${esc(dh.timestamp)} · ${esc(dh.by)} — ${esc(dh.reason || "")}</div>
                            </div>`
                          )
                          .join("")}
                      </div>`
                    : `<div class="small muted">Target deadline: <b>${esc(t.due_date)}</b> (${esc(t.deadline_status)}).</div>`
                }
              </div>

              <div class="ei-card tight">
                <h4 class="mb-12">Workflow Audit Timeline</h4>
                ${
                  (t.assigned_history || []).length
                    ? `<div class="ei-timeline">
                        ${[...t.assigned_history]
                          .reverse()
                          .map(
                            (h) => `
                            <div class="ei-tl-item">
                              <div><b>${esc(h.from_status || "Start")} → ${esc(h.to_status || "")}</b> <span class="muted">(${esc(h.assigned_to || "Unassigned")})</span></div>
                              <div class="small muted">${esc(h.timestamp || "")} · ${esc(h.by || "System")} — ${esc(h.note || "")}</div>
                            </div>`
                          )
                          .join("")}
                      </div>`
                    : `<div class="small muted">No transitions recorded yet.</div>`
                }
              </div>
            </div>
          </div>
        `
          : ""
      }

      ${
        tab === "edit"
          ? `
          <form id="drw-edit-form" class="ei-card tight stack">
            <h4>Edit All Ticket Properties</h4>
            <div class="ei-form-grid">
              <div class="ei-field c-12">
                <label class="ei-label">Summary / Headline <span class="req">*</span></label>
                <input type="text" class="ei-input" name="summary" value="${esc(t.summary)}" required />
              </div>
              <div class="ei-field c-4">
                <label class="ei-label">Issue Type</label>
                <select class="ei-select" name="issue_type">
                  ${getAllIssueTypeNames().map((k) => `<option value="${esc(k)}" ${k === t.issue_type ? "selected" : ""}>${esc(k)}</option>`).join("")}
                </select>
              </div>
              <div class="ei-field c-4">
                <label class="ei-label">Priority</label>
                <select class="ei-select" name="priority_str">
                  ${Object.keys(cfg.priorities).map((p) => `<option value="${esc(p)}" ${p === t.priority_str ? "selected" : ""}>${esc(p)}</option>`).join("")}
                </select>
              </div>
              <div class="ei-field c-4">
                <label class="ei-label">Target Deadline <span class="req">*</span></label>
                <input type="date" class="ei-input" name="due_date" value="${esc((t.due_date || "").slice(0, 10))}" required />
              </div>
              <div class="ei-field c-6">
                <label class="ei-label">Team</label>
                <select class="ei-select" name="team">
                  ${teams.map((tm) => `<option value="${esc(tm)}" ${tm === t.team ? "selected" : ""}>${esc(tm)}</option>`).join("")}
                </select>
              </div>
              <div class="ei-field c-6">
                <label class="ei-label">Component</label>
                <select class="ei-select" name="component">
                  ${cfg.components.map((c) => `<option value="${esc(c)}" ${c === t.component ? "selected" : ""}>${esc(c)}</option>`).join("")}
                </select>
              </div>
              <div class="ei-field c-4">
                <label class="ei-label">Sprint</label>
                <select class="ei-select" name="sprint">
                  ${cfg.sprints.map((s) => `<option value="${esc(s)}" ${s === t.sprint ? "selected" : ""}>${esc(s)}</option>`).join("")}
                </select>
              </div>
              <div class="ei-field c-4">
                <label class="ei-label">Epic</label>
                <select class="ei-select" name="epic">
                  ${cfg.epics.map((ep) => `<option value="${esc(ep)}" ${ep === t.epic ? "selected" : ""}>${esc(ep)}</option>`).join("")}
                </select>
              </div>
              <div class="ei-field c-4">
                <label class="ei-label">Resolution</label>
                <select class="ei-select" name="resolution">
                  <option value="">(Unresolved)</option>
                  ${cfg.resolutions.map((r) => `<option value="${esc(r)}" ${r === t.resolution ? "selected" : ""}>${esc(r)}</option>`).join("")}
                </select>
              </div>
              <div class="ei-field c-4">
                <label class="ei-label">Story Points (Fibonacci)</label>
                <select class="ei-select" name="story_points">
                  ${[1, 2, 3, 5, 8, 13].map((p) => `<option value="${p}" ${Number(t.story_points) === p ? "selected" : ""}>${p} pts</option>`).join("")}
                </select>
              </div>
              <div class="ei-field c-4">
                <label class="ei-label">Estimated Hours</label>
                <input type="number" class="ei-input" name="estimated_hours" min="0.5" max="250" step="0.5" value="${esc(t.estimated_hours || 4)}" />
              </div>
              <div class="ei-field c-4">
                <label class="ei-label">Labels (comma-separated)</label>
                <input type="text" class="ei-input" name="labels" value="${esc((t.labels || []).join(", "))}" />
              </div>
              <div class="ei-field c-12">
                <label class="ei-label">Reference URL</label>
                <input type="text" class="ei-input" name="url" value="${esc(t.url || "")}" placeholder="https://..." />
              </div>
              <div class="ei-field c-12">
                <label class="ei-label">Requirements</label>
                <textarea class="ei-textarea" name="requirements">${esc(t.requirements || "")}</textarea>
              </div>
              <div class="ei-field c-12">
                <label class="ei-label">Description</label>
                <textarea class="ei-textarea" name="description">${esc(t.description || "")}</textarea>
              </div>
            </div>
            ${renderStoryPointGuide(false)}
            <div class="row-between">
              <span class="small muted">All changes sync immediately to workspace storage.</span>
              <button type="submit" class="ei-btn ei-btn-primary">${icon("check", 15)}<span>Save All Changes</span></button>
            </div>
          </form>
        `
          : ""
      }
    </div>
  `;

  // Bind Drawer Events
  document.getElementById("drw-close-btn")?.addEventListener("click", closeTicketDrawer);
  document.getElementById("drw-copy-id")?.addEventListener("click", () => copyText(t.id, `Copied Ticket ID ${t.id}`));
  document.getElementById("drw-copy-link")?.addEventListener("click", () => {
    const url = `${window.location.origin}/?ticket=${encodeURIComponent(t.id)}`;
    copyText(url, `Copied direct link for ${t.id}`);
  });

  bindDeadlinePanelEvents(drawer, () => {
    renderTicketDrawer();
    store.callbacks.renderAll();
  });

  document.getElementById("drw-timer-start")?.addEventListener("click", () => {
    startWorkTimer(t.id);
    toast(`Work timer started on ${t.id}`);
    renderTicketDrawer();
    store.callbacks.renderAll();
  });
  document.getElementById("drw-timer-toggle")?.addEventListener("click", () => {
    if (store.workTimer?.running) pauseWorkTimer();
    else startWorkTimer(t.id);
    renderTicketDrawer();
  });
  document.getElementById("drw-timer-log")?.addEventListener("click", () => {
    openStopWorkTimerModal();
  });

  drawer.querySelectorAll("[data-drw-tab]").forEach((b) => {
    b.addEventListener("click", () => {
      store.drawerTab = b.getAttribute("data-drw-tab");
      renderTicketDrawer();
    });
  });

  // Quick workflow save
  document.getElementById("drw-q-save")?.addEventListener("click", async (ev) => {
    const btn = ev.currentTarget;
    btn.disabled = true;
    try {
      const res = await api(`/api/tickets/${encodeURIComponent(t.id)}`, {
        method: "PUT",
        body: {
          status: document.getElementById("drw-q-status").value,
          assigned_to: document.getElementById("drw-q-assignee").value,
          priority_str: document.getElementById("drw-q-priority").value,
          transition_note: document.getElementById("drw-q-note").value,
          notify_reporter: document.getElementById("drw-q-nrep").checked,
          notify_assignee: document.getElementById("drw-q-nass").checked,
          log_history: true,
        },
      });
      syncStoreTickets(res);
      toast(`Updated ${t.id} (${res.ticket.status})`);
      renderTicketDrawer();
      store.callbacks.renderAll();
    } catch (e) {
      toast(e.message, "error");
      btn.disabled = false;
    }
  });

  // Blocker save
  document.getElementById("drw-blk-save")?.addEventListener("click", async () => {
    const blocked_by = document.getElementById("drw-blk-input").value.trim();
    try {
      const res = await api(`/api/tickets/${encodeURIComponent(t.id)}`, {
        method: "PUT",
        body: { blocked_by },
      });
      syncStoreTickets(res);
      toast("Blocker dependency updated");
      renderTicketDrawer();
      store.callbacks.renderAll();
    } catch (e) {
      toast(e.message, "error");
    }
  });

  // Subtasks
  drawer.querySelectorAll("[data-sub-toggle]").forEach((chk) => {
    chk.addEventListener("change", async () => {
      const index = Number(chk.getAttribute("data-sub-toggle"));
      const res = await api(`/api/tickets/${encodeURIComponent(t.id)}/subtasks`, {
        method: "POST",
        body: { action: "toggle", index, done: chk.checked },
      });
      syncStoreTickets(res);
      renderTicketDrawer();
      store.callbacks.renderAll();
    });
  });
  drawer.querySelectorAll("[data-sub-del]").forEach((b) => {
    b.addEventListener("click", async () => {
      const index = Number(b.getAttribute("data-sub-del"));
      const res = await api(`/api/tickets/${encodeURIComponent(t.id)}/subtasks`, {
        method: "POST",
        body: { action: "delete", index },
      });
      syncStoreTickets(res);
      renderTicketDrawer();
      store.callbacks.renderAll();
    });
  });
  document.getElementById("drw-sub-add")?.addEventListener("click", async () => {
    const inp = document.getElementById("drw-sub-new");
    const title = inp.value.trim();
    if (!title) return;
    const res = await api(`/api/tickets/${encodeURIComponent(t.id)}/subtasks`, {
      method: "POST",
      body: { action: "add", title },
    });
    syncStoreTickets(res);
    renderTicketDrawer();
    store.callbacks.renderAll();
  });

  // Manual worklog
  document.getElementById("drw-wl-save")?.addEventListener("click", async () => {
    const hours = Number(document.getElementById("drw-wl-hrs").value || 0);
    const description = document.getElementById("drw-wl-note").value.trim();
    try {
      const res = await api(`/api/tickets/${encodeURIComponent(t.id)}/worklogs`, {
        method: "POST",
        body: { hours, description },
      });
      syncStoreTickets(res);
      toast(`Logged ${hours}h on ${t.id}`);
      renderTicketDrawer();
      store.callbacks.renderAll();
    } catch (e) {
      toast(e.message, "error");
    }
  });

  // Comments
  document.getElementById("drw-cm-send")?.addEventListener("click", async (ev) => {
    const text = document.getElementById("drw-cm-text").value.trim();
    const notifyBoth = document.getElementById("drw-cm-email").checked;
    if (!text) return;
    ev.currentTarget.disabled = true;
    try {
      const res = await api(`/api/tickets/${encodeURIComponent(t.id)}/comments`, {
        method: "POST",
        body: { text, notify_reporter: notifyBoth, notify_assignee: notifyBoth },
      });
      syncStoreTickets(res);
      toast("Comment posted");
      renderTicketDrawer();
      store.callbacks.renderAll();
    } catch (e) {
      toast(e.message, "error");
      ev.currentTarget.disabled = false;
    }
  });

  // Full Edit Form
  document.getElementById("drw-edit-form")?.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const fd = new FormData(ev.currentTarget);
    const payload = Object.fromEntries(fd.entries());
    if (!payload.due_date) {
      toast("Target Deadline is required.", "error");
      return;
    }
    try {
      const res = await api(`/api/tickets/${encodeURIComponent(t.id)}`, {
        method: "PUT",
        body: payload,
      });
      syncStoreTickets(res);
      toast(`Saved all field updates on ${t.id}`);
      renderTicketDrawer();
      store.callbacks.renderAll();
    } catch (e) {
      toast(e.message, "error");
    }
  });
}

// ============================================================
// MODAL SYSTEM
// ============================================================
export function closeModal() {
  document.getElementById("modal-backdrop")?.classList.add("hidden");
  const card = document.getElementById("modal-card");
  if (card) {
    card.className = "ei-modal-card";
    card.innerHTML = "";
  }
}

function showModal(html, large = false) {
  const bd = document.getElementById("modal-backdrop");
  const card = document.getElementById("modal-card");
  if (!bd || !card) return null;
  card.className = `ei-modal-card${large ? " lg" : ""}`;
  card.innerHTML = html;
  bd.classList.remove("hidden");
  card.querySelectorAll("[data-modal-close]").forEach((b) => b.addEventListener("click", closeModal));
  return card;
}

// 1. STOP & LOG ACTIVE WORK TIMER MODAL
export function openStopWorkTimerModal() {
  const wt = store.workTimer;
  if (!wt) return;
  pauseWorkTimer();
  const elapsedSec = getWorkTimerElapsedSec();
  const computedHrs = Math.max(0.1, Math.round((elapsedSec / 3600) * 100) / 100);
  const t = store.data?.tickets?.find((x) => x.id === wt.ticketId);

  const card = showModal(`
    <div class="ei-modal-head">
      <h3>${icon("timer", 18)} Log Tracked Work Session — ${esc(wt.ticketId)}</h3>
      <button type="button" class="ei-icon-btn sm" data-modal-close>${icon("close", 15)}</button>
    </div>
    <div class="ei-modal-body">
      <div class="ei-soft">
        <div class="small muted">Ticket</div>
        <div style="font-weight:700;">[${esc(wt.ticketId)}] ${esc(t?.summary || "")}</div>
        <div class="small muted mt-8">Tracked Stopwatch Time: <strong class="mono">${formatHMS(elapsedSec)}</strong></div>
      </div>
      <div class="ei-form-grid">
        <div class="ei-field c-4">
          <label class="ei-label">Hours to Log</label>
          <input type="number" class="ei-input" id="wt-log-hours" min="0.05" max="24" step="0.05" value="${computedHrs}" />
        </div>
        <div class="ei-field c-8">
          <label class="ei-label">Work Summary Note</label>
          <input type="text" class="ei-input" id="wt-log-note" placeholder="Describe what was completed during this timer session..." value="Timed work session (${formatHMS(elapsedSec)})" />
        </div>
      </div>
    </div>
    <div class="ei-modal-foot">
      <button type="button" class="ei-btn ei-btn-danger ei-btn-sm" id="wt-discard">Discard Timer</button>
      <button type="button" class="ei-btn ei-btn-sm" data-modal-close>Keep Paused</button>
      <button type="button" class="ei-btn ei-btn-primary ei-btn-sm" id="wt-save-log">${icon("check", 14)}<span>Save &amp; Log Time</span></button>
    </div>
  `);

  card?.querySelector("#wt-discard")?.addEventListener("click", () => {
    clearWorkTimer();
    closeModal();
    renderTicketDrawer();
    store.callbacks.renderAll();
  });

  card?.querySelector("#wt-save-log")?.addEventListener("click", async (ev) => {
    ev.currentTarget.disabled = true;
    const hours = Number(document.getElementById("wt-log-hours").value || computedHrs);
    const description = document.getElementById("wt-log-note").value.trim();
    try {
      const res = await api(`/api/tickets/${encodeURIComponent(wt.ticketId)}/worklogs`, {
        method: "POST",
        body: { hours, description },
      });
      syncStoreTickets(res);
      clearWorkTimer();
      closeModal();
      toast(`Logged ${hours}h to ${wt.ticketId}`);
      renderTicketDrawer();
      store.callbacks.renderAll();
    } catch (e) {
      toast(e.message, "error");
      ev.currentTarget.disabled = false;
    }
  });
}

// 2. UNIFIED LOGIN MODAL
export function openLoginModal(destination = "Ei Workspace", onSuccess = null) {
  const card = showModal(`
    <div class="ei-modal-head">
      <h3>Sign in to ${esc(destination)}</h3>
      <button type="button" class="ei-icon-btn sm" data-modal-close>${icon("close", 15)}</button>
    </div>
    <form id="modal-login-form">
      <div class="ei-modal-body">
        <div class="ei-login-hero" style="margin-bottom:4px;">
          <div class="logo">Ei</div>
          <h2>Ei Workspace</h2>
          <p>Sign in with your Work Email, User ID, Name, or <code>admin</code></p>
        </div>
        <div class="ei-field">
          <label class="ei-label">Work Email or User ID</label>
          <input type="text" class="ei-input" id="ml-ident" placeholder="e.g. vijeta@ei.study, priya.sharma@ei.study, or admin" autofocus />
        </div>
        <div class="ei-field">
          <label class="ei-label">Password</label>
          <input type="password" class="ei-input" id="ml-pwd" placeholder="Enter password" />
        </div>
      </div>
      <div class="ei-modal-foot">
        <button type="button" class="ei-btn" data-modal-close>Cancel</button>
        <button type="submit" class="ei-btn ei-btn-primary">${icon("login", 15)}<span>Sign In</span></button>
      </div>
    </form>
  `);

  card?.querySelector("#modal-login-form")?.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const identifier = document.getElementById("ml-ident").value.trim();
    const password = document.getElementById("ml-pwd").value;
    try {
      const res = await api("/api/auth/login", { method: "POST", body: { identifier, password } });
      persistUser(res.user);
      // Reload bootstrap so admin fields sync if admin signed in
      const boot = await api("/api/bootstrap");
      store.data = boot;
      closeModal();
      toast(`Welcome back, ${res.user.name}`);
      if (onSuccess) onSuccess(res.user);
      store.callbacks.renderAll();
    } catch (e) {
      toast(e.message, "error");
    }
  });
}

// 3. PRE-SUBMIT REVIEW & CONFIRMATION MODAL
export async function openConfirmSubmissionModal(ticketPayload, notifications, onConfirmed) {
  let senderLabel = store.data?.config?.sender_email || "Workspace Email";
  try {
    const sp = await api("/api/sender-preview", {
      method: "POST",
      body: { assigned_to: ticketPayload.assigned_to, mode: "create" },
    });
    senderLabel = sp.display_label;
  } catch {
    /* fallback */
  }

  const targets = [];
  if (notifications.notify_user) targets.push(`Requester (${ticketPayload.email})`);
  if (notifications.notify_ass && ticketPayload.assigned_to !== "Unassigned") targets.push(`Assignee (${ticketPayload.assigned_to})`);
  if (notifications.notify_adm) targets.push(`Workspace Admin (${store.data?.config?.sender_email || "admin"})`);
  if (notifications.cc_str?.trim()) targets.push(`CC (${notifications.cc_str.trim()})`);

  const card = showModal(
    `
    <div class="ei-modal-head">
      <h3>${icon("clipboard_check", 18)} Review &amp; Confirm Ticket Submission</h3>
      <button type="button" class="ei-icon-btn sm" data-modal-close>${icon("close", 15)}</button>
    </div>
    <div class="ei-modal-body">
      <div class="ei-soft" style="border-left:4px solid var(--brand);">
        <div class="row mb-8" style="gap:6px;">
          <span class="pill ${issueTypeTone(ticketPayload.issue_type)}">${esc(ticketPayload.issue_type)}</span>
          <span class="pill ${priorityTone(ticketPayload.priority_str)}">${esc(ticketPayload.priority_str)} Priority</span>
          <span class="pill tone-teal">${icon("calendar", 12)}<span>Deadline: ${esc(ticketPayload.due_date)}</span></span>
          <span class="chip">${esc(ticketPayload.story_points)} pts</span>
          <span class="chip">${esc(ticketPayload.sprint)}</span>
        </div>
        <h3>${esc(ticketPayload.summary)}</h3>
      </div>

      <div class="grid-2 small">
        <div class="stack-sm">
          <div><strong>Requester:</strong> ${esc(ticketPayload.name)} (<code>${esc(ticketPayload.email)}</code>)</div>
          <div><strong>Category:</strong> ${esc(ticketPayload.type)}</div>
          <div><strong>Team:</strong> ${esc(ticketPayload.team)}</div>
        </div>
        <div class="stack-sm">
          <div><strong>Assignee:</strong> ${esc(ticketPayload.assigned_to)}</div>
          <div><strong>Target Deadline:</strong> <b>${esc(formatFriendlyDate(ticketPayload.due_date))}</b> (Awaiting Acceptance)</div>
          <div><strong>Starter Checklist:</strong> ${(ticketPayload.subtasks || []).length} item(s)</div>
        </div>
      </div>

      <div class="ei-soft small">
        <div><strong>Requirements:</strong></div>
        <div style="white-space:pre-line;" class="muted mt-8">${esc(ticketPayload.requirements)}</div>
      </div>

      ${
        (ticketPayload.subtasks || []).length
          ? `<div class="ei-soft small">
              <div><strong>Attached Checklist (${ticketPayload.subtasks.length} item${ticketPayload.subtasks.length > 1 ? "s" : ""}):</strong></div>
              <ul style="margin:6px 0 0 18px; padding:0; color:var(--ink-2);">
                ${ticketPayload.subtasks.map((s) => `<li>${esc(typeof s === "string" ? s : s?.title || "")}</li>`).join("")}
              </ul>
            </div>`
          : ""
      }

      <div class="ei-banner tone-teal" style="margin-bottom:0;">
        ${icon("mail", 18)}
        <div class="small">
          <div><strong>Email Sending From:</strong> ${esc(senderLabel)}</div>
          <div><strong>Who Will Be Notified:</strong> ${esc(targets.length ? targets.join(", ") : "Saved in workspace without sending emails")}</div>
        </div>
      </div>
    </div>
    <div class="ei-modal-foot">
      <button type="button" class="ei-btn" data-modal-close>Back &amp; Edit</button>
      <button type="button" class="ei-btn ei-btn-primary" id="cfm-submit-go">${icon("check_circle", 15)}<span>Confirm &amp; Create Ticket</span></button>
    </div>
  `,
    true
  );

  card?.querySelector("#cfm-submit-go")?.addEventListener("click", async (ev) => {
    const btn = ev.currentTarget;
    btn.disabled = true;
    btn.innerHTML = `<span>Submitting...</span>`;
    try {
      const res = await api("/api/tickets", {
        method: "POST",
        body: { ...ticketPayload, notifications },
      });
      syncStoreTickets(res);
      store.receipt = {
        title: "Ticket Created & Confirmed",
        ticket_id: res.ticket.id,
        subtitle: `${res.ticket.summary} · Deadline: ${res.ticket.due_date} · Owner: ${res.ticket.assigned_to}`,
        delivery_report: res.delivery_report || [],
        timestamp: res.ticket.timestamp,
      };
      closeModal();
      toast(`Created ticket ${res.ticket.id}`);
      onConfirmed?.(res.ticket);
      store.callbacks.renderAll();
    } catch (e) {
      toast(e.message, "error");
      btn.disabled = false;
      btn.innerHTML = `${icon("check_circle", 15)}<span>Confirm & Create Ticket</span>`;
    }
  });
}

// 4. QUICK ADD ISSUE MODAL (CASCADING ASSIGNEE -> ISSUE TYPE -> CHECKLIST)
export function openQuickCreateModal() {
  const cfg = store.data.config;
  const templates = cfg.templates || [];
  const teams = store.data.org?.teams || [];
  const activeUsers = (store.data.users || []).filter((u) => u.status !== "Inactive").map((u) => u.name);
  const byAssigneeMap = store.data?.issue_checklists?.by_assignee || {};
  const defaultDue = cfg.suggested_deadlines?.Medium || new Date(Date.now() + 5 * 86400000).toISOString().slice(0, 10);

  let currentTpl = null;
  let qcAssignee = "";
  let qcIssueType = "";
  let qcChecklist = []; // [{ title, included }]

  const card = showModal(
    `
    <div class="ei-modal-head">
      <h3>${icon("plus", 18)} Quick Add Ticket</h3>
      <button type="button" class="ei-icon-btn sm" data-modal-close>${icon("close", 15)}</button>
    </div>
    <form id="qc-modal-form">
      <div class="ei-modal-body">
        <div class="ei-field">
          <label class="ei-label">Starter Template (Optional — 1-click prefill)</label>
          <select class="ei-select" id="qc-tpl">
            <option value="">Blank Ticket</option>
            ${templates.map((tp) => `<option value="${esc(tp.id)}">${esc(tp.label)} (${esc(tp.tag)})</option>`).join("")}
          </select>
        </div>
        <div class="ei-form-grid">
          <div class="ei-field c-12">
            <label class="ei-label">Ticket Headline / Summary <span class="req">*</span></label>
            <input type="text" class="ei-input" id="qc-summary" placeholder="Concise summary of what needs to be delivered" required />
          </div>
          <div class="ei-field c-12">
            <div id="qc-cascade-box" class="ei-cascade-box"></div>
          </div>
          <div class="ei-field c-4">
            <label class="ei-label">Priority</label>
            <select class="ei-select" id="qc-pri">
              ${Object.keys(cfg.priorities).map((p) => `<option value="${esc(p)}" ${p === "Medium" ? "selected" : ""}>${esc(p)}</option>`).join("")}
            </select>
          </div>
          <div class="ei-field c-4">
            <label class="ei-label">Target Deadline <span class="req">*</span></label>
            <input type="date" class="ei-input" id="qc-due" value="${esc(defaultDue)}" required />
          </div>
          <div class="ei-field c-4">
            <label class="ei-label">Story Points</label>
            <select class="ei-select" id="qc-pts">
              ${[1, 2, 3, 5, 8, 13].map((p) => `<option value="${p}" ${p === 2 ? "selected" : ""}>${p} pts</option>`).join("")}
            </select>
          </div>
          <div class="ei-field c-6">
            <label class="ei-label">Sprint</label>
            <select class="ei-select" id="qc-sprint">
              ${cfg.sprints.map((s) => `<option value="${esc(s)}">${esc(s)}</option>`).join("")}
            </select>
          </div>
          <div class="ei-field c-6">
            <label class="ei-label">Team</label>
            <select class="ei-select" id="qc-team">
              ${teams.map((tm) => `<option value="${esc(tm)}">${esc(tm)}</option>`).join("")}
            </select>
          </div>
          <div class="ei-field c-12">
            <label class="ei-label">Requirements / Acceptance Criteria</label>
            <textarea class="ei-textarea" id="qc-req" placeholder="Key deliverables, metrics, or links..."></textarea>
          </div>
        </div>
        <label class="ei-check"><input type="checkbox" id="qc-notify" checked /><span>Send Email Notification to Assignee</span></label>
      </div>
      <div class="ei-modal-foot">
        <button type="button" class="ei-btn" data-modal-close>Cancel</button>
        <button type="submit" class="ei-btn ei-btn-primary">${icon("clipboard_check", 15)}<span>Review &amp; Confirm</span></button>
      </div>
    </form>
  `,
    true
  );

  function loadQcChecklist() {
    const res = getChecklistForAssigneeType(qcAssignee, qcIssueType);
    const merged = [];
    const seen = new Set();
    for (const item of res.items || []) {
      const clean = String(item || "").trim();
      if (clean && !seen.has(clean.toLowerCase())) {
        seen.add(clean.toLowerCase());
        merged.push({ title: clean, included: true });
      }
    }
    for (const s of currentTpl?.subtasks || []) {
      const clean = String(typeof s === "string" ? s : s?.title || "").trim();
      if (clean && !seen.has(clean.toLowerCase())) {
        seen.add(clean.toLowerCase());
        merged.push({ title: clean, included: true });
      }
    }
    qcChecklist = merged;
  }

  function renderQcCascade() {
    const box = card?.querySelector("#qc-cascade-box");
    if (!box) return;
    const opts = qcAssignee ? getAssigneeIssueTypeOptions(qcAssignee) : null;
    const selObj = opts ? opts.all.find((x) => x.name.toLowerCase() === qcIssueType.toLowerCase()) || null : null;

    box.innerHTML = `
      <div class="ei-form-grid">
        <div class="ei-field ${qcAssignee ? "c-6" : "c-12"}">
          <label class="ei-label">1. Select Assignee <span class="req">*</span></label>
          <select class="ei-select" id="qc-ass" required>
            <option value="" ${!qcAssignee ? "selected" : ""}>-- Choose Assignee to load Issue Types --</option>
            <option value="Unassigned" ${qcAssignee === "Unassigned" ? "selected" : ""}>Unassigned (Standard Issue Types)</option>
            ${activeUsers
              .map((u) => {
                const cnt = (byAssigneeMap[u] || []).length;
                return `<option value="${esc(u)}" ${qcAssignee === u ? "selected" : ""}>${esc(u)}${cnt ? ` (${cnt} custom)` : ""}</option>`;
              })
              .join("")}
          </select>
        </div>
        ${
          qcAssignee
            ? `<div class="ei-field c-6">
                <label class="ei-label">2. Issue Type <span class="req">*</span></label>
                <select class="ei-select" id="qc-type" required>
                  ${
                    opts.custom.length
                      ? `<optgroup label="${esc(qcAssignee)}'s Issue Types">
                          ${opts.custom
                            .map((it) => `<option value="${esc(it.name)}" ${it.name.toLowerCase() === qcIssueType.toLowerCase() ? "selected" : ""}>${esc(it.name)} (${it.checklist.length} items)</option>`)
                            .join("")}
                        </optgroup>`
                      : ""
                  }
                  <optgroup label="Standard Issue Types">
                    ${opts.standard
                      .map((it) => `<option value="${esc(it.name)}" ${it.name.toLowerCase() === qcIssueType.toLowerCase() ? "selected" : ""}>${esc(it.name)}</option>`)
                      .join("")}
                  </optgroup>
                </select>
              </div>`
            : `<div class="ei-field c-12">
                <div class="ei-cascade-hint">${icon("arrow_right", 13)}<span>Select an <b>Assignee</b> above to reveal their Issue Types &amp; Checklist.</span></div>
              </div>`
        }
      </div>
      ${
        qcAssignee && qcIssueType
          ? `<div class="ei-cascade-checklist mt-12">
              <div class="row-between mb-8">
                <strong style="font-size:0.82rem;">3. Checklist for "${esc(qcIssueType)}" (${qcChecklist.filter((c) => c.included).length})</strong>
                <span class="pill ${selObj?.source === "assignee" ? "tone-violet" : "tone-slate"}">${selObj?.source === "assignee" ? `${esc(qcAssignee)}'s Checklist` : "Default"}</span>
              </div>
              <div class="stack-sm mb-8">
                ${
                  qcChecklist.length
                    ? qcChecklist
                        .map(
                          (c, idx) => `
                          <div class="ei-chk-builder-row">
                            <label class="ei-check grow">
                              <input type="checkbox" ${c.included ? "checked" : ""} data-qc-chk-toggle="${idx}" />
                              <span class="small" style="${c.included ? "" : "text-decoration:line-through; opacity:0.55;"}">${esc(c.title)}</span>
                            </label>
                            <button type="button" class="ei-icon-btn sm" data-qc-chk-del="${idx}">${icon("close", 11)}</button>
                          </div>`
                        )
                        .join("")
                    : `<div class="small muted">No checklist items yet.</div>`
                }
              </div>
              <div class="row" style="gap:6px;">
                <input type="text" class="ei-input grow" id="qc-add-chk-in" placeholder="Add checklist item..." style="height:32px; font-size:0.8rem;" />
                <button type="button" class="ei-btn ei-btn-xs" id="qc-add-chk-btn">${icon("plus", 11)}<span>Add</span></button>
              </div>
            </div>`
          : ""
      }
    `;

    box.querySelector("#qc-ass")?.addEventListener("change", (ev) => {
      qcAssignee = ev.target.value;
      if (qcAssignee) {
        const nextOpts = getAssigneeIssueTypeOptions(qcAssignee);
        qcIssueType = (nextOpts.custom.length ? nextOpts.custom[0].name : "") || currentTpl?.issue_type || nextOpts.all[0]?.name || "Task";
        loadQcChecklist();
      } else {
        qcIssueType = "";
        qcChecklist = [];
      }
      renderQcCascade();
    });

    box.querySelector("#qc-type")?.addEventListener("change", (ev) => {
      qcIssueType = ev.target.value;
      loadQcChecklist();
      renderQcCascade();
    });

    box.querySelectorAll("[data-qc-chk-toggle]").forEach((cb) =>
      cb.addEventListener("change", () => {
        const idx = Number(cb.getAttribute("data-qc-chk-toggle"));
        if (qcChecklist[idx]) {
          qcChecklist[idx].included = cb.checked;
          renderQcCascade();
        }
      })
    );
    box.querySelectorAll("[data-qc-chk-del]").forEach((b) =>
      b.addEventListener("click", () => {
        qcChecklist.splice(Number(b.getAttribute("data-qc-chk-del")), 1);
        renderQcCascade();
      })
    );
    const addQcItem = () => {
      const inp = box.querySelector("#qc-add-chk-in");
      const v = inp?.value?.trim() || "";
      if (!v) return;
      qcChecklist.push({ title: v, included: true });
      renderQcCascade();
      box.querySelector("#qc-add-chk-in")?.focus();
    };
    box.querySelector("#qc-add-chk-btn")?.addEventListener("click", addQcItem);
    box.querySelector("#qc-add-chk-in")?.addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        addQcItem();
      }
    });
  }

  renderQcCascade();

  card?.querySelector("#qc-pri")?.addEventListener("change", (ev) => {
    const sug = cfg.suggested_deadlines?.[ev.target.value];
    const dueEl = document.getElementById("qc-due");
    if (sug && dueEl) dueEl.value = sug;
  });

  card?.querySelector("#qc-tpl")?.addEventListener("change", (ev) => {
    const tpl = templates.find((x) => x.id === ev.target.value) || null;
    currentTpl = tpl;
    if (!tpl) return;
    document.getElementById("qc-summary").value = tpl.summary;
    document.getElementById("qc-pri").value = tpl.priority;
    document.getElementById("qc-pts").value = String(tpl.story_points);
    if (teams.includes(tpl.team)) document.getElementById("qc-team").value = tpl.team;
    document.getElementById("qc-req").value = tpl.requirements;
    const sug = cfg.suggested_deadlines?.[tpl.priority];
    if (sug) document.getElementById("qc-due").value = sug;
    if (qcAssignee) {
      qcIssueType = tpl.issue_type || qcIssueType;
      loadQcChecklist();
      renderQcCascade();
    }
  });

  card?.querySelector("#qc-modal-form")?.addEventListener("submit", (ev) => {
    ev.preventDefault();
    if (!qcAssignee || !qcIssueType) {
      toast("Please choose an Assignee and Issue Type first.", "error");
      return;
    }
    const pri = document.getElementById("qc-pri").value;
    const pts = Number(document.getElementById("qc-pts").value || 2);
    const payload = {
      mode: "quick_modal",
      summary: document.getElementById("qc-summary").value.trim(),
      issue_type: qcIssueType,
      priority_str: pri,
      due_date: document.getElementById("qc-due").value,
      assigned_to: qcAssignee,
      story_points: pts,
      estimated_hours: pts * 2,
      sprint: document.getElementById("qc-sprint").value,
      team: document.getElementById("qc-team").value,
      requirements: document.getElementById("qc-req").value.trim(),
      type: currentTpl?.support_type || cfg.support_types[0],
      description: currentTpl?.description || "Created via Quick Add modal.",
      epic: currentTpl?.epic || cfg.epics[0],
      component: currentTpl?.component || "General",
      subtasks: qcChecklist.filter((c) => c.included && c.title).map((c) => c.title),
      apply_default_checklist: false,
      name: store.user?.name || "Workspace Member",
      email: store.user?.email || cfg.sender_email,
      source_note: "Created via Quick Add",
    };
    const notifyAss = document.getElementById("qc-notify").checked;
    openConfirmSubmissionModal(payload, { notify_user: false, notify_ass: notifyAss, notify_adm: false, cc_str: "" });
  });
}

// 5. INTERACTIVE 7-STEP GUIDED TOUR MODAL
export function openGuidedTourModal(stepIdx = 0) {
  const steps = store.data?.guide?.tour_steps || [];
  if (!steps.length) return;
  const idx = Math.max(0, Math.min(steps.length - 1, stepIdx));
  const step = steps[idx];
  const pct = Math.round(((idx + 1) / steps.length) * 100);

  const card = showModal(
    `
    <div class="ei-modal-head">
      <h3>Interactive Workspace Tour · Step ${idx + 1} of ${steps.length}</h3>
      <button type="button" class="ei-icon-btn sm" data-modal-close>${icon("close", 15)}</button>
    </div>
    <div class="ei-modal-body">
      <div class="ei-progress"><div style="width:${pct}%"></div></div>
      <div class="ei-tour-hero">
        <div class="ic">${icon(step.svg || "sparkles", 24)}</div>
        <div>
          <h2>${esc(step.title)}</h2>
          <div style="font-size:0.84rem; opacity:0.86; margin-top:2px;">${esc(step.subtitle)}</div>
        </div>
      </div>
      <div class="ei-soft"><strong>Why this matters:</strong> ${esc(step.why)}</div>
      <div class="stack-sm">
        ${(step.bullets || [])
          .map(
            (b, i) => `
            <div class="step-card">
              <div class="h"><span class="step-num">${i + 1}</span><span style="font-weight:500; font-family:var(--f-body);">${esc(b)}</span></div>
            </div>`
          )
          .join("")}
      </div>
    </div>
    <div class="ei-modal-foot">
      <button type="button" class="ei-btn" id="tour-prev" ${idx === 0 ? "disabled" : ""}>${icon("arrow_left", 14)}<span>Previous</span></button>
      <button type="button" class="ei-btn" id="tour-jump">${icon("external_link", 14)}<span>Open This View</span></button>
      ${
        idx < steps.length - 1
          ? `<button type="button" class="ei-btn ei-btn-primary" id="tour-next"><span>Next Step</span>${icon("arrow_right", 14)}</button>`
          : `<button type="button" class="ei-btn ei-btn-primary" data-modal-close>${icon("check_circle", 14)}<span>Finish Tour</span></button>`
      }
    </div>
  `,
    true
  );

  card?.querySelector("#tour-prev")?.addEventListener("click", () => openGuidedTourModal(idx - 1));
  card?.querySelector("#tour-next")?.addEventListener("click", () => openGuidedTourModal(idx + 1));
  card?.querySelector("#tour-jump")?.addEventListener("click", () => {
    closeModal();
    if (step.target_product === "apps") {
      if (store.product === "apps") {
        store.callbacks.navigate("apps", step.target_page || "explore");
      } else {
        window.open("/Ajwine/app&guide", "_blank", "noopener");
      }
    } else {
      if (store.product === "ajwine") {
        store.callbacks.navigate("ajwine", step.target_page || "overview");
      } else {
        window.open(`/Ajwine?tab=${encodeURIComponent(step.target_page || "overview")}`, "_blank", "noopener");
      }
    }
  });
}

// 6. PLATFORM QUICK-VIEW MODAL (FOR EI APPS & GUIDES)
export function openToolQuickViewModal(tool) {
  const validUrl = /^https?:\/\//i.test(String(tool.url || "").trim());
  const tone = categoryTone(tool.type);
  const steps = parseUsageSteps(tool.usage).slice(0, 4);

  const card = showModal(
    `
    <div class="ei-modal-head">
      <div class="row" style="gap:12px;">
        <div class="app-icon ${tone}">${icon(toolIconName(tool), 20)}</div>
        <div>
          <h3>${esc(tool.title)}</h3>
          <div class="row mt-8" style="gap:6px;">
            <span class="pill ${tone}">${esc(tool.type || "Platform")}</span>
            <span class="pill ${validUrl ? "tone-emerald" : "tone-amber"}">${validUrl ? "Live Production" : "Upcoming Release"}</span>
          </div>
        </div>
      </div>
      <button type="button" class="ei-icon-btn sm" data-modal-close>${icon("close", 15)}</button>
    </div>
    <div class="ei-modal-body">
      ${
        validUrl
          ? `<div class="ei-soft row-between">
              <code class="small" style="word-break:break-all;">${esc(tool.url)}</code>
              <button type="button" class="ei-btn ei-btn-xs" id="qv-copy-url">${icon("copy", 12)}<span>Copy URL</span></button>
            </div>`
          : `<div class="ei-soft small muted">Release status: <b>${esc(tool.url || "Upcoming")}</b> — live link will appear once deployed.</div>`
      }
      <div>
        <h4 class="mb-8">Platform Overview</h4>
        <div style="white-space:pre-line; font-size:0.86rem; color:var(--ink-2);">${esc(tool.description || "")}</div>
      </div>
      <div>
        <h4 class="mb-8">Quick-Start Operating Steps</h4>
        <div class="stack-sm">
          ${steps
            .map(
              (s, i) => `
              <div class="step-card">
                <div class="h"><span class="step-num">${i + 1}</span><span>${esc(s.heading)}</span></div>
                <div class="b">${esc(s.body)}</div>
              </div>`
            )
            .join("")}
        </div>
      </div>
    </div>
    <div class="ei-modal-foot">
      <a class="ei-btn" href="/Ajwine?tab=create&amp;tool=${encodeURIComponent(tool.title)}" target="_blank" rel="noopener">${icon("ticket", 14)}<span>Request Tool Support ↗</span></a>
      <button type="button" class="ei-btn" id="qv-open-manual">${icon("book_open", 14)}<span>Full Guide &amp; Checklist</span></button>
      ${
        validUrl
          ? `<a class="ei-btn ei-btn-primary" href="${esc(tool.url)}" target="_blank" rel="noopener">${icon("external_link", 14)}<span>Launch Platform</span></a>`
          : ""
      }
    </div>
  `,
    true
  );

  card?.querySelector("#qv-copy-url")?.addEventListener("click", () => copyText(tool.url, "Copied platform URL"));
  card?.querySelector("#qv-open-manual")?.addEventListener("click", () => {
    closeModal();
    store.selectedGuideTitle = tool.title;
    store.callbacks.navigate("apps", "manuals");
  });
}

// 7. BACKLOG EMAIL NOTIFICATION & DAILY DIGEST MODAL
export function openBacklogNotifyModal() {
  const savedCfg = store.data?.backlog_notify_config || {};
  let scope = savedCfg.scope || "backlog_only";
  let includeReporters = savedCfg.include_reporters !== false;
  let autoDaily = savedCfg.auto_daily_enabled !== false;
  let dailyHour = Number.isFinite(Number(savedCfg.daily_hour)) ? Number(savedCfg.daily_hour) : 9;
  let previewData = null;

  const hoursOpts = Array.from({ length: 13 }, (_, i) => i + 7);

  const card = showModal(
    `
    <div class="ei-modal-head">
      <div class="row" style="gap:10px;">
        <div class="app-icon tone-violet" style="width:36px; height:36px;">${icon("mail", 18)}</div>
        <div>
          <h3>Notify Users of Backlogs</h3>
          <div class="small muted">Send backlog email digests to assignees, teams &amp; requesters — plus automatic daily reminders</div>
        </div>
      </div>
      <button type="button" class="ei-icon-btn sm" data-modal-close>${icon("close", 15)}</button>
    </div>
    <div class="ei-modal-body">
      <div class="ei-soft stack-sm">
        <div class="row-between" style="gap:12px;">
          <div class="ei-field grow" style="min-width:210px;">
            <label class="ei-label">Which backlog tickets to include</label>
            <select class="ei-select" id="bn-scope">
              <option value="backlog_only" ${scope === "backlog_only" ? "selected" : ""}>Backlog Stage Only</option>
              <option value="all_pending" ${scope === "all_pending" ? "selected" : ""}>All Backlog + Pending / Overdue Tickets</option>
            </select>
          </div>
          <label class="ei-check" style="margin-top:18px;">
            <input type="checkbox" id="bn-inc-rep" ${includeReporters ? "checked" : ""} />
            <span>Also notify ticket requesters</span>
          </label>
        </div>
      </div>

      <div id="bn-preview-box" class="stack-sm">
        <div class="small muted">Loading recipient preview...</div>
      </div>

      <div class="ei-card tight stack-sm" style="background:var(--surface-2);">
        <div class="row-between">
          <div>
            <strong style="font-size:0.86rem;">Automatic Daily Backlog Mail</strong>
            <div class="small muted">Also notifies users automatically whenever any ticket enters the Backlog stage.</div>
          </div>
          <label class="ei-check">
            <input type="checkbox" id="bn-auto-daily" ${autoDaily ? "checked" : ""} />
            <span>Enabled</span>
          </label>
        </div>
        <div class="row-between" style="gap:10px;">
          <div class="row" style="gap:8px;">
            <span class="small muted">Daily send time:</span>
            <select class="ei-select" id="bn-daily-hour" style="width:120px; height:32px; font-size:0.8rem;">
              ${hoursOpts
                .map((h) => `<option value="${h}" ${h === dailyHour ? "selected" : ""}>${String(h).padStart(2, "0")}:00</option>`)
                .join("")}
            </select>
          </div>
          <button type="button" class="ei-btn ei-btn-xs" id="bn-save-cfg">${icon("check", 12)}<span>Save Schedule</span></button>
        </div>
        ${
          savedCfg.last_sent_at
            ? `<div class="small muted">Last sent: <b>${esc(savedCfg.last_sent_at)}</b>${savedCfg.last_summary ? ` — ${esc(savedCfg.last_summary)}` : ""}</div>`
            : ""
        }
      </div>
    </div>
    <div class="ei-modal-foot">
      <button type="button" class="ei-btn" data-modal-close>Cancel</button>
      <button type="button" class="ei-btn ei-btn-primary" id="bn-send-now" disabled>
        ${icon("send", 14)}<span>Send Backlog Emails Now</span>
      </button>
    </div>
  `,
    true
  );

  async function refreshPreview() {
    const box = card?.querySelector("#bn-preview-box");
    const sendBtn = card?.querySelector("#bn-send-now");
    if (!box) return;
    box.innerHTML = `<div class="small muted">Calculating recipients...</div>`;
    if (sendBtn) sendBtn.disabled = true;

    try {
      const res = await api("/api/backlogs/notify-preview", {
        method: "POST",
        body: { scope, include_reporters: includeReporters },
      });
      previewData = res;
      const recs = res.recipients || [];
      if (!recs.length) {
        box.innerHTML = `
          <div class="ei-empty" style="padding:20px;">
            <div>No active backlog tickets matched this scope. Switch to <b>All Backlog + Pending / Overdue</b> to notify users of all pending items.</div>
          </div>`;
        if (sendBtn) sendBtn.disabled = true;
        return;
      }

      box.innerHTML = `
        <div class="row-between">
          <div class="small"><b>${res.total_tickets}</b> ticket(s) will be emailed to <b>${res.total_recipients}</b> user(s)</div>
          <span class="pill tone-violet">${scope === "all_pending" ? "All Pending + Backlog" : "Backlog Stage"}</span>
        </div>
        <div class="ei-table-wrap" style="max-height:220px; overflow-y:auto;">
          <table class="ei-table">
            <thead>
              <tr><th>Recipient</th><th>Email</th><th>Items</th><th>Ticket IDs</th></tr>
            </thead>
            <tbody>
              ${recs
                .map(
                  (r) => `
                  <tr>
                    <td><b>${esc(r.name)}</b></td>
                    <td class="small muted">${esc(r.email)}</td>
                    <td class="nowrap small">
                      ${r.assigned_count ? `<span class="pill tone-teal">${r.assigned_count} Assigned</span>` : ""}
                      ${r.unassigned_count ? `<span class="pill tone-amber">${r.unassigned_count} Team</span>` : ""}
                      ${r.reported_count ? `<span class="pill tone-slate">${r.reported_count} Submitted</span>` : ""}
                    </td>
                    <td class="mono small">${esc((r.ticket_ids || []).join(", "))}</td>
                  </tr>`
                )
                .join("")}
            </tbody>
          </table>
        </div>
      `;
      if (sendBtn) {
        sendBtn.disabled = false;
        sendBtn.innerHTML = `${icon("send", 14)}<span>Send to ${res.total_recipients} User(s)</span>`;
      }
    } catch (err) {
      box.innerHTML = `<div class="ei-banner tone-rose">${icon("alert_circle", 16)}<span>${esc(err.message)}</span></div>`;
    }
  }

  card?.querySelector("#bn-scope")?.addEventListener("change", (e) => {
    scope = e.target.value;
    refreshPreview();
  });
  card?.querySelector("#bn-inc-rep")?.addEventListener("change", (e) => {
    includeReporters = e.target.checked;
    refreshPreview();
  });

  card?.querySelector("#bn-save-cfg")?.addEventListener("click", async (e) => {
    const btn = e.currentTarget;
    btn.disabled = true;
    try {
      const res = await api("/api/backlogs/notify-config", {
        method: "PUT",
        body: {
          auto_daily_enabled: Boolean(card.querySelector("#bn-auto-daily")?.checked),
          daily_hour: Number(card.querySelector("#bn-daily-hour")?.value || 9),
          scope,
          include_reporters: includeReporters,
        },
      });
      if (store.data) store.data.backlog_notify_config = res.config;
      toast("Backlog mail schedule saved");
    } catch (err) {
      toast(err.message, "error");
    } finally {
      btn.disabled = false;
    }
  });

  card?.querySelector("#bn-send-now")?.addEventListener("click", async (e) => {
    const btn = e.currentTarget;
    btn.disabled = true;
    btn.innerHTML = `<span class="ei-spinner" style="width:14px;height:14px;border-width:2px;"></span><span>Sending...</span>`;
    try {
      const res = await api("/api/backlogs/notify", {
        method: "POST",
        body: { scope, include_reporters: includeReporters },
      });
      syncStoreTickets(res);
      if (store.data && res.config) store.data.backlog_notify_config = res.config;
      store.receipt = {
        title: `Backlog Emails Dispatched (${res.sent_count || 0}/${res.total_recipients || 0} sent)`,
        subtitle: `${res.total_tickets || 0} backlog ticket(s) summarized across ${res.total_recipients || 0} user(s)`,
        delivery_report: res.delivery_report || [],
        timestamp: new Date().toISOString().slice(0, 16).replace("T", " "),
      };
      closeModal();
      toast(`Sent backlog digest to ${res.sent_count || 0} user(s)`);
      store.callbacks.renderAll();
    } catch (err) {
      toast(err.message, "error");
      btn.disabled = false;
      btn.innerHTML = `${icon("send", 14)}<span>Send Backlog Emails Now</span>`;
    }
  });

  refreshPreview();
}
