/**
 * Ei Workspace — Product 1 Core Views: Overview, Work Board, Backlog & Deadlines, New Request, Track Ticket
 */
import {
  bindDeadlinePanelEvents,
  openBacklogNotifyModal,
  openConfirmSubmissionModal,
  openGuidedTourModal,
  openQuickCreateModal,
  openTicketDrawer,
  renderDeadlineNegotiationHtml,
} from "./drawer.js";
import { icon } from "./icons.js";
import {
  api,
  computeDeadlineInfo,
  esc,
  formatFriendlyDate,
  getAllIssueTypeNames,
  getAssigneeIssueTypeOptions,
  getChecklistForAssigneeType,
  issueTypeIcon,
  issueTypeTone,
  pauseWorkTimer,
  personHtml,
  priorityTone,
  renderCountdownBadge,
  renderDeadlineStatusPill,
  renderDeliveryRowsHtml,
  renderKpiGrid,
  renderPageHead,
  renderSectionHelp,
  renderStepperHtml,
  renderStoryPointGuide,
  renderTicketCardHtml,
  searchTicketsClient,
  startWorkTimer,
  statusIcon,
  statusTone,
  store,
  syncStoreTickets,
  toast,
} from "./utils.js";
import {
  VIDEO_PHASE_CATEGORIES,
  bindVideoRequestFormEvents,
  collectAndValidateVideoRequestForm,
  isViditVideoRequest,
  renderVideoRequestFormHtml,
} from "./video_request_form.js";

// Shared card delegation helper (card click -> open drawer, stage advance, timer toggle, quick accept deadline)
export function bindTicketCardDelegation(container) {
  if (!container) return;

  container.querySelectorAll("[data-advance-ticket]").forEach((btn) => {
    btn.addEventListener("click", async (e) => {
      e.stopPropagation();
      const tid = btn.getAttribute("data-advance-ticket");
      const status = btn.getAttribute("data-next-status");
      const transition_note = btn.getAttribute("data-next-note");
      btn.disabled = true;
      try {
        const res = await api(`/api/tickets/${encodeURIComponent(tid)}`, {
          method: "PUT",
          body: { status, transition_note, log_history: true },
        });
        syncStoreTickets(res);
        toast(`${tid} moved to ${status}`);
        store.callbacks.renderAll();
      } catch (err) {
        toast(err.message, "error");
        btn.disabled = false;
      }
    });
  });

  container.querySelectorAll("[data-quick-accept-dl]").forEach((btn) => {
    btn.addEventListener("click", async (e) => {
      e.stopPropagation();
      const tid = btn.getAttribute("data-quick-accept-dl");
      btn.disabled = true;
      try {
        const res = await api(`/api/tickets/${encodeURIComponent(tid)}/deadline`, {
          method: "POST",
          body: { action: "accept" },
        });
        syncStoreTickets(res);
        toast(`Accepted deadline on ${tid}`);
        store.callbacks.renderAll();
      } catch (err) {
        toast(err.message, "error");
        btn.disabled = false;
      }
    });
  });

  container.querySelectorAll("[data-card-timer]").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      const tid = btn.getAttribute("data-card-timer");
      if (store.workTimer?.ticketId === tid && store.workTimer?.running) {
        pauseWorkTimer();
        toast(`Paused timer on ${tid}`);
      } else {
        startWorkTimer(tid);
        toast(`Work timer running on ${tid}`);
      }
      store.callbacks.renderAll();
    });
  });

  container.querySelectorAll("[data-open-ticket]").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      openTicketDrawer(btn.getAttribute("data-open-ticket"));
    });
  });

  container.querySelectorAll("[data-ticket-card]").forEach((card) => {
    card.addEventListener("click", (e) => {
      if (e.target.closest("button, a, input, select, label")) return;
      openTicketDrawer(card.getAttribute("data-ticket-card"));
    });
  });
}

// ============================================================
// 1. OVERVIEW COMMAND CENTER (DECLUTTERED, AJWINE-ONLY)
// ============================================================
export function renderOverviewView(viewport) {
  const tickets = store.data?.tickets || [];
  const active = tickets.filter((t) => t.status !== "Done");
  const done = tickets.filter((t) => t.status === "Done");
  const inProg = active.filter((t) => t.status === "In Progress");
  const backlogItems = active.filter((t) => t.status === "Backlog");
  const overdue = active.filter((t) => computeDeadlineInfo(t).bucket === "overdue");
  const dueSoon = active.filter((t) => computeDeadlineInfo(t).diffMs >= 0 && computeDeadlineInfo(t).diffMs <= 48 * 3600 * 1000);
  const proposals = active.filter((t) => t.deadline_status === "Proposed");
  const pendingAccept = active.filter((t) => t.deadline_status === "Pending Acceptance");
  const doneRate = tickets.length ? Math.round((done.length / tickets.length) * 100) : 0;

  const u = store.user;
  const title = u ? `Welcome back, ${u.name}` : "Ei Ajwine Overview";
  const sub = u
    ? `${u.role} · ${u.team || u.department || "Ei Ajwine"} — ${active.length} open tickets, ${doneRate}% completion.`
    : `${active.length} open tickets across teams — use ⌘K above to jump directly to any Ticket ID.`;

  const attentionList = [...active]
    .filter((t) => t.status === "Blocked" || t.blocked_by || t.priority_str === "Critical" || computeDeadlineInfo(t).bucket === "overdue")
    .sort((a, b) => (a.status === "Blocked" ? -1 : 1) - (b.status === "Blocked" ? -1 : 1) || a.priority - b.priority);

  const myQueue = u ? active.filter((t) => t.assigned_to === u.name) : active.slice(0, 6);

  viewport.innerHTML = `
    ${renderPageHead({
      iconName: u ? "user" : "kanban",
      tone: "tone-teal",
      title,
      subtitle: sub,
      actionsHtml: `
        <button type="button" class="ei-btn ei-btn-sm" id="ov-notify-backlogs">${icon("mail", 14)}<span>Notify Backlogs</span></button>
        <button type="button" class="ei-btn ei-btn-primary ei-btn-sm" data-ov-go="create">${icon("plus", 14)}<span>New Ticket</span></button>
      `,
    })}

    <!-- 4 Actionable KPI Cards -->
    ${renderKpiGrid([
      { label: "Active Tickets", value: active.length, sub: `${inProg.length} in progress · ${doneRate}% done`, tone: "tone-teal", icon: "layers", action: "board_all" },
      { label: "Overdue & Due <48h", value: overdue.length + dueSoon.length, sub: `${overdue.length} overdue · ${dueSoon.length} due within 48h`, tone: overdue.length ? "tone-rose" : "tone-amber", icon: "clock", action: "backlog_schedule" },
      { label: "Deadline Action", value: proposals.length + pendingAccept.length, sub: `${proposals.length} proposed · ${pendingAccept.length} awaiting accept`, tone: proposals.length ? "tone-violet" : "tone-indigo", icon: "swap", action: "backlog_proposals" },
      { label: "Backlog Queue", value: backlogItems.length, sub: `${active.filter((t) => t.status === "Blocked").length} blocked across workspace`, tone: backlogItems.length ? "tone-amber" : "tone-emerald", icon: "inbox", action: "backlog_stage" },
    ])}

    ${
      proposals.length
        ? `<div class="ei-card tight mt-16" style="border-left:3px solid var(--violet);">
            <div class="ei-card-head">
              <h3>${icon("swap", 16)} Pending Deadline Proposals (${proposals.length})</h3>
              <span class="small muted">Approve in 1 click or inspect</span>
            </div>
            <div class="ei-list">
              ${proposals
                .map(
                  (t) => `
                  <div class="ei-list-row tone-violet" data-open-ticket="${esc(t.id)}">
                    <div class="grow">
                      <div class="title"><span class="tk-id-plain" style="margin-right:6px;">${esc(t.id)}</span>${esc(t.summary)}</div>
                      <div class="meta">
                        <span>Current <b class="mono">${esc(t.due_date)}</b> → Proposed <b class="mono" style="color:var(--violet)">${esc(t.proposed_due_date)}</b></span>
                        <span>· ${esc(t.deadline_proposed_by || t.assigned_to)}</span>
                        ${t.deadline_proposal_reason ? `<span>· "${esc(t.deadline_proposal_reason)}"</span>` : ""}
                      </div>
                    </div>
                    <button type="button" class="ei-btn ei-btn-xs ei-btn-primary" data-ov-approve-dl="${esc(t.id)}">${icon("check", 12)}<span>Accept ${esc(t.proposed_due_date)}</span></button>
                  </div>`
                )
                .join("")}
            </div>
          </div>`
        : ""
    }

    <div class="grid-main-side mt-16">
      <div class="ei-card">
        <div class="ei-card-head">
          <div>
            <h3>${icon("alert_circle", 16)} Needs Attention</h3>
            <div class="ei-card-sub">Overdue deadlines, blockers, and critical items</div>
          </div>
          <button type="button" class="ei-btn ei-btn-xs" data-ov-go="board">Open Board</button>
        </div>
        ${
          !attentionList.length
            ? `<div class="ei-empty">All clear — no overdue, critical, or blocked tickets right now.</div>`
            : `<div class="ei-list">
                ${attentionList
                  .slice(0, 6)
                  .map(
                    (t) => `
                    <div class="ei-list-row ${priorityTone(t.priority_str)}" data-open-ticket="${esc(t.id)}">
                      <div class="grow">
                        <div class="title"><span class="tk-id-plain" style="margin-right:6px;">${esc(t.id)}</span>${esc(t.summary)}</div>
                        <div class="meta">
                          ${renderCountdownBadge(t, false)}
                          <span class="pill ${statusTone(t.status)}">${esc(t.status)}</span>
                          <span>${esc(t.assigned_to)}</span>
                          ${t.blocked_by ? `<span class="blocker-chip">Blocked: ${esc(t.blocked_by)}</span>` : ""}
                        </div>
                      </div>
                    </div>`
                  )
                  .join("")}
              </div>`
        }
      </div>

      <div class="ei-card">
        <div class="ei-card-head">
          <div>
            <h3>${icon("bolt", 16)} ${u ? "My Active Queue" : "Recent Active Tickets"}</h3>
            <div class="ei-card-sub">${u ? "Accept deadlines or open a ticket to track time" : "Sign in to view your personal queue"}</div>
          </div>
          <button type="button" class="ei-btn ei-btn-xs" data-ov-go="workspace">${u ? "My Workspace" : "Sign In"}</button>
        </div>
        ${
          !myQueue.length
            ? `<div class="ei-empty">Your queue is clear. Pick up items from the Backlog or Work Board.</div>`
            : `<div class="ei-list">
                ${myQueue
                  .slice(0, 6)
                  .map(
                    (t) => `
                    <div class="ei-list-row ${statusTone(t.status)}" data-open-ticket="${esc(t.id)}">
                      <div class="grow">
                        <div class="title"><span class="tk-id-plain" style="margin-right:6px;">${esc(t.id)}</span>${esc(t.summary)}</div>
                        <div class="meta">
                          ${renderCountdownBadge(t, false)}
                          ${t.deadline_status === "Pending Acceptance" || t.deadline_status === "Proposed" ? renderDeadlineStatusPill(t) : `<span>${esc(t.status)}</span>`}
                        </div>
                      </div>
                      ${
                        t.deadline_status === "Pending Acceptance"
                          ? `<button type="button" class="ei-btn ei-btn-xs ei-btn-primary" data-ov-accept-dl="${esc(t.id)}">${icon("check", 12)}<span>Accept</span></button>`
                          : ""
                      }
                    </div>`
                  )
                  .join("")}
              </div>`
        }
      </div>
    </div>
  `;

  document.getElementById("ov-notify-backlogs")?.addEventListener("click", openBacklogNotifyModal);
  viewport.querySelectorAll("[data-ov-go]").forEach((b) =>
    b.addEventListener("click", () => store.callbacks.navigate("ajwine", b.getAttribute("data-ov-go")))
  );
  viewport.querySelectorAll("[data-kpi-action]").forEach((el) =>
    el.addEventListener("click", () => {
      const act = el.getAttribute("data-kpi-action");
      if (act === "board_all") {
        store.ui.boardFocus = "all";
        store.callbacks.navigate("ajwine", "board");
      } else if (act === "backlog_stage") {
        store.ui.backlogTab = "queue";
        store.ui.backlogFilter = "backlog";
        store.callbacks.navigate("ajwine", "backlog");
      } else if (act === "backlog_schedule") {
        store.ui.backlogTab = "schedule";
        store.callbacks.navigate("ajwine", "backlog");
      } else if (act === "backlog_proposals") {
        store.ui.backlogTab = "queue";
        store.ui.backlogFilter = proposals.length ? "proposed_dl" : "pending_dl";
        store.callbacks.navigate("ajwine", "backlog");
      }
    })
  );

  viewport.querySelectorAll("[data-ov-approve-dl]").forEach((btn) =>
    btn.addEventListener("click", async (e) => {
      e.stopPropagation();
      const tid = btn.getAttribute("data-ov-approve-dl");
      const res = await api(`/api/tickets/${encodeURIComponent(tid)}/deadline`, {
        method: "POST",
        body: { action: "approve_proposal", notify_email: true },
      });
      syncStoreTickets(res);
      toast(`Accepted proposed deadline (${res.ticket.due_date}) on ${tid}`);
      store.callbacks.renderAll();
    })
  );

  viewport.querySelectorAll("[data-ov-accept-dl]").forEach((btn) =>
    btn.addEventListener("click", async (e) => {
      e.stopPropagation();
      const tid = btn.getAttribute("data-ov-accept-dl");
      const res = await api(`/api/tickets/${encodeURIComponent(tid)}/deadline`, {
        method: "POST",
        body: { action: "accept" },
      });
      syncStoreTickets(res);
      toast(`Accepted deadline on ${tid}`);
      store.callbacks.renderAll();
    })
  );

  viewport.querySelectorAll("[data-open-ticket]").forEach((el) =>
    el.addEventListener("click", () => openTicketDrawer(el.getAttribute("data-open-ticket")))
  );
}

// ============================================================
// 2. WORK BOARD (CLEAN DRAG & DROP KANBAN + COLLAPSIBLE FILTERS)
// ============================================================
export function renderWorkBoardView(viewport) {
  const tickets = store.data?.tickets || [];
  const cfg = store.data.config;
  const teams = store.data.org?.teams || [];
  const activeUsers = (store.data.users || []).filter((u) => u.status !== "Inactive").map((u) => u.name);

  let filtered = searchTicketsClient(tickets, store.ui.boardSearch, {
    team: store.ui.boardTeam,
    sprint: store.ui.boardSprint,
    type: store.ui.boardType,
    priority: store.ui.boardPriority,
    assignee: store.ui.boardAssignee,
  });

  const focus = store.ui.boardFocus;
  if (focus === "mine" && store.user?.name) filtered = filtered.filter((t) => t.assigned_to === store.user.name);
  else if (focus === "urgent") {
    filtered = filtered.filter((t) => t.status !== "Done" && computeDeadlineInfo(t).diffMs <= 48 * 3600 * 1000);
  } else if (focus === "proposals") {
    filtered = filtered.filter((t) => t.status !== "Done" && (t.deadline_status === "Proposed" || t.deadline_status === "Pending Acceptance"));
  } else if (focus === "critical") {
    filtered = filtered.filter((t) => t.priority_str === "Critical" || t.priority_str === "High");
  } else if (focus === "bugs") {
    filtered = filtered.filter((t) => t.issue_type === "Bug");
  } else if (focus === "wip") {
    filtered = filtered.filter((t) => t.status === "In Progress");
  } else if (focus === "blocked") {
    filtered = filtered.filter((t) => t.status === "Blocked" || t.blocked_by);
  }

  const activeFilterCount =
    (store.ui.boardSearch.trim() ? 1 : 0) +
    (store.ui.boardTeam !== "All Teams" ? 1 : 0) +
    (store.ui.boardSprint !== "All Sprints" ? 1 : 0) +
    (store.ui.boardType !== "All Types" ? 1 : 0) +
    (store.ui.boardPriority !== "All Priorities" ? 1 : 0) +
    (store.ui.boardAssignee !== "All Assignees" ? 1 : 0) +
    (store.ui.boardSwimlane !== "None" ? 1 : 0);

  const totPts = filtered.reduce((a, t) => a + Number(t.story_points || 2), 0);
  const donePts = filtered.filter((t) => t.status === "Done").reduce((a, t) => a + Number(t.story_points || 2), 0);
  const pct = totPts ? Math.round((donePts / totPts) * 100) : 0;
  const blockedItems = filtered.filter((t) => t.status === "Blocked");

  const cols = store.ui.boardCols === "6" ? cfg.statuses : ["To Do", "In Progress", "In Review", "Done"];

  const focusChips = [
    ["all", "All"],
    ["urgent", "Overdue / Soon"],
    ["proposals", "Date Actions"],
    ["blocked", "Blocked"],
    ...(store.user ? [["mine", "My Tasks"]] : []),
  ];

  function renderColumnsGroup(subset) {
    return `
      <div class="kb-board" style="grid-template-columns: repeat(${cols.length}, minmax(250px, 1fr)); overflow-x:auto; padding-bottom:6px;">
        ${cols
          .map((stg) => {
            const items = subset.filter((t) => t.status === stg);
            return `
              <div class="kb-col ${statusTone(stg)}" data-drop-stage="${esc(stg)}">
                <div class="kb-col-head">
                  <span class="kb-col-title">${icon(statusIcon(stg), 14)}<span>${esc(stg)}</span></span>
                  <span class="kb-col-count">${items.length}</span>
                </div>
                <div class="kb-col-body">
                  ${
                    items.length
                      ? items.map((t) => renderTicketCardHtml(t)).join("")
                      : `<div class="kb-empty">Drop ticket here</div>`
                  }
                </div>
              </div>`;
          })
          .join("")}
      </div>
    `;
  }

  let boardBodyHtml = "";
  if (!filtered.length) {
    boardBodyHtml = `<div class="ei-empty">${icon("search", 22)}<div>No tickets match your current filters. Clear filters or switch focus chips above.</div></div>`;
  } else if (store.ui.boardView === "table") {
    boardBodyHtml = `
      <div class="ei-table-wrap">
        <table class="ei-table">
          <thead><tr><th>ID</th><th>Summary</th><th>Stage</th><th>Deadline &amp; Timer</th><th>Deadline State</th><th>Owner</th></tr></thead>
          <tbody>
            ${filtered
              .map(
                (t) => `
                <tr class="clickable" data-open-ticket="${esc(t.id)}">
                  <td class="mono nowrap"><span class="tk-pri-dot ${priorityTone(t.priority_str)}" style="margin-right:6px;"></span>${esc(t.id)}</td>
                  <td class="summary">${esc(t.summary)}</td>
                  <td><span class="pill ${statusTone(t.status)}">${esc(t.status)}</span></td>
                  <td>${renderCountdownBadge(t, false)}</td>
                  <td>${renderDeadlineStatusPill(t) || `<span class="small muted">Done</span>`}</td>
                  <td>${personHtml(t.assigned_to)}</td>
                </tr>`
              )
              .join("")}
          </tbody>
        </table>
      </div>
    `;
  } else {
    const swim = store.ui.boardSwimlane;
    if (swim === "None") {
      boardBodyHtml = renderColumnsGroup(filtered);
    } else {
      const keyFn =
        swim === "By Team"
          ? (t) => t.team || "Unassigned"
          : swim === "By Assignee"
          ? (t) => t.assigned_to || "Unassigned"
          : swim === "By Priority"
          ? (t) => t.priority_str || "Medium"
          : (t) => t.component || "General";
      const groups = [...new Set(filtered.map(keyFn))];
      boardBodyHtml = groups
        .map((g) => {
          const sub = filtered.filter((t) => keyFn(t) === g);
          return `<div class="swimlane">${icon("layers", 15)}<span>${esc(g)} (${sub.length})</span></div>${renderColumnsGroup(sub)}`;
        })
        .join("");
    }
  }

  viewport.innerHTML = `
    ${renderPageHead({
      iconName: "kanban",
      tone: "tone-teal",
      title: "Work Board",
      subtitle: `${filtered.length} ticket(s) · ${pct}% completed (${donePts}/${totPts} pts)${blockedItems.length && store.ui.boardCols === "4" ? ` · ${blockedItems.length} blocked` : ""}`,
      actionsHtml: `
        <button type="button" class="ei-btn ei-btn-sm ${store.ui.boardShowFilters || activeFilterCount ? "ei-btn-primary" : ""}" id="kb-toggle-filters">
          ${icon("sliders", 14)}<span>Filters${activeFilterCount ? ` (${activeFilterCount})` : ""}</span>
        </button>
        <button type="button" class="ei-btn ei-btn-primary ei-btn-sm" id="kb-quick-add">${icon("plus", 14)}<span>Quick Add</span></button>
      `,
    })}

    <!-- Single Clean Toolbar Row -->
    <div class="row-between mb-12" style="gap:10px;">
      <div class="ei-chips">
        ${focusChips
          .map(([k, lbl]) => `<button type="button" class="ei-chip-btn ${focus === k ? "active" : ""}" data-kb-focus="${k}">${esc(lbl)}</button>`)
          .join("")}
      </div>
      <div class="row" style="gap:8px;">
        <div class="ei-seg">
          <button type="button" class="${store.ui.boardView === "kanban" ? "active" : ""}" data-kb-view="kanban">${icon("kanban", 13)}<span>Board</span></button>
          <button type="button" class="${store.ui.boardView === "table" ? "active" : ""}" data-kb-view="table">${icon("list", 13)}<span>Table</span></button>
        </div>
        <div class="ei-seg">
          <button type="button" class="${store.ui.boardCols === "4" ? "active" : ""}" data-kb-cols="4">4 Cols</button>
          <button type="button" class="${store.ui.boardCols === "6" ? "active" : ""}" data-kb-cols="6">6 Cols</button>
        </div>
      </div>
    </div>

    ${
      store.ui.boardShowFilters
        ? `<div class="ei-filter-panel stack-sm">
            <div class="row-between" style="gap:10px;">
              <div class="ei-search grow">
                ${icon("search", 15)}
                <input type="text" class="ei-input" id="kb-search" value="${esc(store.ui.boardSearch)}" placeholder="Filter by Ticket ID (EI-1001 or 1001), summary, owner, tag..." />
              </div>
              ${activeFilterCount ? `<button type="button" class="ei-btn ei-btn-xs" id="kb-clear-filters">${icon("close", 12)}<span>Clear Filters</span></button>` : ""}
            </div>
            <div class="row" style="gap:8px;">
              <select class="ei-select" id="kb-f-team" style="width:auto; flex:1; min-width:140px;">
                <option value="All Teams">All Teams</option>
                ${teams.map((tm) => `<option value="${esc(tm)}" ${store.ui.boardTeam === tm ? "selected" : ""}>${esc(tm)}</option>`).join("")}
              </select>
              <select class="ei-select" id="kb-f-sprint" style="width:auto; flex:1; min-width:130px;">
                <option value="All Sprints">All Sprints</option>
                ${cfg.sprints.map((s) => `<option value="${esc(s)}" ${store.ui.boardSprint === s ? "selected" : ""}>${esc(s)}</option>`).join("")}
              </select>
              <select class="ei-select" id="kb-f-type" style="width:auto; min-width:115px;">
                <option value="All Types">All Types</option>
                ${getAllIssueTypeNames().map((k) => `<option value="${esc(k)}" ${store.ui.boardType === k ? "selected" : ""}>${esc(k)}</option>`).join("")}
              </select>
              <select class="ei-select" id="kb-f-pri" style="width:auto; min-width:125px;">
                <option value="All Priorities">All Priorities</option>
                ${Object.keys(cfg.priorities).map((p) => `<option value="${esc(p)}" ${store.ui.boardPriority === p ? "selected" : ""}>${esc(p)}</option>`).join("")}
              </select>
              <select class="ei-select" id="kb-f-ass" style="width:auto; min-width:130px;">
                <option value="All Assignees">All Assignees</option>
                <option value="Unassigned" ${store.ui.boardAssignee === "Unassigned" ? "selected" : ""}>Unassigned</option>
                ${activeUsers.map((u) => `<option value="${esc(u)}" ${store.ui.boardAssignee === u ? "selected" : ""}>${esc(u)}</option>`).join("")}
              </select>
              <select class="ei-select" id="kb-f-swim" style="width:auto; min-width:130px;">
                ${["None", "By Team", "By Assignee", "By Priority", "By Component"]
                  .map((sw) => `<option value="${sw}" ${store.ui.boardSwimlane === sw ? "selected" : ""}>Group: ${sw}</option>`)
                  .join("")}
              </select>
            </div>
          </div>`
        : ""
    }

    ${boardBodyHtml}
  `;

  document.getElementById("kb-quick-add")?.addEventListener("click", openQuickCreateModal);
  document.getElementById("kb-toggle-filters")?.addEventListener("click", () => {
    store.ui.boardShowFilters = !store.ui.boardShowFilters;
    renderWorkBoardView(viewport);
  });
  document.getElementById("kb-clear-filters")?.addEventListener("click", () => {
    store.ui.boardSearch = "";
    store.ui.boardTeam = "All Teams";
    store.ui.boardSprint = "All Sprints";
    store.ui.boardType = "All Types";
    store.ui.boardPriority = "All Priorities";
    store.ui.boardAssignee = "All Assignees";
    store.ui.boardSwimlane = "None";
    store.ui.boardFocus = "all";
    renderWorkBoardView(viewport);
  });

  document.getElementById("kb-search")?.addEventListener("input", (e) => {
    const pos = e.target.selectionStart;
    store.ui.boardSearch = e.target.value;
    renderWorkBoardView(viewport);
    const next = document.getElementById("kb-search");
    if (next) {
      next.focus();
      next.setSelectionRange(pos, pos);
    }
  });

  const bindSel = (id, key) => {
    document.getElementById(id)?.addEventListener("change", (e) => {
      store.ui[key] = e.target.value;
      renderWorkBoardView(viewport);
    });
  };
  bindSel("kb-f-team", "boardTeam");
  bindSel("kb-f-sprint", "boardSprint");
  bindSel("kb-f-type", "boardType");
  bindSel("kb-f-pri", "boardPriority");
  bindSel("kb-f-ass", "boardAssignee");
  bindSel("kb-f-swim", "boardSwimlane");

  viewport.querySelectorAll("[data-kb-view]").forEach((b) =>
    b.addEventListener("click", () => {
      store.ui.boardView = b.getAttribute("data-kb-view");
      renderWorkBoardView(viewport);
    })
  );
  viewport.querySelectorAll("[data-kb-cols]").forEach((b) =>
    b.addEventListener("click", () => {
      store.ui.boardCols = b.getAttribute("data-kb-cols");
      renderWorkBoardView(viewport);
    })
  );
  viewport.querySelectorAll("[data-kb-focus]").forEach((b) =>
    b.addEventListener("click", () => {
      store.ui.boardFocus = b.getAttribute("data-kb-focus");
      renderWorkBoardView(viewport);
    })
  );

  // HTML5 Drag & Drop across Kanban columns
  let draggedId = null;
  viewport.querySelectorAll("[data-ticket-card]").forEach((card) => {
    card.addEventListener("dragstart", (e) => {
      draggedId = card.getAttribute("data-ticket-card");
      card.classList.add("dragging");
      e.dataTransfer.effectAllowed = "move";
    });
    card.addEventListener("dragend", () => {
      card.classList.remove("dragging");
      viewport.querySelectorAll(".kb-col").forEach((c) => c.classList.remove("drag-over"));
    });
  });

  viewport.querySelectorAll("[data-drop-stage]").forEach((col) => {
    col.addEventListener("dragover", (e) => {
      e.preventDefault();
      col.classList.add("drag-over");
    });
    col.addEventListener("dragleave", () => col.classList.remove("drag-over"));
    col.addEventListener("drop", async (e) => {
      e.preventDefault();
      col.classList.remove("drag-over");
      const targetStage = col.getAttribute("data-drop-stage");
      if (!draggedId || !targetStage) return;
      const tk = tickets.find((x) => x.id === draggedId);
      if (!tk || tk.status === targetStage) return;
      try {
        const res = await api(`/api/tickets/${encodeURIComponent(draggedId)}`, {
          method: "PUT",
          body: { status: targetStage, transition_note: `Dragged on board to ${targetStage}`, log_history: true },
        });
        syncStoreTickets(res);
        toast(`${draggedId} moved to ${targetStage}`);
        store.callbacks.renderAll();
      } catch (err) {
        toast(err.message, "error");
      }
    });
  });

  bindTicketCardDelegation(viewport);
}

// ============================================================
// 3. BACKLOG, DEADLINE SCHEDULE & STRATEGIC ROADMAP
// ============================================================
export function renderBacklogView(viewport) {
  const tickets = store.data?.tickets || [];
  const cfg = store.data.config;
  const activeUsers = (store.data.users || []).filter((u) => u.status !== "Inactive").map((u) => u.name);
  const bTab = store.ui.backlogTab || "queue";

  const backlogPool = tickets.filter((t) => t.status !== "Done");
  const pureBacklog = tickets.filter((t) => t.status === "Backlog");
  const proposedCnt = backlogPool.filter((t) => t.deadline_status === "Proposed").length;
  const pendingCnt = backlogPool.filter((t) => t.deadline_status === "Pending Acceptance").length;
  const overdueCnt = backlogPool.filter((t) => computeDeadlineInfo(t).bucket === "overdue").length;
  const bnCfg = store.data?.backlog_notify_config || {};
  const autoMailText = bnCfg.auto_daily_enabled !== false
    ? `Auto-daily backlog mail: ${String(bnCfg.daily_hour ?? 9).padStart(2, "0")}:00${bnCfg.last_sent_at ? ` · Last sent ${bnCfg.last_sent_at}` : ""}`
    : "Auto-daily backlog mail: Paused";

  let bodyHtml = "";

  if (bTab === "queue") {
    let items = searchTicketsClient(
      tickets.filter((t) => ["Backlog", "To Do", "Blocked"].includes(t.status) || t.deadline_status === "Proposed"),
      store.ui.backlogSearch
    );
    const bf = store.ui.backlogFilter;
    if (bf === "backlog") items = items.filter((t) => t.status === "Backlog");
    else if (bf === "unassigned") items = items.filter((t) => t.assigned_to === "Unassigned");
    else if (bf === "pending_dl") items = items.filter((t) => t.status !== "Done" && t.deadline_status === "Pending Acceptance");
    else if (bf === "proposed_dl") items = items.filter((t) => t.status !== "Done" && t.deadline_status === "Proposed");
    else if (bf === "blocked") items = items.filter((t) => t.status === "Blocked" || t.blocked_by);

    const filterChips = [
      ["all", `All (${tickets.filter((t) => ["Backlog", "To Do", "Blocked"].includes(t.status)).length})`],
      ["backlog", `Backlog (${pureBacklog.length})`],
      ["unassigned", `Unassigned (${backlogPool.filter((t) => t.assigned_to === "Unassigned").length})`],
      ["pending_dl", `Awaiting Accept (${pendingCnt})`],
      ["proposed_dl", `Proposed Dates (${proposedCnt})`],
      ["blocked", "Blocked"],
    ];

    bodyHtml = `
      <div class="row-between mb-12" style="gap:10px;">
        <div class="ei-chips">
          ${filterChips.map(([k, lbl]) => `<button type="button" class="ei-chip-btn ${bf === k ? "active" : ""}" data-bl-filt="${k}">${esc(lbl)}</button>`).join("")}
        </div>
        <div class="ei-search" style="width:280px;">
          ${icon("search", 15)}
          <input type="text" class="ei-input" id="bl-search" value="${esc(store.ui.backlogSearch)}" placeholder="Filter by ID or title..." />
        </div>
      </div>

      ${
        !items.length
          ? `<div class="ei-empty">No backlog items match this filter.</div>`
          : `<div class="ei-table-wrap mb-16">
              <table class="ei-table">
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Ticket</th>
                    <th>Deadline &amp; Timer</th>
                    <th>Approval</th>
                    <th>Sprint</th>
                    <th>Owner</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  ${items
                    .map(
                      (t) => `
                      <tr>
                        <td class="nowrap">
                          <button type="button" class="tk-id-plain" style="background:none; border:none; cursor:pointer; padding:0; display:inline-flex; align-items:center; gap:6px;" data-open-ticket="${esc(t.id)}">
                            <span class="tk-pri-dot ${priorityTone(t.priority_str)}" title="${esc(t.priority_str)} Priority"></span>
                            <span>${esc(t.id)}</span>
                          </button>
                        </td>
                        <td class="summary" style="cursor:pointer;" data-open-ticket="${esc(t.id)}">
                          <div>${esc(t.summary)}</div>
                          <div class="small muted" style="font-weight:400;">${esc(t.team)} · ${esc(t.status)} · ${esc(t.story_points)}p</div>
                        </td>
                        <td>
                          <div class="stack-sm" style="gap:4px;">
                            <input type="date" class="ei-input" style="height:30px; font-size:0.78rem; width:136px;" value="${esc((t.due_date || "").slice(0, 10))}" data-bl-inline-due="${esc(t.id)}" />
                            ${renderCountdownBadge(t, false)}
                          </div>
                        </td>
                        <td>
                          <div class="stack-sm" style="gap:4px; align-items:flex-start;">
                            ${renderDeadlineStatusPill(t)}
                            ${
                              t.deadline_status === "Pending Acceptance"
                                ? `<button type="button" class="ei-btn ei-btn-xs" data-bl-accept-dl="${esc(t.id)}">${icon("check", 11)}<span>Accept</span></button>`
                                : t.deadline_status === "Proposed"
                                ? `<button type="button" class="ei-btn ei-btn-xs ei-btn-primary" data-bl-approve-dl="${esc(t.id)}">${icon("check", 11)}<span>Approve ${esc(t.proposed_due_date)}</span></button>`
                                : ""
                            }
                          </div>
                        </td>
                        <td>
                          <select class="ei-select" style="height:31px; font-size:0.78rem; min-width:136px;" data-bl-inline-sprint="${esc(t.id)}">
                            ${cfg.sprints.map((s) => `<option value="${esc(s)}" ${s === t.sprint ? "selected" : ""}>${esc(s)}</option>`).join("")}
                          </select>
                        </td>
                        <td>
                          <select class="ei-select" style="height:31px; font-size:0.78rem; min-width:130px;" data-bl-inline-ass="${esc(t.id)}">
                            <option value="Unassigned" ${t.assigned_to === "Unassigned" ? "selected" : ""}>Unassigned</option>
                            ${activeUsers.map((u) => `<option value="${esc(u)}" ${u === t.assigned_to ? "selected" : ""}>${esc(u)}</option>`).join("")}
                          </select>
                        </td>
                        <td class="nowrap">
                          <div class="row" style="gap:5px;">
                            ${
                              t.status === "Backlog"
                                ? `<button type="button" class="ei-btn ei-btn-xs ei-btn-primary" data-bl-commit="${esc(t.id)}">Move To Do</button>`
                                : ""
                            }
                            <button type="button" class="ei-btn ei-btn-xs" data-open-ticket="${esc(t.id)}">Open</button>
                          </div>
                        </td>
                      </tr>`
                    )
                    .join("")}
                </tbody>
              </table>
            </div>`
      }
    `;
  } else if (bTab === "schedule") {
    const activeSorted = [...backlogPool].sort((a, b) => (computeDeadlineInfo(a).diffMs || 0) - (computeDeadlineInfo(b).diffMs || 0));
    const groups = [
      { key: "overdue", title: "Overdue — Past Target Deadline", tone: "tone-rose", ic: "alert_triangle", items: activeSorted.filter((t) => computeDeadlineInfo(t).bucket === "overdue") },
      { key: "today", title: "Due Today / Within 24 Hours", tone: "tone-amber", ic: "clock", items: activeSorted.filter((t) => computeDeadlineInfo(t).bucket === "today") },
      { key: "week", title: "Due Within 7 Days", tone: "tone-teal", ic: "calendar", items: activeSorted.filter((t) => computeDeadlineInfo(t).bucket === "week") },
      { key: "upcoming", title: "Upcoming Scheduled Deadlines (> 7 Days)", tone: "tone-indigo", ic: "layers", items: activeSorted.filter((t) => computeDeadlineInfo(t).bucket === "upcoming") },
    ];

    bodyHtml = `
      <div class="stack">
        ${groups
          .map(
            (g) => `
            <div class="ei-card">
              <div class="ei-card-head">
                <h3><span class="pill ${g.tone}">${icon(g.ic, 14)}<span>${g.items.length}</span></span> ${esc(g.title)}</h3>
              </div>
              ${
                !g.items.length
                  ? `<div class="small muted">No tickets in this window.</div>`
                  : `<div class="ei-list">
                      ${g.items
                        .map(
                          (t) => `
                          <div class="ei-list-row ${g.tone}" data-open-ticket="${esc(t.id)}">
                            <div class="grow">
                              <div class="row" style="gap:8px;">
                                <span class="key-badge ${issueTypeTone(t.issue_type)}">${esc(t.id)}</span>
                                <span class="title">${esc(t.summary)}</span>
                              </div>
                              <div class="meta">
                                <span>Target: <b>${esc(formatFriendlyDate(t.due_date))}</b></span>
                                <span>· Owner: <b>${esc(t.assigned_to)}</b></span>
                                <span>· Stage: <b>${esc(t.status)}</b></span>
                                ${renderDeadlineStatusPill(t)}
                              </div>
                            </div>
                            ${renderCountdownBadge(t, true)}
                            <button type="button" class="ei-btn ei-btn-sm" data-open-ticket="${esc(t.id)}">Manage Date</button>
                          </div>`
                        )
                        .join("")}
                    </div>`
              }
            </div>`
          )
          .join("")}
      </div>
    `;
  } else {
    // Epics & Strategic Roadmap
    bodyHtml = `
      <div class="stack">
        ${(cfg.epics || [])
          .map((ep, idx) => {
            const epItems = tickets.filter((t) => t.epic === ep);
            const totP = epItems.reduce((a, t) => a + Number(t.story_points || 2), 0);
            const doneP = epItems.filter((t) => t.status === "Done").reduce((a, t) => a + Number(t.story_points || 2), 0);
            const blkCnt = epItems.filter((t) => t.status === "Blocked" || t.blocked_by).length;
            const pct = totP ? Math.round((doneP / totP) * 100) : 0;
            const health =
              totP > 0 && pct === 100
                ? { lbl: "Completed", tone: "tone-emerald" }
                : blkCnt > 0
                ? { lbl: `At Risk (${blkCnt} Blocked)`, tone: "tone-rose" }
                : doneP > 0 || epItems.some((t) => t.status === "In Progress")
                ? { lbl: "In Flight", tone: "tone-teal" }
                : { lbl: "Planned", tone: "tone-indigo" };

            return `
              <div class="ei-card stack-sm">
                <div class="row-between">
                  <div>
                    <h3>${esc(ep)}</h3>
                    <div class="small muted mt-8">Linked Tickets: <b>${epItems.length}</b> · Story Points: <b>${doneP}/${totP} pts</b> (${pct}%)</div>
                  </div>
                  <span class="pill ${health.tone}">${esc(health.lbl)}</span>
                </div>
                <div class="ei-progress"><div style="width:${pct}%"></div></div>
                ${
                  epItems.length
                    ? `<details class="ei-details mt-8">
                        <summary>${icon("list", 14)}<span>View ${epItems.length} linked ticket(s)</span><span class="chev">${icon("chevron_down", 14)}</span></summary>
                        <div class="body">
                          <div class="ei-list mt-8">
                            ${epItems
                              .map(
                                (et) => `
                                <div class="ei-list-row ${statusTone(et.status)}" data-open-ticket="${esc(et.id)}">
                                  <div class="grow">
                                    <div class="title">[${esc(et.id)}] ${esc(et.summary)}</div>
                                    <div class="meta">
                                      <span class="pill ${statusTone(et.status)}">${esc(et.status)}</span>
                                      ${renderCountdownBadge(et, false)}
                                      <span>Owner: <b>${esc(et.assigned_to)}</b> · ${esc(et.story_points)} pts</span>
                                    </div>
                                  </div>
                                  <button type="button" class="ei-btn ei-btn-xs" data-open-ticket="${esc(et.id)}">Open</button>
                                </div>`
                              )
                              .join("")}
                          </div>
                        </div>
                      </details>`
                    : ""
                }
              </div>`;
          })
          .join("")}
      </div>
    `;
  }

  viewport.innerHTML = `
    ${renderPageHead({
      iconName: "inbox",
      tone: "tone-violet",
      title: "Backlog & Deadlines",
      subtitle: `${pureBacklog.length} in backlog · ${overdueCnt} overdue · ${autoMailText}`,
      actionsHtml: `
        <button type="button" class="ei-btn ei-btn-sm" id="bl-notify-btn">${icon("mail", 14)}<span>Notify Users of Backlogs</span></button>
        <button type="button" class="ei-btn ei-btn-primary ei-btn-sm" id="bl-add-btn">${icon("plus", 14)}<span>Add Ticket</span></button>
      `,
    })}

    <div class="ei-tabs">
      <button type="button" class="ei-tab ${bTab === "queue" ? "active" : ""}" data-bl-tab="queue">${icon("inbox", 15)}<span>Backlog Queue</span><span class="count">${pureBacklog.length}</span></button>
      <button type="button" class="ei-tab ${bTab === "schedule" ? "active" : ""}" data-bl-tab="schedule">${icon("clock", 15)}<span>Deadline Schedule</span><span class="count ${overdueCnt ? "alert" : ""}">${backlogPool.length}</span></button>
      <button type="button" class="ei-tab ${bTab === "epics" ? "active" : ""}" data-bl-tab="epics">${icon("rocket", 15)}<span>Epics &amp; Roadmap</span><span class="count">${(cfg.epics || []).length}</span></button>
    </div>

    ${bodyHtml}
  `;

  viewport.querySelectorAll("[data-bl-tab]").forEach((b) =>
    b.addEventListener("click", () => {
      store.ui.backlogTab = b.getAttribute("data-bl-tab");
      renderBacklogView(viewport);
    })
  );
  viewport.querySelectorAll("[data-bl-filt]").forEach((b) =>
    b.addEventListener("click", () => {
      store.ui.backlogFilter = b.getAttribute("data-bl-filt");
      renderBacklogView(viewport);
    })
  );
  document.getElementById("bl-notify-btn")?.addEventListener("click", openBacklogNotifyModal);
  document.getElementById("bl-add-btn")?.addEventListener("click", openQuickCreateModal);
  document.getElementById("bl-search")?.addEventListener("input", (e) => {
    const pos = e.target.selectionStart;
    store.ui.backlogSearch = e.target.value;
    renderBacklogView(viewport);
    const next = document.getElementById("bl-search");
    if (next) {
      next.focus();
      next.setSelectionRange(pos, pos);
    }
  });

  // Inline Backlog Field Updates
  const bindInlineUpdate = (attr, fieldName, transform = (v) => v) => {
    viewport.querySelectorAll(`[${attr}]`).forEach((el) => {
      el.addEventListener("change", async () => {
        const tid = el.getAttribute(attr);
        const val = transform(el.value);
        if (fieldName === "due_date" && !val) {
          toast("Every ticket must keep a valid deadline.", "error");
          renderBacklogView(viewport);
          return;
        }
        try {
          const body = { [fieldName]: val };
          if (fieldName === "story_points") body.estimated_hours = Number(val) * 2;
          const res = await api(`/api/tickets/${encodeURIComponent(tid)}`, { method: "PUT", body });
          syncStoreTickets(res);
          toast(`Updated ${fieldName.replace("_", " ")} on ${tid}`);
          store.callbacks.renderAll();
        } catch (err) {
          toast(err.message, "error");
        }
      });
    });
  };
  bindInlineUpdate("data-bl-inline-due", "due_date");
  bindInlineUpdate("data-bl-inline-sprint", "sprint");
  bindInlineUpdate("data-bl-inline-pts", "story_points", Number);
  bindInlineUpdate("data-bl-inline-ass", "assigned_to");

  viewport.querySelectorAll("[data-bl-commit]").forEach((btn) =>
    btn.addEventListener("click", async () => {
      const tid = btn.getAttribute("data-bl-commit");
      const tk = tickets.find((x) => x.id === tid);
      const sprint = tk?.sprint === "Backlog" ? cfg.sprints[0] : tk?.sprint;
      const res = await api(`/api/tickets/${encodeURIComponent(tid)}`, {
        method: "PUT",
        body: { status: "To Do", sprint, transition_note: `Committed to ${sprint}`, log_history: true },
      });
      syncStoreTickets(res);
      toast(`${tid} committed to ${sprint} (To Do)`);
      store.callbacks.renderAll();
    })
  );

  viewport.querySelectorAll("[data-bl-accept-dl]").forEach((btn) =>
    btn.addEventListener("click", async () => {
      const tid = btn.getAttribute("data-bl-accept-dl");
      const res = await api(`/api/tickets/${encodeURIComponent(tid)}/deadline`, { method: "POST", body: { action: "accept" } });
      syncStoreTickets(res);
      toast(`Accepted deadline on ${tid}`);
      store.callbacks.renderAll();
    })
  );

  viewport.querySelectorAll("[data-bl-approve-dl]").forEach((btn) =>
    btn.addEventListener("click", async () => {
      const tid = btn.getAttribute("data-bl-approve-dl");
      const res = await api(`/api/tickets/${encodeURIComponent(tid)}/deadline`, {
        method: "POST",
        body: { action: "approve_proposal", notify_email: true },
      });
      syncStoreTickets(res);
      toast(`Approved new deadline (${res.ticket.due_date}) on ${tid}`);
      store.callbacks.renderAll();
    })
  );

  viewport.querySelectorAll("[data-open-ticket]").forEach((el) =>
    el.addEventListener("click", () => openTicketDrawer(el.getAttribute("data-open-ticket")))
  );
}

// ============================================================
// 4. NEW REQUEST & ISSUE INTAKE (MANDATORY DEADLINE + TEMPLATES)
// ============================================================
export function renderCreateTicketView(viewport) {
  const cfg = store.data.config;
  const templates = cfg.templates || [];
  const teams = store.data.org?.teams || [];
  const activeUsers = (store.data.users || []).filter((u) => u.status !== "Inactive").map((u) => u.name);

  let activeTpl = templates.find((tp) => tp.id === store.ui.intakeTemplateId) || null;
  if (store.prefillTool) {
    const tool = store.prefillTool;
    activeTpl = {
      id: "custom_tool",
      label: `Platform Support: ${tool.title}`,
      support_type: "Existing Dashboard Modification",
      issue_type: "Task",
      priority: "Medium",
      story_points: 3,
      team: "Core Engineering & Platform Team",
      component: "General",
      epic: cfg.epics[0],
      summary: `[${tool.title}] Support / Enhancement Request`,
      url: /^https?:\/\//i.test(tool.url || "") ? tool.url : "",
      requirements: `Platform: ${tool.title}\nRequested change or issue observed:\n- `,
      description: `Submitted directly from Ei Apps & Guides for ${tool.title}.`,
      subtasks: ["Review requested change", "Implement & verify update"],
    };
  }

  const mode = store.ui.intakeMode || "quick";
  const defPri = activeTpl?.priority || "Medium";
  const defDue = cfg.suggested_deadlines?.[defPri] || new Date(Date.now() + 5 * 86400000).toISOString().slice(0, 10);
  const defPts = activeTpl?.story_points || 2;
  const byAssigneeMap = store.data?.issue_checklists?.by_assignee || {};

  // Local cascading state (Assignee -> Issue Type -> Checklist)
  let selectedAssignee = store.ui.intakeAssignee || "";
  let selectedIssueType = store.ui.intakeIssueType || "";
  let checklistItems = Array.isArray(store.ui.intakeChecklist) ? [...store.ui.intakeChecklist] : [];

  function loadChecklistForSelection(assignee, issueType) {
    const res = getChecklistForAssigneeType(assignee, issueType);
    const merged = [];
    const seen = new Set();
    for (const item of res.items || []) {
      const clean = String(item || "").trim();
      if (clean && !seen.has(clean.toLowerCase())) {
        seen.add(clean.toLowerCase());
        merged.push({ title: clean, included: true });
      }
    }
    if (activeTpl?.subtasks?.length) {
      for (const s of activeTpl.subtasks) {
        const clean = String(typeof s === "string" ? s : s?.title || "").trim();
        if (clean && !seen.has(clean.toLowerCase())) {
          seen.add(clean.toLowerCase());
          merged.push({ title: clean, included: true });
        }
      }
    }
    checklistItems = merged;
    store.ui.intakeChecklist = checklistItems;
  }

  // If a template was picked and an assignee is already chosen, refresh checklist
  if (selectedAssignee && !selectedIssueType) {
    const opts = getAssigneeIssueTypeOptions(selectedAssignee);
    selectedIssueType = activeTpl?.issue_type || opts.all[0]?.name || "Task";
    store.ui.intakeIssueType = selectedIssueType;
    loadChecklistForSelection(selectedAssignee, selectedIssueType);
  }

  viewport.innerHTML = `
    ${renderPageHead({
      iconName: "plus",
      tone: "tone-orange",
      title: "Submit a New Ticket",
      subtitle: "Choose an Assignee to load their Issue Types and required checklist, set your target deadline, and confirm.",
    })}

    <!-- Step 1: 1-Click Starter Template Pills -->
    <div class="ei-card tight mb-16">
      <div class="row-between mb-8">
        <div>
          <strong>Optional Starter Template</strong>
          <span class="small muted"> — pre-fills common fields</span>
        </div>
        ${
          activeTpl
            ? `<button type="button" class="ei-btn ei-btn-xs" id="intake-clear-tpl">${icon("close", 12)}<span>Clear Template</span></button>`
            : ""
        }
      </div>
      <div class="ei-chips">
        ${templates
          .map(
            (tp) => `
            <button type="button" class="ei-chip-btn ${store.ui.intakeTemplateId === tp.id && !store.prefillTool ? "active" : ""}" data-tpl-pick="${esc(tp.id)}">
              ${icon(tp.svg || "sparkles", 13)}<span>${esc(tp.label)}</span>
            </button>`
          )
          .join("")}
      </div>
      ${
        activeTpl
          ? `<div class="ei-banner tone-teal mt-12" style="margin-bottom:0;">
              ${icon("check_circle", 16)}
              <div class="small"><strong>${esc(activeTpl.label)}</strong> applied.</div>
            </div>`
          : ""
      }
    </div>

    <!-- Form Mode Switch -->
    <div class="row-between mb-12">
      <div class="ei-seg">
        <button type="button" class="${mode === "quick" ? "active" : ""}" data-intake-mode="quick">${icon("bolt", 13)}<span>Quick Request (Recommended)</span></button>
        <button type="button" class="${mode === "agile" ? "active" : ""}" data-intake-mode="agile">${icon("sliders", 13)}<span>Detailed Sprint Task</span></button>
      </div>
      <span class="small muted">${icon("clock", 13)} Target Deadline auto-adjusts to Priority SLA; assignee can accept or propose a new date.</span>
    </div>

    <form id="intake-main-form" class="ei-card stack">
      <div class="ei-form-grid">
        <div class="ei-field c-6">
          <label class="ei-label">Your Name <span class="req">*</span></label>
          <input type="text" class="ei-input" name="name" value="${esc(store.user?.name || "")}" placeholder="Enter your full name" required />
        </div>
        <div class="ei-field c-6">
          <label class="ei-label">Your Work Email <span class="req">*</span></label>
          <input type="email" class="ei-input" name="email" value="${esc(store.user?.email || "")}" placeholder="name@ei.study" required />
        </div>

        <div class="ei-field c-12">
          <label class="ei-label">Ticket Headline / Summary <span class="req">*</span></label>
          <input type="text" class="ei-input" name="summary" value="${esc(activeTpl?.summary || "")}" placeholder="e.g., Add regional city filter to Skill Book Dashboard" required />
        </div>
      </div>

      <!-- Cascading Flow: 1. Assignee -> 2. Issue Type -> 3. Auto Checklist -->
      <div id="intake-cascade-box" class="ei-cascade-box"></div>

      <!-- Structured Video Creation Request Form (appears automatically for Vidit Sahai -> Video Creation Request) -->
      <div id="intake-video-form-slot"></div>

      <div class="ei-form-grid">
        <div class="ei-field c-4">
          <label class="ei-label" id="intake-cat-lbl">Category <span class="req">*</span></label>
          <select class="ei-select" name="type" id="intake-cat-sel">
            ${cfg.support_types
              .map((s) => `<option value="${esc(s)}" ${s === (activeTpl?.support_type || cfg.support_types[0]) ? "selected" : ""}>${esc(s)}</option>`)
              .join("")}
          </select>
        </div>
        <div class="ei-field c-4">
          <label class="ei-label">Priority <span class="req">*</span></label>
          <select class="ei-select" name="priority_str" id="intake-pri-sel">
            ${Object.keys(cfg.priorities)
              .map((p) => `<option value="${esc(p)}" ${p === defPri ? "selected" : ""}>${esc(p)} (${esc(cfg.priorities[p].sla_resolve)})</option>`)
              .join("")}
          </select>
        </div>
        <div class="ei-field c-4">
          <label class="ei-label">Target Deadline <span class="req">*</span></label>
          <input type="date" class="ei-input" name="due_date" id="intake-due-in" value="${esc(defDue)}" required />
        </div>

        ${
          mode === "agile"
            ? `
            <div class="ei-field c-3">
              <label class="ei-label">Team</label>
              <select class="ei-select" name="team">
                ${teams.map((tm) => `<option value="${esc(tm)}" ${tm === activeTpl?.team ? "selected" : ""}>${esc(tm)}</option>`).join("")}
              </select>
            </div>
            <div class="ei-field c-3">
              <label class="ei-label">Component</label>
              <select class="ei-select" name="component">
                ${cfg.components.map((c) => `<option value="${esc(c)}" ${c === activeTpl?.component ? "selected" : ""}>${esc(c)}</option>`).join("")}
              </select>
            </div>
            <div class="ei-field c-3">
              <label class="ei-label">Target Sprint</label>
              <select class="ei-select" name="sprint">
                ${cfg.sprints.map((s) => `<option value="${esc(s)}">${esc(s)}</option>`).join("")}
              </select>
            </div>
            <div class="ei-field c-3">
              <label class="ei-label">Epic</label>
              <select class="ei-select" name="epic">
                ${cfg.epics.map((ep) => `<option value="${esc(ep)}" ${ep === activeTpl?.epic ? "selected" : ""}>${esc(ep)}</option>`).join("")}
              </select>
            </div>
            <div class="ei-field c-3">
              <label class="ei-label">Story Points</label>
              <select class="ei-select" name="story_points" id="intake-pts-sel">
                ${[1, 2, 3, 5, 8, 13].map((p) => `<option value="${p}" ${p === defPts ? "selected" : ""}>${p} pts</option>`).join("")}
              </select>
            </div>
            <div class="ei-field c-3">
              <label class="ei-label">Est. Hours</label>
              <input type="number" class="ei-input" name="estimated_hours" id="intake-hrs-in" min="0.5" max="200" step="0.5" value="${defPts * 2}" />
            </div>
            <div class="ei-field c-3">
              <label class="ei-label">Blocked By (Optional)</label>
              <input type="text" class="ei-input" name="blocked_by" placeholder="e.g. EI-1001" />
            </div>
            <div class="ei-field c-3">
              <label class="ei-label">Labels (comma-separated)</label>
              <input type="text" class="ei-input" name="labels" placeholder="ats-2026, sql" />
            </div>
          `
            : ""
        }

        <div class="ei-field c-12">
          <label class="ei-label">Deliverables &amp; Acceptance Criteria <span class="req" id="intake-req-star">*</span></label>
          <textarea class="ei-textarea" id="intake-req-ta" name="requirements" placeholder="List required KPIs, columns, dimensions, or steps to reproduce..." required>${esc(activeTpl?.requirements || "")}</textarea>
        </div>

        <div class="ei-field c-12">
          <label class="ei-label">Business Context &amp; Stakeholders <span class="req" id="intake-desc-star">*</span></label>
          <textarea class="ei-textarea" id="intake-desc-ta" name="description" style="min-height:70px;" placeholder="Why is this needed and who will use it?" required>${esc(activeTpl?.description || "")}</textarea>
        </div>
      </div>

      <details class="ei-details">
        <summary>${icon("mail", 15)}<span>Reference URL &amp; Email Notification Preferences</span><span class="chev">${icon("chevron_down", 15)}</span></summary>
        <div class="body">
          <div class="ei-form-grid mt-8">
            <div class="ei-field c-6">
              <label class="ei-label">Reference Dashboard / Figma / Doc URL</label>
              <input type="text" class="ei-input" name="url" value="${esc(activeTpl?.url || "")}" placeholder="https://..." />
            </div>
            <div class="ei-field c-6">
              <label class="ei-label">Additional CC (comma-separated)</label>
              <input type="text" class="ei-input" name="cc_str" placeholder="manager@ei.study" />
            </div>
          </div>
          <div class="row mt-12" style="gap:18px;">
            <label class="ei-check"><input type="checkbox" name="notify_user" checked /><span>Email Me (Requester)</span></label>
            <label class="ei-check"><input type="checkbox" name="notify_ass" checked /><span>Email Assignee</span></label>
            <label class="ei-check"><input type="checkbox" name="notify_adm" checked /><span>Email Admin</span></label>
          </div>
        </div>
      </details>

      ${mode === "agile" ? renderStoryPointGuide(false) : ""}

      <div class="row-between">
        <span class="small muted">You will preview all details, checklist items, and email recipients before submitting.</span>
        <button type="submit" class="ei-btn ei-btn-primary">${icon("clipboard_check", 16)}<span>Review &amp; Confirm Ticket</span></button>
      </div>
    </form>
  `;

  function renderCascadeSection() {
    const box = document.getElementById("intake-cascade-box");
    if (!box) return;

    const opts = selectedAssignee ? getAssigneeIssueTypeOptions(selectedAssignee) : null;
    const selectedTypeObj = opts ? opts.all.find((x) => x.name.toLowerCase() === selectedIssueType.toLowerCase()) || null : null;
    const includedCount = checklistItems.filter((c) => c.included).length;

    box.innerHTML = `
      <div class="row-between mb-12">
        <div class="row" style="gap:8px;">
          <span class="pill tone-teal">${icon("clipboard_check", 13)}<span>Assignee → Issue Type → Checklist</span></span>
          <span class="small muted">Issue types and checklists adapt automatically to the selected assignee</span>
        </div>
        ${
          store.user
            ? `<button type="button" class="ei-btn ei-btn-xs ei-btn-ghost" id="intake-manage-my-types">${icon("sliders", 12)}<span>Configure My Issue Types →</span></button>`
            : ""
        }
      </div>

      <div class="ei-form-grid">
        <!-- Step 1: Select Assignee -->
        <div class="ei-field ${selectedAssignee ? "c-6" : "c-12"}">
          <label class="ei-label">1. Select Assignee <span class="req">*</span></label>
          <select class="ei-select" name="assigned_to" id="intake-ass-sel" required>
            <option value="" ${!selectedAssignee ? "selected" : ""}>-- Choose an Assignee to load their Issue Types --</option>
            <option value="Unassigned" ${selectedAssignee === "Unassigned" ? "selected" : ""}>Unassigned (Route to Team · Standard Issue Types)</option>
            ${activeUsers
              .map((uName) => {
                const cnt = (byAssigneeMap[uName] || []).length;
                return `<option value="${esc(uName)}" ${selectedAssignee === uName ? "selected" : ""}>${esc(uName)}${cnt ? ` (${cnt} configured type${cnt > 1 ? "s" : ""})` : ""}</option>`;
              })
              .join("")}
          </select>
        </div>

        <!-- Step 2: Issue Types appear after Assignee is selected -->
        ${
          selectedAssignee
            ? `<div class="ei-field c-6">
                <label class="ei-label">2. Issue Type for ${esc(selectedAssignee)} <span class="req">*</span></label>
                <select class="ei-select" name="issue_type" id="intake-itype-sel" required>
                  ${
                    opts.custom.length
                      ? `<optgroup label="${esc(selectedAssignee)}'s Configured Issue Types">
                          ${opts.custom
                            .map(
                              (it) =>
                                `<option value="${esc(it.name)}" ${it.name.toLowerCase() === selectedIssueType.toLowerCase() ? "selected" : ""}>${esc(it.name)} (${it.checklist.length} checklist items)</option>`
                            )
                            .join("")}
                        </optgroup>`
                      : ""
                  }
                  <optgroup label="Standard Issue Types">
                    ${opts.standard
                      .map(
                        (it) =>
                          `<option value="${esc(it.name)}" ${it.name.toLowerCase() === selectedIssueType.toLowerCase() ? "selected" : ""}>${esc(it.name)}${it.checklist.length ? ` (${it.checklist.length} default items)` : ""}</option>`
                      )
                      .join("")}
                  </optgroup>
                </select>
                ${selectedTypeObj?.description ? `<div class="small muted mt-8">${esc(selectedTypeObj.description)}</div>` : ""}
              </div>`
            : `<div class="ei-field c-12">
                <div class="ei-cascade-hint">
                  ${icon("arrow_right", 14)}
                  <span>Select an <b>Assignee</b> above — their Issue Types and required Checklist will appear here automatically.</span>
                </div>
              </div>`
        }
      </div>

      <!-- Step 3: Checklist appears based on selected Issue Type (replaced by Phase/Sub-Category Checklist for Video Creation Request) -->
      ${
        selectedAssignee && selectedIssueType && !isViditVideoRequest(selectedAssignee, selectedIssueType)
          ? `<div class="ei-cascade-checklist mt-12">
              <div class="row-between mb-8">
                <div class="row" style="gap:8px;">
                  <strong style="font-size:0.86rem;">3. Checklist for "${esc(selectedIssueType)}"</strong>
                  <span class="pill ${selectedTypeObj?.source === "assignee" ? "tone-violet" : "tone-slate"}">
                    ${selectedTypeObj?.source === "assignee" ? `${esc(selectedAssignee)}'s Checklist` : "Standard Default"}
                  </span>
                </div>
                <span class="small muted"><b>${includedCount}</b> of ${checklistItems.length} item(s) will be attached</span>
              </div>

              ${
                checklistItems.length
                  ? `<div class="stack-sm mb-8">
                      ${checklistItems
                        .map(
                          (c, idx) => `
                          <div class="ei-chk-builder-row">
                            <label class="ei-check grow">
                              <input type="checkbox" ${c.included ? "checked" : ""} data-intake-chk-toggle="${idx}" />
                              <span style="${c.included ? "" : "text-decoration:line-through; opacity:0.55;"}">${esc(c.title)}</span>
                            </label>
                            <button type="button" class="ei-icon-btn sm" data-intake-chk-del="${idx}" title="Remove item">${icon("close", 12)}</button>
                          </div>`
                        )
                        .join("")}
                    </div>`
                  : `<div class="small muted mb-8">No checklist items yet for this issue type. Add items below if needed.</div>`
              }

              <div class="row" style="gap:8px;">
                <input type="text" class="ei-input grow" id="intake-add-chk-in" placeholder="Add an extra checklist item for this ticket..." style="height:34px; font-size:0.82rem;" />
                <button type="button" class="ei-btn ei-btn-xs" id="intake-add-chk-btn">${icon("plus", 12)}<span>Add Item</span></button>
              </div>
            </div>`
          : ""
      }
    `;

    box.querySelector("#intake-manage-my-types")?.addEventListener("click", () => {
      store.ui.wsTab = "checklists";
      store.callbacks.navigate("ajwine", "workspace");
    });

    box.querySelector("#intake-ass-sel")?.addEventListener("change", (e) => {
      selectedAssignee = e.target.value;
      store.ui.intakeAssignee = selectedAssignee;
      if (selectedAssignee) {
        const nextOpts = getAssigneeIssueTypeOptions(selectedAssignee);
        // Prefer assignee's first custom issue type if they defined any, otherwise template or Task
        selectedIssueType =
          (nextOpts.custom.length ? nextOpts.custom[0].name : "") ||
          activeTpl?.issue_type ||
          nextOpts.all[0]?.name ||
          "Task";
        store.ui.intakeIssueType = selectedIssueType;
        loadChecklistForSelection(selectedAssignee, selectedIssueType);
      } else {
        selectedIssueType = "";
        store.ui.intakeIssueType = "";
        checklistItems = [];
        store.ui.intakeChecklist = [];
      }
      renderCascadeSection();
    });

    box.querySelector("#intake-itype-sel")?.addEventListener("change", (e) => {
      selectedIssueType = e.target.value;
      store.ui.intakeIssueType = selectedIssueType;
      loadChecklistForSelection(selectedAssignee, selectedIssueType);
      renderCascadeSection();
    });

    box.querySelectorAll("[data-intake-chk-toggle]").forEach((cb) =>
      cb.addEventListener("change", () => {
        const idx = Number(cb.getAttribute("data-intake-chk-toggle"));
        if (checklistItems[idx]) {
          checklistItems[idx].included = cb.checked;
          store.ui.intakeChecklist = checklistItems;
          renderCascadeSection();
        }
      })
    );

    box.querySelectorAll("[data-intake-chk-del]").forEach((btn) =>
      btn.addEventListener("click", () => {
        const idx = Number(btn.getAttribute("data-intake-chk-del"));
        checklistItems.splice(idx, 1);
        store.ui.intakeChecklist = checklistItems;
        renderCascadeSection();
      })
    );

    const addExtraChecklistItem = () => {
      const inp = box.querySelector("#intake-add-chk-in");
      const val = inp?.value?.trim() || "";
      if (!val) return;
      checklistItems.push({ title: val, included: true });
      store.ui.intakeChecklist = checklistItems;
      renderCascadeSection();
      box.querySelector("#intake-add-chk-in")?.focus();
    };
    box.querySelector("#intake-add-chk-btn")?.addEventListener("click", addExtraChecklistItem);
    box.querySelector("#intake-add-chk-in")?.addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        addExtraChecklistItem();
      }
    });

    // Toggle Vidit Sahai's Phase-as-Category / Sub-Category-as-Checklist Video Creation Request form
    const vrSlot = document.getElementById("intake-video-form-slot");
    const reqTa = document.getElementById("intake-req-ta");
    const descTa = document.getElementById("intake-desc-ta");
    const reqStar = document.getElementById("intake-req-star");
    const descStar = document.getElementById("intake-desc-star");
    const catSel = document.getElementById("intake-cat-sel");
    const catLbl = document.getElementById("intake-cat-lbl");
    const showVideoForm = isViditVideoRequest(selectedAssignee, selectedIssueType);

    if (vrSlot) {
      if (showVideoForm) {
        if (!vrSlot.querySelector("#vr-form-root")) {
          const curDue = document.getElementById("intake-due-in")?.value || defDue;
          vrSlot.innerHTML = renderVideoRequestFormHtml(curDue, "ALL");

          // Populate Category dropdown with Phases (Phase = Category)
          if (catLbl) catLbl.innerHTML = `Phase (Category) <span class="req">*</span>`;
          if (catSel) {
            catSel.innerHTML = VIDEO_PHASE_CATEGORIES.map(
              (ph) => `<option value="${esc(ph.key)}">${esc(ph.label)}</option>`
            ).join("");
            catSel.value = "ALL";
          }

          const vrApi = bindVideoRequestFormEvents(vrSlot, {
            onPhaseChange: (phaseKey) => {
              if (catSel) catSel.value = phaseKey;
            },
          });
          if (catSel) {
            catSel.onchange = () => {
              vrApi?.applyPhase(catSel.value || "ALL");
            };
          }

          const vrDue = vrSlot.querySelector("#vr-deadline-date");
          const mainDue = document.getElementById("intake-due-in");
          vrDue?.addEventListener("change", () => {
            if (mainDue && vrDue.value) mainDue.value = vrDue.value;
          });
          mainDue?.addEventListener("change", () => {
            if (vrDue && mainDue.value) vrDue.value = mainDue.value;
          });
        }
        if (reqTa) reqTa.required = false;
        if (descTa) descTa.required = false;
        if (reqStar) reqStar.style.display = "none";
        if (descStar) descStar.style.display = "none";
      } else {
        if (vrSlot.innerHTML) {
          vrSlot.innerHTML = "";
          if (catLbl) catLbl.innerHTML = `Category <span class="req">*</span>`;
          if (catSel) {
            catSel.onchange = null;
            catSel.innerHTML = cfg.support_types
              .map((s) => `<option value="${esc(s)}" ${s === (activeTpl?.support_type || cfg.support_types[0]) ? "selected" : ""}>${esc(s)}</option>`)
              .join("");
          }
        }
        if (reqTa) reqTa.required = true;
        if (descTa) descTa.required = true;
        if (reqStar) reqStar.style.display = "";
        if (descStar) descStar.style.display = "";
      }
    }
  }

  renderCascadeSection();

  viewport.querySelectorAll("[data-tpl-pick]").forEach((b) =>
    b.addEventListener("click", () => {
      const id = b.getAttribute("data-tpl-pick");
      store.prefillTool = null;
      store.ui.intakeTemplateId = store.ui.intakeTemplateId === id ? "" : id;
      renderCreateTicketView(viewport);
    })
  );
  document.getElementById("intake-clear-tpl")?.addEventListener("click", () => {
    store.prefillTool = null;
    store.ui.intakeTemplateId = "";
    renderCreateTicketView(viewport);
  });
  viewport.querySelectorAll("[data-intake-mode]").forEach((b) =>
    b.addEventListener("click", () => {
      store.ui.intakeMode = b.getAttribute("data-intake-mode");
      renderCreateTicketView(viewport);
    })
  );

  document.getElementById("intake-pri-sel")?.addEventListener("change", (e) => {
    const sug = cfg.suggested_deadlines?.[e.target.value];
    const dueIn = document.getElementById("intake-due-in");
    if (sug && dueIn) dueIn.value = sug;
  });
  document.getElementById("intake-pts-sel")?.addEventListener("change", (e) => {
    const hrsIn = document.getElementById("intake-hrs-in");
    if (hrsIn) hrsIn.value = String(Number(e.target.value) * 2);
  });

  document.getElementById("intake-main-form")?.addEventListener("submit", (e) => {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    const v = Object.fromEntries(fd.entries());
    if (!selectedAssignee) {
      toast("Please choose an Assignee first so their Issue Types and Checklist load.", "error");
      document.getElementById("intake-ass-sel")?.focus();
      return;
    }
    if (!selectedIssueType) {
      toast("Please choose an Issue Type.", "error");
      return;
    }
    if (!v.due_date) {
      toast("Target Deadline is required for every ticket.", "error");
      return;
    }

    let customForm = {};
    let reqText = (v.requirements || "").trim();
    let descText = (v.description || "").trim();
    let finalDueDate = v.due_date;
    let finalSubtasks = checklistItems.filter((c) => c.included && c.title).map((c) => c.title);
    let finalCategory = v.type;

    if (isViditVideoRequest(selectedAssignee, selectedIssueType)) {
      const vrRes = collectAndValidateVideoRequestForm(document.getElementById("intake-video-form-slot"));
      if (!vrRes.ok) {
        toast(vrRes.error, "error");
        return;
      }
      customForm = vrRes.data;
      finalDueDate = vrRes.data.deadline || finalDueDate;
      finalCategory = vrRes.data.phase_category || "Content Request (Plan · Script · Format)";
      finalSubtasks = vrRes.checklistItems || [];
      reqText = reqText ? `${vrRes.formattedText}\n\nAdditional Deliverables:\n${reqText}` : vrRes.formattedText;
      descText = descText || `Video Creation Request · ${finalCategory}`;
    }

    const pri = v.priority_str || "Medium";
    const spPts = Number(v.story_points || activeTpl?.story_points || (pri === "Critical" ? 5 : pri === "High" ? 3 : 2));
    const payload = {
      mode,
      name: v.name.trim(),
      email: v.email.trim(),
      summary: v.summary.trim(),
      type: finalCategory,
      issue_type: selectedIssueType,
      priority_str: pri,
      due_date: finalDueDate,
      assigned_to: selectedAssignee,
      team: v.team || activeTpl?.team || "",
      component: v.component || activeTpl?.component || "",
      sprint: v.sprint || (selectedAssignee !== "Unassigned" ? cfg.sprints[0] : "Backlog"),
      epic: v.epic || activeTpl?.epic || cfg.epics[0],
      story_points: spPts,
      estimated_hours: Number(v.estimated_hours || spPts * 2),
      blocked_by: (v.blocked_by || "").trim(),
      labels: v.labels || (activeTpl ? ["support-request"] : []),
      url: (v.url || "").trim(),
      requirements: reqText,
      description: descText,
      subtasks: finalSubtasks,
      custom_form: customForm,
      apply_default_checklist: false,
      source_note: activeTpl ? `Submitted via Template: ${activeTpl.label}` : `Submitted via ${mode === "agile" ? "Detailed Sprint Task" : "Quick Request"}`,
    };

    const notifications = {
      notify_user: fd.has("notify_user"),
      notify_ass: fd.has("notify_ass"),
      notify_adm: fd.has("notify_adm"),
      cc_str: (v.cc_str || "").trim(),
    };

    openConfirmSubmissionModal(payload, notifications, () => {
      store.prefillTool = null;
      store.ui.intakeTemplateId = "";
      store.ui.intakeAssignee = "";
      store.ui.intakeIssueType = "";
      store.ui.intakeChecklist = [];
    });
  });
}

// ============================================================
// 5. TRACK TICKET STATUS (BY ID, EMAIL, OR NAME)
// ============================================================
export function renderTrackTicketView(viewport) {
  const tickets = store.data?.tickets || [];
  if (!store.trackQuery && store.user?.email) {
    store.trackQuery = store.user.email;
  }
  const q = String(store.trackQuery || "").trim();
  const recentIds = [...tickets].slice(-8).reverse().map((t) => t.id);

  let matches = [];
  if (q) {
    const qLow = q.toLowerCase().replace(/^#/, "");
    const qComp = qLow.replace(/[^a-z0-9]/g, "");
    matches = tickets.filter((t) => {
      const idLow = String(t.id || "").toLowerCase();
      const idComp = idLow.replace(/[^a-z0-9]/g, "");
      const idNum = idLow.replace(/[^0-9]/g, "");
      return (
        idLow.includes(qLow) ||
        (qComp && (idComp === qComp || idNum === qComp)) ||
        String(t.email || "").toLowerCase().includes(qLow) ||
        String(t.name || "").toLowerCase().includes(qLow) ||
        String(t.summary || "").toLowerCase().includes(qLow)
      );
    });
  }

  viewport.innerHTML = `
    ${renderPageHead({
      iconName: "search",
      tone: "tone-violet",
      title: "Track Ticket Status",
      subtitle: "Enter any Ticket ID (e.g., EI-1001 or 1001), work email, or requester name to check live progress, countdown timers, and deadline proposals.",
    })}

    ${renderSectionHelp("track")}

    <div class="ei-card tight mb-16 stack-sm">
      <div class="row" style="gap:10px;">
        <div class="ei-search grow">
          ${icon("search", 15)}
          <input type="text" class="ei-input" id="trk-input" value="${esc(q)}" placeholder="Enter Ticket ID (e.g., EI-1001, 1003), work email (neha.patel@ei.study), or name..." />
        </div>
        ${q ? `<button type="button" class="ei-btn" id="trk-clear">${icon("close", 14)}<span>Clear</span></button>` : ""}
      </div>
      <div class="row" style="gap:6px;">
        <span class="small muted">Quick jump:</span>
        ${recentIds
          .map((id) => `<button type="button" class="ei-chip-btn ${q.toUpperCase() === id.toUpperCase() ? "active" : ""}" data-trk-pill="${esc(id)}">${esc(id)}</button>`)
          .join("")}
      </div>
    </div>

    ${
      !q
        ? `<div class="ei-empty">${icon("ticket", 24)}<div>Enter a Ticket ID above or click any recent ticket pill to inspect live workflow milestones and timers.</div></div>`
        : !matches.length
        ? `<div class="ei-empty">${icon("alert_circle", 22)}<div>No tickets matched "<b>${esc(q)}</b>". Double-check your Ticket ID or Work Email.</div></div>`
        : `<div class="small muted mb-12">Showing <b>${matches.length}</b> matching ticket(s)</div>
           <div class="stack">
             ${matches
               .map((t) => {
                 const subs = t.subtasks || [];
                 const doneS = subs.filter((s) => s.done).length;
                 const subPct = subs.length ? Math.round((doneS / subs.length) * 100) : 0;
                 return `
                   <div class="ei-card stack">
                     <div class="row-between">
                       <div>
                         <div class="row mb-8" style="gap:6px;">
                           <span class="key-badge ${issueTypeTone(t.issue_type)}">${icon(issueTypeIcon(t.issue_type), 12)}<span>${esc(t.id)}</span></span>
                           <span class="pill ${statusTone(t.status)}">${icon(statusIcon(t.status), 12)}<span>${esc(t.status)}</span></span>
                           <span class="pill ${priorityTone(t.priority_str)}">${esc(t.priority_str)} Priority</span>
                           <span class="small muted">Owner: <b>${esc(t.assigned_to)}</b> · ${esc(t.team)}</span>
                         </div>
                         <h3>${esc(t.summary)}</h3>
                       </div>
                       <button type="button" class="ei-btn ei-btn-sm" data-open-ticket="${esc(t.id)}">${icon("external_link", 13)}<span>Full Command Drawer</span></button>
                     </div>

                     ${renderDeadlineNegotiationHtml(t, "trk")}
                     ${renderStepperHtml(t.status, t.blocked_by)}

                     ${
                       subs.length
                         ? `<div>
                             <div class="ei-progress-label"><span>Checklist Progress</span><span>${doneS}/${subs.length} steps (${subPct}%)</span></div>
                             <div class="ei-progress"><div style="width:${subPct}%"></div></div>
                           </div>`
                         : ""
                     }

                     <details class="ei-details">
                       <summary>${icon("forum", 15)}<span>Discussion (${(t.comments || []).length}) &amp; Audit Timeline (${(t.assigned_history || []).length})</span><span class="chev">${icon("chevron_down", 15)}</span></summary>
                       <div class="body">
                         <div class="grid-2 mt-12">
                           <div class="stack-sm">
                             ${
                               (t.comments || []).length
                                 ? t.comments
                                     .map(
                                       (cm) => `<div class="ei-comment"><span class="who">${esc(cm.author)}</span><span class="when">${esc(cm.timestamp)}</span><div class="mt-8">${esc(cm.text)}</div></div>`
                                     )
                                     .join("")
                                 : `<div class="small muted">No comments yet.</div>`
                             }
                             <div class="row mt-8" style="gap:6px;">
                               <input type="text" class="ei-input grow" data-trk-cm-in="${esc(t.id)}" placeholder="Post a follow-up question or note..." />
                               <label class="ei-check"><input type="checkbox" data-trk-cm-mail="${esc(t.id)}" /><span>Email Owner</span></label>
                               <button type="button" class="ei-btn ei-btn-primary ei-btn-sm" data-trk-cm-send="${esc(t.id)}">${icon("send", 13)}<span>Send</span></button>
                             </div>
                           </div>
                           <div class="ei-timeline">
                             ${[...(t.assigned_history || [])]
                               .reverse()
                               .map(
                                 (h) => `
                                 <div class="ei-tl-item">
                                   <div><b>${esc(h.from_status)} → ${esc(h.to_status)}</b></div>
                                   <div class="small muted">${esc(h.timestamp)} · ${esc(h.by)} — ${esc(h.note)}</div>
                                 </div>`
                               )
                               .join("")}
                           </div>
                         </div>
                       </div>
                     </details>

                     ${
                       (t.delivery_log || []).length
                         ? `<details class="ei-details">
                             <summary>${icon("mail", 15)}<span>Email Delivery Receipts (${t.delivery_log.length})</span><span class="chev">${icon("chevron_down", 15)}</span></summary>
                             <div class="body mt-8">${renderDeliveryRowsHtml([...t.delivery_log].reverse())}</div>
                           </details>`
                         : ""
                     }
                   </div>`;
               })
               .join("")}
           </div>`
    }
  `;

  document.getElementById("trk-input")?.addEventListener("input", (e) => {
    const pos = e.target.selectionStart;
    store.trackQuery = e.target.value;
    renderTrackTicketView(viewport);
    const next = document.getElementById("trk-input");
    if (next) {
      next.focus();
      next.setSelectionRange(pos, pos);
    }
  });
  document.getElementById("trk-clear")?.addEventListener("click", () => {
    store.trackQuery = "";
    renderTrackTicketView(viewport);
  });
  viewport.querySelectorAll("[data-trk-pill]").forEach((b) =>
    b.addEventListener("click", () => {
      store.trackQuery = b.getAttribute("data-trk-pill");
      renderTrackTicketView(viewport);
    })
  );
  viewport.querySelectorAll("[data-open-ticket]").forEach((b) =>
    b.addEventListener("click", () => openTicketDrawer(b.getAttribute("data-open-ticket")))
  );

  bindDeadlinePanelEvents(viewport, () => store.callbacks.renderAll());

  viewport.querySelectorAll("[data-trk-cm-send]").forEach((btn) =>
    btn.addEventListener("click", async () => {
      const tid = btn.getAttribute("data-trk-cm-send");
      const inp = viewport.querySelector(`[data-trk-cm-in="${tid}"]`);
      const mailChk = viewport.querySelector(`[data-trk-cm-mail="${tid}"]`);
      const text = inp?.value?.trim() || "";
      if (!text) return;
      btn.disabled = true;
      try {
        const res = await api(`/api/tickets/${encodeURIComponent(tid)}/comments`, {
          method: "POST",
          body: { text, notify_assignee: Boolean(mailChk?.checked), notify_reporter: false },
        });
        syncStoreTickets(res);
        toast("Follow-up note posted");
        store.callbacks.renderAll();
      } catch (err) {
        toast(err.message, "error");
        btn.disabled = false;
      }
    })
  );
}
