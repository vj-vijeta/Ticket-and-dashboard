/**
 * Ei Workspace — Team Capacity, Analytics, Standup, My Workspace, Admin Console & Guide Views
 */
import { openGuidedTourModal, openLoginModal, openTicketDrawer } from "./drawer.js";
import { icon } from "./icons.js";
import {
  BASE,
  api,
  computeDeadlineInfo,
  copyText,
  downloadTextFile,
  esc,
  formatFriendlyDate,
  isAdminUser,
  isLeaderUser,
  issueTypeTone,
  objectsToCsv,
  persistUser,
  personHtml,
  priorityTone,
  renderCountdownBadge,
  renderDeadlineStatusPill,
  renderKpiGrid,
  renderPageHead,
  renderSectionHelp,
  renderStoryPointGuide,
  renderTicketCardHtml,
  renderWorkflowSvg,
  searchTicketsClient,
  statusIcon,
  statusTone,
  store,
  syncStoreTickets,
  toast,
} from "./utils.js";
import { bindTicketCardDelegation } from "./views_ajwine_core.js";

function renderInlineLoginCard(destination) {
  return `
    <div class="ei-login ei-card stack">
      <div class="ei-login-hero">
        <div class="logo">Ei</div>
        <h2>Sign in to ${esc(destination)}</h2>
        <p>Unified access to My Workspace, Live Timers, Capacity Rebalancer &amp; Admin Governance</p>
      </div>
      <form id="inline-login-form" class="stack">
        <div class="ei-field">
          <label class="ei-label">Work Email or User ID</label>
          <input type="text" class="ei-input" id="il-ident" placeholder="e.g. vijeta@ei.study, priya.sharma@ei.study, or admin" />
        </div>
        <div class="ei-field">
          <label class="ei-label">Password</label>
          <input type="password" class="ei-input" id="il-pwd" placeholder="Enter password" />
        </div>
        <button type="submit" class="ei-btn ei-btn-primary ei-btn-block">${icon("login", 15)}<span>Sign In</span></button>
        <div class="small muted" style="text-align:center;">Tip: Sign in with your <code>@ei.study</code> work email or <code>admin</code>.</div>
      </form>
    </div>
  `;
}

function bindInlineLogin(viewport) {
  viewport.querySelector("#inline-login-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const identifier = document.getElementById("il-ident").value.trim();
    const password = document.getElementById("il-pwd").value;
    try {
      const res = await api("/api/auth/login", { method: "POST", body: { identifier, password } });
      persistUser(res.user);
      const boot = await api("/api/bootstrap");
      store.data = boot;
      toast(`Welcome back, ${res.user.name}`);
      store.callbacks.renderAll();
    } catch (err) {
      toast(err.message, "error");
    }
  });
}

// ============================================================
// 6. TEAM CAPACITY, ANALYTICS, STANDUP & WORKFLOW STANDARDS
// ============================================================
export async function renderInsightsView(viewport) {
  const tickets = store.data?.tickets || [];
  const users = store.data?.users || [];
  const org = store.data?.org || { departments: [], teams: [] };
  const cfg = store.data.config;
  const iTab = store.ui.insightsTab || "capacity";

  let subHtml = "";

  if (iTab === "capacity") {
    const leader = isLeaderUser();
    const scopeDept = store.ui.capDept;
    const scopeTeam = store.ui.capTeam;

    let scopedUsers = users.filter((u) => u.status !== "Inactive");
    if (scopeDept !== "All Departments") scopedUsers = scopedUsers.filter((u) => u.department === scopeDept);
    if (scopeTeam !== "All Teams") scopedUsers = scopedUsers.filter((u) => u.team === scopeTeam);

    const scopedNames = new Set(scopedUsers.map((u) => u.name));
    const scopedTickets =
      scopeDept === "All Departments" && scopeTeam === "All Teams"
        ? tickets
        : tickets.filter((t) => scopedNames.has(t.assigned_to) || t.team === scopeTeam);

    const OVERLOAD = 10;
    const AVAIL = 5;
    const capRows = scopedUsers
      .map((u) => {
        const uTix = tickets.filter((t) => t.assigned_to === u.name);
        const uOpen = uTix.filter((t) => t.status !== "Done");
        const pts = uOpen.reduce((a, t) => a + Number(t.story_points || 2), 0);
        const hrs = uTix.reduce((a, t) => a + Number(t.logged_hours || 0), 0);
        const est = uOpen.reduce((a, t) => a + Number(t.estimated_hours || 4), 0);
        const blk = uOpen.filter((t) => t.status === "Blocked" || t.blocked_by).length;
        const health = pts > OVERLOAD ? "Overloaded" : pts <= AVAIL ? "Available" : "Balanced";
        return { Member: u.name, Role: u.role, Team: u.team, Active: uOpen.length, Points: pts, EstHrs: est.toFixed(1), LoggedHrs: hrs.toFixed(1), Blocked: blk, Health: health };
      })
      .sort((a, b) => b.Points - a.Points);

    const unassignedOpen = scopedTickets.filter((t) => t.assigned_to === "Unassigned" && t.status !== "Done");
    const overloaded = capRows.filter((r) => r.Health === "Overloaded");
    const available = capRows.filter((r) => r.Health === "Available");

    // Local preview simulation for Smart Rebalancer
    let previewMoves = [];
    if (leader && capRows.length && available.length) {
      const movable = [];
      unassignedOpen.filter((t) => ["Backlog", "To Do"].includes(t.status)).forEach((t) => movable.push(["Unassigned", t]));
      overloaded.forEach((om) => {
        const cands = tickets
          .filter((t) => t.assigned_to === om.Member && ["Backlog", "To Do"].includes(t.status))
          .sort((a, b) => Number(a.story_points || 2) - Number(b.story_points || 2));
        let ptsNow = om.Points;
        for (const c of cands) {
          if (ptsNow <= OVERLOAD) break;
          movable.push([om.Member, c]);
          ptsNow -= Number(c.story_points || 2);
        }
      });
      const sim = Object.fromEntries(capRows.map((r) => [r.Member, r.Points]));
      for (const [src, tk] of movable) {
        const dst = Object.keys(sim).reduce((best, m) => (sim[m] < sim[best] ? m : best), Object.keys(sim)[0]);
        if (dst === src) continue;
        previewMoves.push({ id: tk.id, summary: tk.summary, pts: tk.story_points || 2, from: src, to: dst });
        sim[dst] += Number(tk.story_points || 2);
        if (sim[src] !== undefined) sim[src] = Math.max(0, sim[src] - Number(tk.story_points || 2));
      }
    }

    const escalations = scopedTickets.filter(
      (t) => t.status !== "Done" && (t.status === "Blocked" || t.blocked_by || t.priority_str === "Critical" || computeDeadlineInfo(t).bucket === "overdue")
    );

    subHtml = `
      <div class="row mb-16" style="gap:10px;">
        <select class="ei-select" id="cap-dept" style="max-width:300px;">
          <option value="All Departments">All Departments</option>
          ${org.departments.map((d) => `<option value="${esc(d)}" ${scopeDept === d ? "selected" : ""}>${esc(d)}</option>`).join("")}
        </select>
        <select class="ei-select" id="cap-team" style="max-width:300px;">
          <option value="All Teams">All Teams</option>
          ${org.teams.map((tm) => `<option value="${esc(tm)}" ${scopeTeam === tm ? "selected" : ""}>${esc(tm)}</option>`).join("")}
        </select>
      </div>

      ${renderKpiGrid([
        { label: "Monitored Members", value: scopedUsers.length, sub: "Active team members", tone: "tone-indigo", icon: "users" },
        { label: "Overloaded (>10p)", value: overloaded.length, sub: "Needs rebalancing", tone: overloaded.length ? "tone-rose" : "tone-emerald", icon: "alert_triangle" },
        { label: "Available (<=5p)", value: available.length, sub: "Ready for work", tone: "tone-emerald", icon: "check_circle" },
        { label: "Unassigned Queue", value: unassignedOpen.length, sub: "Awaiting owner", tone: unassignedOpen.length ? "tone-orange" : "tone-teal", icon: "inbox" },
      ])}

      <div class="grid-3 mt-16">
        ${capRows
          .map((r) => {
            const tone = r.Health === "Overloaded" ? "tone-rose" : r.Health === "Available" ? "tone-emerald" : "tone-indigo";
            const barColor = r.Health === "Overloaded" ? "#e11d48" : r.Health === "Available" ? "#059669" : "#4f46e5";
            const pct = Math.min(100, Math.round((r.Points / 12) * 100));
            return `
              <div class="ei-card tight stack-sm">
                <div class="row-between">
                  <div>
                    <div style="font-weight:700;">${personHtml(r.Member)}</div>
                    <div class="small muted mt-8">${esc(r.Role)} · ${esc(r.Team)}</div>
                  </div>
                  <span class="pill ${tone}">${esc(r.Health)}</span>
                </div>
                <div class="row-between small muted">
                  <span><b>${r.Active}</b> active tickets</span>
                  <span><b>${r.Points} pts</b> · ${r.LoggedHrs}h logged</span>
                </div>
                <div class="ei-progress"><div style="width:${pct}%; background:${barColor};"></div></div>
              </div>`;
          })
          .join("")}
      </div>

      <div class="ei-card mt-16 stack">
        <h3>${icon("swap", 17)} Smart Workload Rebalancer</h3>
        ${
          !leader
            ? `<div class="ei-soft small muted">Viewing capacity in read-only mode (${esc(store.user?.role || "Guest")}). Sign in as a Team Lead, Manager, Department Head, or Administrator to run automated workload rebalancing.</div>`
            : !previewMoves.length
            ? `<div class="ei-banner tone-emerald" style="margin-bottom:0;">${icon("check_circle", 17)}<div><div class="t">Workload is balanced</div><div class="s">No overloaded (>10p) or unassigned To Do/Backlog reassignments needed right now.</div></div></div>`
            : `
              <div class="small muted">Proposed rebalance of <b>${previewMoves.length}</b> ticket(s) across teammates with available bandwidth:</div>
              <div class="ei-table-wrap">
                <table class="ei-table">
                  <thead><tr><th>Ticket</th><th>Summary</th><th>Points</th><th>Current Owner</th><th>Proposed Owner</th></tr></thead>
                  <tbody>
                    ${previewMoves
                      .map(
                        (m) => `<tr><td><span class="key-badge">${esc(m.id)}</span></td><td>${esc(m.summary)}</td><td class="mono">${m.pts}p</td><td>${esc(m.from)}</td><td><b>${esc(m.to)}</b></td></tr>`
                      )
                      .join("")}
                  </tbody>
                </table>
              </div>
              <div class="row-between">
                <label class="ei-check"><input type="checkbox" id="cap-rebal-cfm" /><span>I confirm applying these ${previewMoves.length} reassignment(s)</span></label>
                <button type="button" class="ei-btn ei-btn-primary ei-btn-sm" id="cap-rebal-run" disabled>${icon("check_circle", 14)}<span>Execute Smart Rebalance</span></button>
              </div>`
        }
      </div>

      <div class="ei-card mt-16">
        <div class="ei-card-head"><h3>${icon("alert_triangle", 17)} Active Blockers, Overdue &amp; Critical Escalations (${escalations.length})</h3></div>
        ${
          !escalations.length
            ? `<div class="small muted">Zero blockers, critical escalations, or overdue items in this scope.</div>`
            : `<div class="ei-list">
                ${escalations
                  .map(
                    (et) => `
                    <div class="ei-list-row tone-rose" data-open-ticket="${esc(et.id)}">
                      <div class="grow">
                        <div class="title">[${esc(et.id)}] ${esc(et.summary)}</div>
                        <div class="meta">
                          <span class="pill ${statusTone(et.status)}">${esc(et.status)}</span>
                          <span class="pill ${priorityTone(et.priority_str)}">${esc(et.priority_str)}</span>
                          ${renderCountdownBadge(et, false)}
                          <span>Owner: <b>${esc(et.assigned_to)}</b></span>
                          ${et.blocked_by ? `<span class="blocker-chip">Blocked by ${esc(et.blocked_by)}</span>` : ""}
                        </div>
                      </div>
                      <button type="button" class="ei-btn ei-btn-xs" data-open-ticket="${esc(et.id)}">Inspect</button>
                    </div>`
                  )
                  .join("")}
              </div>`
        }
      </div>
    `;
  } else if (iTab === "analytics") {
    const selTeam = store.ui.anTeam;
    const scoped = selTeam === "All Teams" ? tickets : tickets.filter((t) => t.team === selTeam);
    const totPts = scoped.reduce((a, t) => a + Number(t.story_points || 2), 0);
    const donePts = scoped.filter((t) => t.status === "Done").reduce((a, t) => a + Number(t.story_points || 2), 0);
    const wipPts = scoped.filter((t) => t.status === "In Progress").reduce((a, t) => a + Number(t.story_points || 2), 0);
    const blkCnt = scoped.filter((t) => t.status === "Blocked" || t.blocked_by).length;
    const vel = totPts ? Math.round((donePts / totPts) * 100) : 0;

    // Group by status & assignee
    const byStatus = cfg.statuses.map((s) => ({
      label: s,
      val: scoped.filter((t) => t.status === s).reduce((a, t) => a + Number(t.story_points || 2), 0),
    }));
    const maxSt = Math.max(1, ...byStatus.map((x) => x.val));

    const memberMap = {};
    scoped.forEach((t) => {
      const k = t.assigned_to || "Unassigned";
      memberMap[k] = (memberMap[k] || 0) + Number(t.story_points || 2);
    });
    const byMember = Object.entries(memberMap)
      .map(([label, val]) => ({ label, val }))
      .sort((a, b) => b.val - a.val);
    const maxMem = Math.max(1, ...byMember.map((x) => x.val));

    const matrixRows = (org.teams || [])
      .map((tm) => {
        const items = tickets.filter((t) => t.team === tm);
        if (!items.length) return null;
        const tot = items.reduce((a, t) => a + Number(t.story_points || 2), 0);
        const dn = items.filter((t) => t.status === "Done").reduce((a, t) => a + Number(t.story_points || 2), 0);
        const wp = items.filter((t) => t.status === "In Progress").reduce((a, t) => a + Number(t.story_points || 2), 0);
        const bk = items.filter((t) => t.status === "Blocked" || t.blocked_by).length;
        const hrs = items.reduce((a, t) => a + Number(t.logged_hours || 0), 0);
        return {
          Team: tm,
          Tickets: items.length,
          TotalPts: tot,
          DeliveredPts: dn,
          InFlightPts: wp,
          Blocked: bk,
          LoggedHrs: Number(hrs.toFixed(1)),
          Completion: `${tot ? Math.round((dn / tot) * 100) : 0}%`,
        };
      })
      .filter(Boolean);

    subHtml = `
      <div class="row-between mb-16">
        <select class="ei-select" id="an-team-sel" style="max-width:340px;">
          <option value="All Teams">All Teams</option>
          ${org.teams.map((tm) => `<option value="${esc(tm)}" ${selTeam === tm ? "selected" : ""}>${esc(tm)}</option>`).join("")}
        </select>
        <div class="row" style="gap:8px;">
          <button type="button" class="ei-btn ei-btn-sm" id="an-dl-matrix">${icon("download", 14)}<span>Download Velocity CSV</span></button>
          <button type="button" class="ei-btn ei-btn-sm" id="an-dl-issues">${icon("download", 14)}<span>Download Tickets CSV</span></button>
        </div>
      </div>

      ${renderKpiGrid([
        { label: "Scoped Tickets", value: scoped.length, sub: selTeam, tone: "tone-indigo", icon: "layers" },
        { label: "Delivered Points", value: `${donePts}/${totPts}`, sub: `${vel}% velocity`, tone: "tone-emerald", icon: "trending_up" },
        { label: "In-Flight Points", value: `${wipPts} pts`, sub: "Currently moving", tone: "tone-teal", icon: "bolt" },
        { label: "Blockers", value: blkCnt, sub: "Needs escalation", tone: blkCnt ? "tone-rose" : "tone-emerald", icon: "alert_triangle" },
      ])}

      <div class="grid-2 mt-16">
        <div class="ei-card">
          <h4 class="mb-12">Story Points by Stage</h4>
          <div class="ei-bars">
            ${byStatus
              .map(
                (r) => `
                <div class="ei-bar-row ${statusTone(r.label)}">
                  <span class="lbl">${esc(r.label)}</span>
                  <div class="ei-bar-track"><div class="ei-bar-fill" style="width:${Math.round((r.val / maxSt) * 100)}%"></div></div>
                  <span class="val">${r.val}p</span>
                </div>`
              )
              .join("")}
          </div>
        </div>

        <div class="ei-card">
          <h4 class="mb-12">Workload by Team Member (Points)</h4>
          <div class="ei-bars">
            ${byMember
              .map(
                (r) => `
                <div class="ei-bar-row tone-indigo">
                  <span class="lbl">${esc(r.label)}</span>
                  <div class="ei-bar-track"><div class="ei-bar-fill" style="width:${Math.round((r.val / maxMem) * 100)}%"></div></div>
                  <span class="val">${r.val}p</span>
                </div>`
              )
              .join("")}
          </div>
        </div>
      </div>

      <div class="ei-card mt-16">
        <h4 class="mb-12">Cross-Team Delivery Matrix</h4>
        <div class="ei-table-wrap">
          <table class="ei-table">
            <thead><tr><th>Team</th><th>Tickets</th><th>Total Pts</th><th>Delivered</th><th>In Flight</th><th>Blocked</th><th>Logged Hrs</th><th>Completion</th></tr></thead>
            <tbody>
              ${matrixRows
                .map(
                  (m) => `<tr><td><b>${esc(m.Team)}</b></td><td>${m.Tickets}</td><td class="mono">${m.TotalPts}</td><td class="mono">${m.DeliveredPts}</td><td class="mono">${m.InFlightPts}</td><td>${m.Blocked}</td><td class="mono">${m.LoggedHrs}h</td><td><b>${m.Completion}</b></td></tr>`
                )
                .join("")}
            </tbody>
          </table>
        </div>
      </div>
    `;

    setTimeout(() => {
      document.getElementById("an-dl-matrix")?.addEventListener("click", () => {
        downloadTextFile("ei_team_velocity.csv", objectsToCsv(matrixRows), "text/csv;charset=utf-8");
      });
      document.getElementById("an-dl-issues")?.addEventListener("click", () => {
        downloadTextFile("ei_scoped_tickets.csv", objectsToCsv(scoped), "text/csv;charset=utf-8");
      });
    }, 0);
  } else if (iTab === "standup") {
    const sp = store.ui.standupSprint;
    const rep = sp === "All Sprints" ? tickets : tickets.filter((t) => t.sprint === sp);
    const doneR = rep.filter((t) => t.status === "Done");
    const revR = rep.filter((t) => t.status === "In Review");
    const progR = rep.filter((t) => t.status === "In Progress");
    const blkR = rep.filter((t) => t.status === "Blocked" || t.blocked_by);
    const urgentR = rep.filter((t) => t.status !== "Done" && computeDeadlineInfo(t).diffMs <= 48 * 3600 * 1000);
    const propR = rep.filter((t) => t.status !== "Done" && t.deadline_status === "Proposed");
    const todoR = rep.filter((t) => t.status === "To Do");

    const lines = [
      `### Ei Workspace Standup & Deadline Summary — ${sp}`,
      `**Generated:** ${new Date().toISOString().slice(0, 16).replace("T", " ")}`,
      `**Delivered Velocity:** ${doneR.reduce((a, t) => a + Number(t.story_points || 2), 0)} pts across ${doneR.length} resolved tickets`,
      "",
      "#### Delivered / Done",
      ...(doneR.length ? doneR.map((t) => `- **[${t.id}]** ${t.summary} *(Owner: ${t.assigned_to} · ${t.story_points} pts)*`) : ["- *None in this scope.*"]),
      "",
      "#### In Review / UAT",
      ...(revR.length ? revR.map((t) => `- **[${t.id}]** ${t.summary} *(Owner: ${t.assigned_to} · Due: ${t.due_date})*`) : ["- *None awaiting review.*"]),
      "",
      "#### In Progress",
      ...(progR.length ? progR.map((t) => `- **[${t.id}]** ${t.summary} *(Owner: ${t.assigned_to} · Due: ${t.due_date} · ${Number(t.logged_hours || 0).toFixed(1)}h logged)*`) : ["- *None currently In Progress.*"]),
      "",
      "#### Urgent Deadlines (<48h / Overdue) & Proposed Date Changes",
      ...(urgentR.length || propR.length
        ? [
            ...urgentR.map((t) => `- **[${t.id}]** ${t.summary} — Deadline: \`${t.due_date}\` (${computeDeadlineInfo(t).compact})`),
            ...propR.map((t) => `- **[${t.id}]** Proposed deadline change \`${t.due_date} -> ${t.proposed_due_date}\` by ${t.deadline_proposed_by}: ${t.deadline_proposal_reason}`),
          ]
        : ["- *No overdue tickets or pending deadline proposals.*"]),
      "",
      "#### Blockers Needing Escalation",
      ...(blkR.length ? blkR.map((t) => `- **[${t.id}]** ${t.summary} — Blocked by: \`${t.blocked_by || "Dependency pending"}\``) : ["- *Zero active blockers.*"]),
      "",
      "#### Up Next (To Do)",
      ...(todoR.length ? todoR.slice(0, 6).map((t) => `- **[${t.id}]** ${t.summary} *(Owner: ${t.assigned_to} · Due: ${t.due_date})*`) : ["- *To Do queue is clear.*"]),
    ];
    const mdText = lines.join("\n");

    subHtml = `
      <div class="ei-card stack">
        <div class="row-between">
          <select class="ei-select" id="st-sprint-sel" style="max-width:300px;">
            <option value="All Sprints">All Sprints</option>
            ${cfg.sprints.map((s) => `<option value="${esc(s)}" ${sp === s ? "selected" : ""}>${esc(s)}</option>`).join("")}
          </select>
          <div class="row" style="gap:8px;">
            <button type="button" class="ei-btn ei-btn-primary ei-btn-sm" id="st-copy-md">${icon("copy", 14)}<span>Copy Markdown</span></button>
            <button type="button" class="ei-btn ei-btn-sm" id="st-dl-md">${icon("download", 14)}<span>Download .md</span></button>
            <button type="button" class="ei-btn ei-btn-sm" id="st-dl-csv">${icon("download", 14)}<span>Export .csv</span></button>
          </div>
        </div>
        <pre class="ei-pre">${esc(mdText)}</pre>
      </div>
    `;

    setTimeout(() => {
      document.getElementById("st-copy-md")?.addEventListener("click", () => copyText(mdText, "Copied Standup Markdown"));
      document.getElementById("st-dl-md")?.addEventListener("click", () =>
        downloadTextFile(`standup_${sp.replace(/\s+/g, "_")}.md`, mdText, "text/markdown;charset=utf-8")
      );
      document.getElementById("st-dl-csv")?.addEventListener("click", () =>
        downloadTextFile(`tickets_${sp.replace(/\s+/g, "_")}.csv`, objectsToCsv(rep), "text/csv;charset=utf-8")
      );
    }, 0);
  } else {
    subHtml = `
      <div class="stack">
        ${renderWorkflowSvg()}
        <div class="grid-2">
          <div class="ei-card">
            <h4 class="mb-12">Workflow Transition Rules</h4>
            <div class="ei-table-wrap">
              <table class="ei-table">
                <thead><tr><th>Stage</th><th>Allowed Transitions</th><th>Gate Requirement</th></tr></thead>
                <tbody>
                  <tr><td><b>Backlog</b></td><td>To Do, Blocked</td><td>Triaged with story points &amp; target deadline</td></tr>
                  <tr><td><b>To Do</b></td><td>In Progress, Blocked</td><td>Assigned owner accepts or proposes realistic deadline</td></tr>
                  <tr><td><b>In Progress</b></td><td>In Review, Blocked, Done</td><td>Active work &amp; checklist progress logged</td></tr>
                  <tr><td><b>In Review</b></td><td>Done, In Progress</td><td>Stakeholder UAT / QA sign-off</td></tr>
                  <tr><td><b>Blocked</b></td><td>In Progress, To Do</td><td>Blocker key or dependency reason noted</td></tr>
                  <tr><td><b>Done</b></td><td>To Do (Reopen)</td><td>Resolution recorded (Completed / Fixed)</td></tr>
                </tbody>
              </table>
            </div>
          </div>
          <div class="ei-card">
            <h4 class="mb-12">Priority SLA Targets &amp; Auto-Suggested Deadlines</h4>
            <div class="ei-table-wrap">
              <table class="ei-table">
                <thead><tr><th>Priority</th><th>First Response</th><th>Target Resolution Deadline</th></tr></thead>
                <tbody>
                  ${Object.entries(cfg.priorities)
                    .map(([k, v]) => `<tr><td><b>P${v.level} — ${esc(k)}</b></td><td>${esc(v.sla_response)}</td><td><b>${esc(v.sla_resolve)}</b></td></tr>`)
                    .join("")}
                </tbody>
              </table>
            </div>
          </div>
        </div>
        ${renderStoryPointGuide(true)}
      </div>
    `;
  }

  viewport.innerHTML = `
    ${renderPageHead({
      iconName: "chart_bar",
      tone: "tone-teal",
      title: "Team Capacity, Velocity & Standup",
      subtitle: "Balance team workloads, analyze cross-team delivery velocity, export daily standups, and review SLA rules.",
    })}

    ${renderSectionHelp("insights")}

    <div class="ei-tabs">
      <button type="button" class="ei-tab ${iTab === "capacity" ? "active" : ""}" data-in-tab="capacity">${icon("users", 15)}<span>Team Capacity &amp; Rebalancer</span></button>
      <button type="button" class="ei-tab ${iTab === "analytics" ? "active" : ""}" data-in-tab="analytics">${icon("chart_bar", 15)}<span>Velocity Analytics</span></button>
      <button type="button" class="ei-tab ${iTab === "standup" ? "active" : ""}" data-in-tab="standup">${icon("file_text", 15)}<span>Standup Generator</span></button>
      <button type="button" class="ei-tab ${iTab === "workflow" ? "active" : ""}" data-in-tab="workflow">${icon("sitemap", 15)}<span>Workflow &amp; SLAs</span></button>
    </div>

    ${subHtml}
  `;

  viewport.querySelectorAll("[data-in-tab]").forEach((b) =>
    b.addEventListener("click", () => {
      store.ui.insightsTab = b.getAttribute("data-in-tab");
      renderInsightsView(viewport);
    })
  );
  document.getElementById("cap-dept")?.addEventListener("change", (e) => {
    store.ui.capDept = e.target.value;
    renderInsightsView(viewport);
  });
  document.getElementById("cap-team")?.addEventListener("change", (e) => {
    store.ui.capTeam = e.target.value;
    renderInsightsView(viewport);
  });
  document.getElementById("an-team-sel")?.addEventListener("change", (e) => {
    store.ui.anTeam = e.target.value;
    renderInsightsView(viewport);
  });
  document.getElementById("st-sprint-sel")?.addEventListener("change", (e) => {
    store.ui.standupSprint = e.target.value;
    renderInsightsView(viewport);
  });
  document.getElementById("cap-rebal-cfm")?.addEventListener("change", (e) => {
    const btn = document.getElementById("cap-rebal-run");
    if (btn) btn.disabled = !e.target.checked;
  });
  document.getElementById("cap-rebal-run")?.addEventListener("click", async (e) => {
    e.currentTarget.disabled = true;
    try {
      const res = await api("/api/capacity/rebalance", {
        method: "POST",
        body: { department: store.ui.capDept, team: store.ui.capTeam, execute: true },
      });
      syncStoreTickets(res);
      toast(`Rebalanced ${(res.moves || []).length} ticket(s) across team`);
      store.callbacks.renderAll();
    } catch (err) {
      toast(err.message, "error");
    }
  });
  viewport.querySelectorAll("[data-open-ticket]").forEach((el) =>
    el.addEventListener("click", () => openTicketDrawer(el.getAttribute("data-open-ticket")))
  );
}

// ============================================================
// 7. MY WORKSPACE (ASSIGNED, MY REQUESTS, HANDOVER & PROFILE)
// ============================================================
export function renderMyWorkspaceView(viewport) {
  if (!store.user) {
    viewport.innerHTML = renderInlineLoginCard("My Workspace");
    bindInlineLogin(viewport);
    return;
  }

  const u = store.user;
  const tickets = store.data?.tickets || [];
  const users = store.data?.users || [];
  const myAssigned = tickets.filter((t) => t.assigned_to === u.name);
  const myActive = myAssigned.filter((t) => t.status !== "Done");
  const myDone = myAssigned.filter((t) => t.status === "Done");
  const mySubmitted = tickets.filter(
    (t) =>
      (u.email && String(t.email || "").toLowerCase() === u.email.toLowerCase()) ||
      String(t.name || "").toLowerCase() === u.name.toLowerCase()
  );
  const myPts = myActive.reduce((a, t) => a + Number(t.story_points || 2), 0);
  const myHrs = myAssigned.reduce((a, t) => a + Number(t.logged_hours || 0), 0);
  const subProposals = mySubmitted.filter((t) => t.status !== "Done" && t.deadline_status === "Proposed");
  const wsTab = store.ui.wsTab || "assigned";

  let tabBody = "";
  if (wsTab === "assigned") {
    let scoped = searchTicketsClient(myAssigned, store.ui.wsSearch);
    if (store.ui.wsHideDone) scoped = scoped.filter((t) => t.status !== "Done");
    const stages = store.data.config.statuses.filter((s) => !(store.ui.wsHideDone && s === "Done") && (["To Do", "In Progress", "In Review", "Done"].includes(s) || scoped.some((t) => t.status === s)));

    tabBody = `
      <div class="row-between mb-16">
        <div class="ei-search grow" style="max-width:440px;">
          ${icon("search", 15)}
          <input type="text" class="ei-input" id="ws-search" value="${esc(store.ui.wsSearch)}" placeholder="Filter my assigned tasks by ID, title, priority..." />
        </div>
        <label class="ei-check"><input type="checkbox" id="ws-hide-done" ${store.ui.wsHideDone ? "checked" : ""} /><span>Hide Completed</span></label>
      </div>
      ${
        !scoped.length
          ? `<div class="ei-empty">No assigned tasks match. Pick up items from the Work Board or Backlog.</div>`
          : `<div class="kb-board" style="grid-template-columns: repeat(${Math.max(1, stages.length)}, minmax(240px, 1fr)); overflow-x:auto;">
              ${stages
                .map((stg) => {
                  const items = scoped.filter((t) => t.status === stg);
                  return `
                    <div class="kb-col ${statusTone(stg)}">
                      <div class="kb-col-head">
                        <span class="kb-col-title">${icon(statusIcon(stg), 14)}<span>${esc(stg)}</span></span>
                        <span class="kb-col-count">${items.length}</span>
                      </div>
                      <div class="kb-col-body">
                        ${items.length ? items.map((t) => renderTicketCardHtml(t, { draggable: false })).join("") : `<div class="kb-empty">None</div>`}
                      </div>
                    </div>`;
                })
                .join("")}
            </div>`
      }
    `;
  } else if (wsTab === "submitted") {
    tabBody = `
      ${
        !mySubmitted.length
          ? `<div class="ei-empty">You haven't submitted any requests yet.</div>`
          : `<div class="ei-list">
              ${[...mySubmitted]
                .sort((a, b) => String(b.timestamp || "").localeCompare(String(a.timestamp || "")))
                .map(
                  (t) => `
                  <div class="ei-list-row ${t.deadline_status === "Proposed" ? "tone-violet" : statusTone(t.status)}" data-open-ticket="${esc(t.id)}">
                    <div class="grow">
                      <div class="title">[${esc(t.id)}] ${esc(t.summary)}</div>
                      <div class="meta">
                        <span class="pill ${statusTone(t.status)}">${esc(t.status)}</span>
                        <span class="pill ${priorityTone(t.priority_str)}">${esc(t.priority_str)}</span>
                        ${renderCountdownBadge(t, false)}
                        ${renderDeadlineStatusPill(t)}
                        <span>Owner: <b>${esc(t.assigned_to)}</b> · ${esc(t.team)}</span>
                      </div>
                      ${
                        t.deadline_status === "Proposed"
                          ? `<div class="small mt-8" style="color:var(--violet);"><b>New Deadline Proposed:</b> ${esc(t.due_date)} → <b>${esc(t.proposed_due_date)}</b> (${esc(t.deadline_proposal_reason)})</div>`
                          : ""
                      }
                    </div>
                    ${
                      t.deadline_status === "Proposed"
                        ? `<button type="button" class="ei-btn ei-btn-xs ei-btn-primary" data-ws-approve-dl="${esc(t.id)}">${icon("check", 12)}<span>Accept ${esc(t.proposed_due_date)}</span></button>`
                        : ""
                    }
                    <button type="button" class="ei-btn ei-btn-xs" data-open-ticket="${esc(t.id)}">Open</button>
                  </div>`
                )
                .join("")}
            </div>`
      }
    `;
  } else if (wsTab === "checklists") {
    const admin = isAdminUser();
    const activeUsers = users.filter((x) => x.status !== "Inactive").map((x) => x.name);
    const cat = store.data?.issue_checklists || { global_defaults: {}, global_descriptions: {}, by_assignee: {} };
    const builtInTypes = Object.keys(store.data?.config?.issue_types || {});

    if (!store.ui.wsChecklistTarget || (!admin && store.ui.wsChecklistTarget !== u.name)) {
      store.ui.wsChecklistTarget = u.name;
    }
    const targetAssignee = admin ? store.ui.wsChecklistTarget : u.name;
    const isGlobalTarget = targetAssignee === "__DEFAULT__";
    const targetLabel = isGlobalTarget ? "Workspace Defaults (Unassigned / Fallback)" : targetAssignee;

    const configuredList = isGlobalTarget
      ? Object.entries(cat.global_defaults || {}).map(([name, items]) => ({
          id: (cat.rules || []).find((r) => r.assignee === "__DEFAULT__" && r.issue_type === name)?.id || "",
          issue_type: name,
          description: cat.global_descriptions?.[name] || "",
          checklist: items || [],
          is_custom: !builtInTypes.includes(name),
        }))
      : cat.by_assignee?.[targetAssignee] || [];

    const draftItems = Array.isArray(store.ui.wsChecklistDraftItems) ? store.ui.wsChecklistDraftItems : [];

    tabBody = `
      <div class="stack">
        ${
          admin
            ? `<div class="ei-card tight row-between" style="gap:12px;">
                <div>
                  <strong>Managing Issue Types &amp; Checklists For</strong>
                  <div class="small muted">As Admin you can configure Issue Types &amp; Checklists for yourself, any assignee, or Workspace Defaults.</div>
                </div>
                <select class="ei-select" id="ws-chk-target-sel" style="width:280px;">
                  <option value="${esc(u.name)}" ${targetAssignee === u.name ? "selected" : ""}>My Profile (${esc(u.name)})</option>
                  <option value="__DEFAULT__" ${isGlobalTarget ? "selected" : ""}>Workspace Defaults (Standard Fallback)</option>
                  ${activeUsers
                    .filter((nm) => nm !== u.name)
                    .map((nm) => `<option value="${esc(nm)}" ${targetAssignee === nm ? "selected" : ""}>${esc(nm)}</option>`)
                    .join("")}
                </select>
              </div>`
            : ""
        }

        <div class="grid-2" style="align-items:start;">
          <!-- Left: Add / Edit Issue Type & Checklist -->
          <div class="ei-card stack">
            <div>
              <h3>${icon("plus", 17)} ${store.ui.wsChecklistEditType ? `Edit "${esc(store.ui.wsChecklistEditType)}"` : "Add Issue Type & Checklist"}</h3>
              <div class="ei-card-sub">
                When someone selects <b>${esc(targetLabel)}</b> as Assignee on a new ticket, these Issue Types and their checklist appear automatically.
              </div>
            </div>

            <div class="ei-field">
              <label class="ei-label">Quick-Pick a Standard Issue Type (or type a brand-new one below)</label>
              <div class="ei-chips">
                ${builtInTypes
                  .map(
                    (bt) =>
                      `<button type="button" class="ei-chip-btn ${store.ui.wsChecklistEditType === bt ? "active" : ""}" data-ws-pick-std="${esc(bt)}">${esc(bt)}</button>`
                  )
                  .join("")}
              </div>
            </div>

            <form id="ws-chk-save-form" class="stack">
              <div class="ei-field">
                <label class="ei-label">Issue Type Name <span class="req">*</span></label>
                <input
                  type="text"
                  class="ei-input"
                  id="ws-chk-type-in"
                  value="${esc(store.ui.wsChecklistEditType || "")}"
                  placeholder="e.g. Dashboard Metric Change, Webinar Setup, Bug, SQL Extraction..."
                  required
                />
              </div>

              <div class="ei-field">
                <label class="ei-label">Short Guidance for Requesters (Optional)</label>
                <input
                  type="text"
                  class="ei-input"
                  id="ws-chk-desc-in"
                  value="${esc(store.ui.wsChecklistEditDesc || "")}"
                  placeholder="e.g. Attach SQL table name or Figma link before submitting"
                />
              </div>

              <div class="ei-field">
                <label class="ei-label">Required Checklist Items (${draftItems.length}) <span class="req">*</span></label>
                <div class="stack-sm mb-8" id="ws-chk-draft-list">
                  ${
                    draftItems.length
                      ? draftItems
                          .map(
                            (it, idx) => `
                            <div class="ei-chk-builder-row">
                              <span class="step-num" style="width:20px; height:20px; font-size:0.72rem;">${idx + 1}</span>
                              <span class="grow small">${esc(it)}</span>
                              <button type="button" class="ei-icon-btn sm" data-ws-draft-up="${idx}" title="Move Up" ${idx === 0 ? "disabled" : ""}>${icon("chevron_up", 12)}</button>
                              <button type="button" class="ei-icon-btn sm" data-ws-draft-down="${idx}" title="Move Down" ${idx === draftItems.length - 1 ? "disabled" : ""}>${icon("chevron_down", 12)}</button>
                              <button type="button" class="ei-icon-btn sm" data-ws-draft-del="${idx}" title="Remove">${icon("close", 12)}</button>
                            </div>`
                          )
                          .join("")
                      : `<div class="ei-soft small muted">Add checklist items below — each item becomes a subtask on every ticket of this type.</div>`
                  }
                </div>
                <div class="row" style="gap:8px;">
                  <input type="text" class="ei-input grow" id="ws-chk-new-item" placeholder="Type a checklist step and press Enter..." />
                  <button type="button" class="ei-btn ei-btn-sm" id="ws-chk-add-item">${icon("plus", 13)}<span>Add Step</span></button>
                </div>
              </div>

              <div class="row-between">
                <button type="button" class="ei-btn ei-btn-sm" id="ws-chk-reset-btn">Clear / New</button>
                <button type="submit" class="ei-btn ei-btn-primary">${icon("check_circle", 15)}<span>Save Issue Type &amp; Checklist</span></button>
              </div>
            </form>
          </div>

          <!-- Right: Configured Issue Types for this Assignee -->
          <div class="stack">
            <div class="ei-card stack">
              <div class="row-between">
                <div>
                  <h3>${icon("clipboard_check", 17)} Configured for ${esc(targetLabel)} (${configuredList.length})</h3>
                  <div class="ei-card-sub">Shown first whenever this assignee is selected on a new ticket</div>
                </div>
              </div>
              ${
                !configuredList.length
                  ? `<div class="ei-empty" style="padding:26px;">
                      <div>No custom Issue Types configured yet for <b>${esc(targetLabel)}</b>.</div>
                      <div class="small muted mt-8">Add your own Issue Type on the left — or pick a standard type like <b>Story</b> or <b>Bug</b> to customize its checklist.</div>
                    </div>`
                  : `<div class="stack-sm">
                      ${configuredList
                        .map(
                          (item) => `
                          <div class="ei-soft stack-sm">
                            <div class="row-between">
                              <div class="row" style="gap:8px;">
                                <strong>${esc(item.issue_type)}</strong>
                                <span class="pill ${item.is_custom ? "tone-violet" : "tone-teal"}">${item.is_custom ? "Custom Type" : "Customized Standard"}</span>
                                <span class="small muted">${item.checklist.length} step${item.checklist.length === 1 ? "" : "s"}</span>
                              </div>
                              <div class="row" style="gap:6px;">
                                <button type="button" class="ei-btn ei-btn-xs" data-ws-edit-rule="${esc(item.issue_type)}">${icon("edit", 12)}<span>Edit</span></button>
                                ${
                                  item.id
                                    ? `<button type="button" class="ei-btn ei-btn-xs ei-btn-danger" data-ws-del-rule="${esc(item.id)}" title="Delete">${icon("trash", 12)}</button>`
                                    : ""
                                }
                              </div>
                            </div>
                            ${item.description ? `<div class="small muted">${esc(item.description)}</div>` : ""}
                            <ol style="margin:2px 0 0 18px; padding:0; font-size:0.82rem; color:var(--ink-2); display:flex; flex-direction:column; gap:3px;">
                              ${item.checklist.map((step) => `<li>${esc(step)}</li>`).join("")}
                            </ol>
                          </div>`
                        )
                        .join("")}
                    </div>`
              }
            </div>

            ${
              !isGlobalTarget
                ? `<details class="ei-details">
                    <summary>${icon("layers", 15)}<span>Standard Workspace Defaults (Fallback Checklists)</span><span class="chev">${icon("chevron_down", 15)}</span></summary>
                    <div class="body stack-sm mt-8">
                      ${builtInTypes
                        .map((bt) => {
                          const defItems = cat.global_defaults?.[bt] || [];
                          return `
                            <div class="ei-soft row-between" style="gap:10px;">
                              <div>
                                <b>${esc(bt)}</b>
                                <div class="small muted">${defItems.length ? esc(defItems.join(" · ")) : "No default steps"}</div>
                              </div>
                              <button type="button" class="ei-btn ei-btn-xs" data-ws-pick-std="${esc(bt)}">Customize</button>
                            </div>`;
                        })
                        .join("")}
                    </div>
                  </details>`
                : ""
            }
          </div>
        </div>
      </div>
    `;
  } else {
    const colleagues = users.filter((x) => x.name !== u.name && x.status !== "Inactive").map((x) => x.name);
    tabBody = `
      <div class="grid-2">
        <div class="ei-card stack">
          <div>
            <h3>${icon("swap", 17)} Reassign &amp; Handover Task</h3>
            <div class="ei-card-sub">Transfer an active ticket to a colleague with handover notes &amp; email alerts</div>
          </div>
          ${
            !myActive.length
              ? `<div class="ei-empty">You have no active tasks to hand over.</div>`
              : `<form id="ws-handover-form" class="stack">
                  <div class="ei-field">
                    <label class="ei-label">Select Active Task</label>
                    <select class="ei-select" id="ho-ticket">
                      ${myActive.map((t) => `<option value="${esc(t.id)}">[${esc(t.id)}] ${esc(t.summary.slice(0, 56))}</option>`).join("")}
                    </select>
                  </div>
                  <div class="ei-field">
                    <label class="ei-label">Hand Off To <span class="req">*</span></label>
                    <select class="ei-select" id="ho-target">
                      ${colleagues.map((c) => `<option value="${esc(c)}">${esc(c)}</option>`).join("")}
                    </select>
                  </div>
                  <div class="ei-field">
                    <label class="ei-label">Handover Context &amp; Next Step <span class="req">*</span></label>
                    <textarea class="ei-textarea" id="ho-reason" placeholder="Share current progress, deadline status, and immediate next step..." required></textarea>
                  </div>
                  <div class="ei-field">
                    <label class="ei-label">Additional CC (optional)</label>
                    <input type="text" class="ei-input" id="ho-cc" placeholder="manager@ei.study" />
                  </div>
                  <div class="row" style="gap:14px;">
                    <label class="ei-check"><input type="checkbox" id="ho-nnew" checked /><span>Email Colleague</span></label>
                    <label class="ei-check"><input type="checkbox" id="ho-nreq" checked /><span>Email Reporter</span></label>
                    <label class="ei-check"><input type="checkbox" id="ho-nadm" /><span>Email Admin</span></label>
                  </div>
                  <button type="submit" class="ei-btn ei-btn-primary">${icon("swap", 15)}<span>Confirm &amp; Send Handover</span></button>
                </form>`
          }
        </div>

        <div class="ei-card stack">
          <div>
            <h3>${icon("mail", 17)} Profile &amp; Zoho Work Email Setup</h3>
            <div class="ei-card-sub">Link your Zoho Mail App Password so ticket updates send directly from your own inbox</div>
          </div>
          <form id="ws-profile-form" class="stack">
            <div class="ei-field">
              <label class="ei-label">Full Name &amp; Role</label>
              <input type="text" class="ei-input" value="${esc(u.name)} · ${esc(u.role)} (${esc(u.team || "")})" disabled />
            </div>
            <div class="ei-field">
              <label class="ei-label">Corporate Work Email <span class="req">*</span></label>
              <input type="email" class="ei-input" id="pf-email" value="${esc(u.email || "")}" required />
            </div>
            <div class="ei-field">
              <label class="ei-label">Workspace Login Password <span class="req">*</span></label>
              <input type="password" class="ei-input" id="pf-pwd" value="${esc(u.portal_password || "user123")}" required />
            </div>
            <div class="ei-field">
              <label class="ei-label">Zoho Mail App Password (Optional)</label>
              <input type="password" class="ei-input" id="pf-epwd" value="${esc(u.email_password || "")}" placeholder="Enter Zoho App Password" />
            </div>
            <div class="row" style="gap:10px;">
              <button type="submit" class="ei-btn ei-btn-primary grow" style="justify-content:center;">${icon("check", 15)}<span>Save Profile</span></button>
              <button type="button" class="ei-btn grow" style="justify-content:center;" id="pf-test-smtp">${icon("mail", 15)}<span>Send Test Email</span></button>
            </div>
          </form>
        </div>
      </div>
    `;
  }

  viewport.innerHTML = `
    ${renderPageHead({
      iconName: "user",
      tone: "tone-teal",
      title: `My Workspace · ${u.name}`,
      subtitle: `${u.role} · ${u.department || "General"} · ${u.team || ""}`,
      stats: [[u.has_email_linked ? "Linked" : "Shared", "Email"]],
    })}

    ${renderSectionHelp("workspace")}

    ${renderKpiGrid([
      { label: "Assigned Active", value: myActive.length, sub: `${myPts} active story pts`, tone: "tone-indigo", icon: "bolt" },
      { label: "Completed by Me", value: myDone.length, sub: "Resolved & verified", tone: "tone-emerald", icon: "check_circle" },
      { label: "Submitted by Me", value: mySubmitted.length, sub: subProposals.length ? `${subProposals.length} deadline proposal(s)` : "Requests you reported", tone: subProposals.length ? "tone-violet" : "tone-teal", icon: "send" },
      { label: "Hours Logged", value: `${myHrs.toFixed(1)}h`, sub: "Total tracked time", tone: "tone-orange", icon: "clock" },
    ])}

    <div class="ei-tabs mt-16">
      <button type="button" class="ei-tab ${wsTab === "assigned" ? "active" : ""}" data-ws-tab="assigned">${icon("kanban", 15)}<span>My Assigned Tasks</span><span class="count">${myActive.length}</span></button>
      <button type="button" class="ei-tab ${wsTab === "submitted" ? "active" : ""}" data-ws-tab="submitted">${icon("inbox", 15)}<span>My Requests</span><span class="count ${subProposals.length ? "alert" : ""}">${mySubmitted.length}</span></button>
      <button type="button" class="ei-tab ${wsTab === "checklists" ? "active" : ""}" data-ws-tab="checklists">${icon("clipboard_check", 15)}<span>My Issue Types &amp; Checklists</span><span class="count">${(store.data?.issue_checklists?.by_assignee?.[u.name] || []).length}</span></button>
      <button type="button" class="ei-tab ${wsTab === "handover" ? "active" : ""}" data-ws-tab="handover">${icon("sliders", 15)}<span>Handover &amp; Profile</span></button>
    </div>

    ${tabBody}
  `;

  viewport.querySelectorAll("[data-ws-tab]").forEach((b) =>
    b.addEventListener("click", () => {
      store.ui.wsTab = b.getAttribute("data-ws-tab");
      renderMyWorkspaceView(viewport);
    })
  );
  document.getElementById("ws-search")?.addEventListener("input", (e) => {
    const pos = e.target.selectionStart;
    store.ui.wsSearch = e.target.value;
    renderMyWorkspaceView(viewport);
    const next = document.getElementById("ws-search");
    if (next) {
      next.focus();
      next.setSelectionRange(pos, pos);
    }
  });
  document.getElementById("ws-hide-done")?.addEventListener("change", (e) => {
    store.ui.wsHideDone = e.target.checked;
    renderMyWorkspaceView(viewport);
  });

  viewport.querySelectorAll("[data-ws-approve-dl]").forEach((btn) =>
    btn.addEventListener("click", async (e) => {
      e.stopPropagation();
      const tid = btn.getAttribute("data-ws-approve-dl");
      const res = await api(`/api/tickets/${encodeURIComponent(tid)}/deadline`, {
        method: "POST",
        body: { action: "approve_proposal", notify_email: true },
      });
      syncStoreTickets(res);
      toast(`Accepted proposed deadline (${res.ticket.due_date}) on ${tid}`);
      store.callbacks.renderAll();
    })
  );

  document.getElementById("ws-handover-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const tid = document.getElementById("ho-ticket").value;
    try {
      const res = await api(`/api/tickets/${encodeURIComponent(tid)}/handover`, {
        method: "POST",
        body: {
          target_user: document.getElementById("ho-target").value,
          reason: document.getElementById("ho-reason").value.trim(),
          cc_emails: document.getElementById("ho-cc").value.trim(),
          notify_assignee: document.getElementById("ho-nnew").checked,
          notify_reporter: document.getElementById("ho-nreq").checked,
          notify_admin: document.getElementById("ho-nadm").checked,
        },
      });
      syncStoreTickets(res);
      store.receipt = {
        title: `Handover Confirmed (${tid})`,
        ticket_id: tid,
        subtitle: `Reassigned to ${res.ticket.assigned_to}`,
        delivery_report: res.delivery_report || [],
        timestamp: new Date().toISOString().slice(0, 16).replace("T", " "),
      };
      toast(`Handed over ${tid} to ${res.ticket.assigned_to}`);
      store.callbacks.renderAll();
    } catch (err) {
      toast(err.message, "error");
    }
  });

  document.getElementById("ws-profile-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const res = await api("/api/users/me/profile", {
        method: "PUT",
        body: {
          email: document.getElementById("pf-email").value.trim(),
          portal_password: document.getElementById("pf-pwd").value,
          email_password: document.getElementById("pf-epwd").value,
        },
      });
      persistUser(res.user);
      store.data.users = res.users;
      toast("Profile & email settings saved");
      store.callbacks.renderAll();
    } catch (err) {
      toast(err.message, "error");
    }
  });

  document.getElementById("pf-test-smtp")?.addEventListener("click", async (e) => {
    e.currentTarget.disabled = true;
    try {
      const res = await api("/api/users/me/test-email", {
        method: "POST",
        body: {
          email: document.getElementById("pf-email").value.trim(),
          email_password: document.getElementById("pf-epwd").value,
        },
      });
      toast(res.message || "Test email sent!");
    } catch (err) {
      toast(err.message, "error");
    } finally {
      e.currentTarget.disabled = false;
    }
  });

  // --- MY ISSUE TYPES & CHECKLISTS BUILDER EVENTS ---
  if (wsTab === "checklists") {
    const cat = store.data?.issue_checklists || { global_defaults: {}, global_descriptions: {}, by_assignee: {} };
    const targetAssignee = isAdminUser() ? store.ui.wsChecklistTarget || u.name : u.name;

    const syncTypeDescInputs = () => {
      const tIn = document.getElementById("ws-chk-type-in");
      const dIn = document.getElementById("ws-chk-desc-in");
      if (tIn) store.ui.wsChecklistEditType = tIn.value;
      if (dIn) store.ui.wsChecklistEditDesc = dIn.value;
    };

    document.getElementById("ws-chk-target-sel")?.addEventListener("change", (e) => {
      store.ui.wsChecklistTarget = e.target.value;
      store.ui.wsChecklistEditType = "";
      store.ui.wsChecklistEditDesc = "";
      store.ui.wsChecklistDraftItems = [];
      renderMyWorkspaceView(viewport);
    });

    const loadIssueTypeIntoEditor = (typeName) => {
      const existing =
        targetAssignee === "__DEFAULT__"
          ? {
              issue_type: typeName,
              description: cat.global_descriptions?.[typeName] || "",
              checklist: [...(cat.global_defaults?.[typeName] || [])],
            }
          : (cat.by_assignee?.[targetAssignee] || []).find((x) => x.issue_type.toLowerCase() === typeName.toLowerCase()) || {
              issue_type: typeName,
              description: cat.global_descriptions?.[typeName] || "",
              checklist: [...(cat.global_defaults?.[typeName] || [])],
            };
      store.ui.wsChecklistEditType = existing.issue_type;
      store.ui.wsChecklistEditDesc = existing.description || "";
      store.ui.wsChecklistDraftItems = [...(existing.checklist || [])];
      renderMyWorkspaceView(viewport);
    };

    viewport.querySelectorAll("[data-ws-pick-std]").forEach((b) =>
      b.addEventListener("click", () => loadIssueTypeIntoEditor(b.getAttribute("data-ws-pick-std")))
    );
    viewport.querySelectorAll("[data-ws-edit-rule]").forEach((b) =>
      b.addEventListener("click", () => loadIssueTypeIntoEditor(b.getAttribute("data-ws-edit-rule")))
    );

    const addDraftStep = () => {
      syncTypeDescInputs();
      const inp = document.getElementById("ws-chk-new-item");
      const raw = inp?.value || "";
      const parts = raw
        .split(/\r?\n/)
        .map((x) => x.trim())
        .filter(Boolean);
      if (!parts.length) return;
      if (!Array.isArray(store.ui.wsChecklistDraftItems)) store.ui.wsChecklistDraftItems = [];
      store.ui.wsChecklistDraftItems.push(...parts);
      renderMyWorkspaceView(viewport);
      document.getElementById("ws-chk-new-item")?.focus();
    };
    document.getElementById("ws-chk-add-item")?.addEventListener("click", addDraftStep);
    document.getElementById("ws-chk-new-item")?.addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        addDraftStep();
      }
    });

    viewport.querySelectorAll("[data-ws-draft-del]").forEach((b) =>
      b.addEventListener("click", () => {
        syncTypeDescInputs();
        store.ui.wsChecklistDraftItems.splice(Number(b.getAttribute("data-ws-draft-del")), 1);
        renderMyWorkspaceView(viewport);
      })
    );
    viewport.querySelectorAll("[data-ws-draft-up]").forEach((b) =>
      b.addEventListener("click", () => {
        syncTypeDescInputs();
        const i = Number(b.getAttribute("data-ws-draft-up"));
        if (i > 0) {
          const arr = store.ui.wsChecklistDraftItems;
          [arr[i - 1], arr[i]] = [arr[i], arr[i - 1]];
          renderMyWorkspaceView(viewport);
        }
      })
    );
    viewport.querySelectorAll("[data-ws-draft-down]").forEach((b) =>
      b.addEventListener("click", () => {
        syncTypeDescInputs();
        const i = Number(b.getAttribute("data-ws-draft-down"));
        const arr = store.ui.wsChecklistDraftItems;
        if (i < arr.length - 1) {
          [arr[i], arr[i + 1]] = [arr[i + 1], arr[i]];
          renderMyWorkspaceView(viewport);
        }
      })
    );

    document.getElementById("ws-chk-reset-btn")?.addEventListener("click", () => {
      store.ui.wsChecklistEditType = "";
      store.ui.wsChecklistEditDesc = "";
      store.ui.wsChecklistDraftItems = [];
      renderMyWorkspaceView(viewport);
    });

    document.getElementById("ws-chk-save-form")?.addEventListener("submit", async (e) => {
      e.preventDefault();
      const issue_type = document.getElementById("ws-chk-type-in")?.value?.trim() || "";
      const description = document.getElementById("ws-chk-desc-in")?.value?.trim() || "";
      const pendingStep = document.getElementById("ws-chk-new-item")?.value?.trim() || "";
      const checklist = [...(store.ui.wsChecklistDraftItems || [])];
      if (pendingStep) checklist.push(pendingStep);

      if (!issue_type) {
        toast("Please enter an Issue Type name.", "error");
        return;
      }
      if (!checklist.length) {
        toast("Please add at least one checklist item.", "error");
        document.getElementById("ws-chk-new-item")?.focus();
        return;
      }

      try {
        const res = await api("/api/issue-checklists", {
          method: "POST",
          body: { assignee: targetAssignee, issue_type, description, checklist },
        });
        if (store.data && res.issue_checklists) store.data.issue_checklists = res.issue_checklists;
        store.ui.wsChecklistEditType = "";
        store.ui.wsChecklistEditDesc = "";
        store.ui.wsChecklistDraftItems = [];
        toast(`Saved "${issue_type}" (${checklist.length} checklist items)`);
        renderMyWorkspaceView(viewport);
      } catch (err) {
        toast(err.message, "error");
      }
    });

    viewport.querySelectorAll("[data-ws-del-rule]").forEach((b) =>
      b.addEventListener("click", async () => {
        const rid = b.getAttribute("data-ws-del-rule");
        try {
          const res = await api(`/api/issue-checklists/${encodeURIComponent(rid)}`, { method: "DELETE" });
          if (store.data && res.issue_checklists) store.data.issue_checklists = res.issue_checklists;
          toast("Deleted Issue Type checklist");
          renderMyWorkspaceView(viewport);
        } catch (err) {
          toast(err.message, "error");
        }
      })
    );
  }

  bindTicketCardDelegation(viewport);
  viewport.querySelectorAll("[data-open-ticket]").forEach((el) =>
    el.addEventListener("click", () => openTicketDrawer(el.getAttribute("data-open-ticket")))
  );
}

// ============================================================
// 8. ADMIN CONSOLE
// ============================================================
export function renderAdminView(viewport) {
  if (!store.user) {
    viewport.innerHTML = renderInlineLoginCard("Admin Console");
    bindInlineLogin(viewport);
    return;
  }
  if (!isAdminUser()) {
    viewport.innerHTML = `
      ${renderPageHead({ iconName: "lock", tone: "tone-rose", title: "Admin Console", subtitle: "Restricted governance area." })}
      <div class="ei-banner tone-rose">
        ${icon("lock", 18)}
        <div class="grow">
          <div class="t">Administrator privileges required</div>
          <div class="s">You are signed in as <b>${esc(store.user.name)}</b> (${esc(store.user.role)}).</div>
        </div>
        <button type="button" class="ei-btn ei-btn-sm" id="adm-switch-acc">Switch Account</button>
      </div>
    `;
    document.getElementById("adm-switch-acc")?.addEventListener("click", () => openLoginModal("Admin Console"));
    return;
  }

  const tickets = store.data?.tickets || [];
  const users = store.data?.users || [];
  const dir = store.data?.directory || [];
  const org = store.data?.org || { departments: [], dept_teams_map: {}, teams: [] };
  const cfg = store.data.config;
  const activeUsers = users.filter((u) => u.status !== "Inactive").map((u) => u.name);
  const aTab = store.ui.adminTab || "triage";

  let subHtml = "";

  if (aTab === "triage") {
    let matched = searchTicketsClient(tickets, store.ui.adminSearch);
    const sc = store.ui.adminScope;
    if (sc === "Active Only") matched = matched.filter((t) => t.status !== "Done");
    else if (sc === "Completed (Done)") matched = matched.filter((t) => t.status === "Done");
    else if (sc === "Deadline Proposals") matched = matched.filter((t) => t.status !== "Done" && t.deadline_status === "Proposed");
    else if (sc === "Overdue") matched = matched.filter((t) => computeDeadlineInfo(t).bucket === "overdue");

    const pool = matched.length ? matched : tickets;
    if (pool.length && (!store.ui.adminSelectedId || !pool.some((t) => t.id === store.ui.adminSelectedId))) {
      store.ui.adminSelectedId = pool[0].id;
    }
    const currT = tickets.find((t) => t.id === store.ui.adminSelectedId) || pool[0] || null;

    subHtml = `
      <div class="row mb-12" style="gap:10px;">
        <div class="ei-search grow">
          ${icon("search", 15)}
          <input type="text" class="ei-input" id="adm-search" value="${esc(store.ui.adminSearch)}" placeholder="Search by Ticket ID (EI-1001), summary, reporter, assignee..." />
        </div>
        <select class="ei-select" id="adm-scope" style="width:230px;">
          ${["All Issues", "Active Only", "Deadline Proposals", "Overdue", "Completed (Done)"]
            .map((s) => `<option value="${esc(s)}" ${sc === s ? "selected" : ""}>${esc(s)}</option>`)
            .join("")}
        </select>
      </div>

      <div class="ei-table-wrap mb-16" style="max-height:300px; overflow-y:auto;">
        <table class="ei-table">
          <thead><tr><th>ID</th><th>Summary</th><th>Priority</th><th>Stage</th><th>Deadline &amp; Timer</th><th>Date State</th><th>Owner</th><th>Inspect</th></tr></thead>
          <tbody>
            ${matched
              .map(
                (t) => `
                <tr class="clickable ${currT?.id === t.id ? "selected" : ""}" data-adm-pick="${esc(t.id)}">
                  <td><span class="key-badge ${issueTypeTone(t.issue_type)}">${esc(t.id)}</span></td>
                  <td class="summary">${esc(t.summary)}</td>
                  <td><span class="pill ${priorityTone(t.priority_str)}">${esc(t.priority_str)}</span></td>
                  <td><span class="pill ${statusTone(t.status)}">${esc(t.status)}</span></td>
                  <td>${renderCountdownBadge(t, false)}</td>
                  <td>${renderDeadlineStatusPill(t) || "-"}</td>
                  <td>${esc(t.assigned_to)}</td>
                  <td><button type="button" class="ei-btn ei-btn-xs" data-open-ticket="${esc(t.id)}">Drawer</button></td>
                </tr>`
              )
              .join("")}
          </tbody>
        </table>
      </div>

      ${
        currT
          ? `
          <form id="adm-triage-form" class="ei-card stack">
            <div class="row-between">
              <h3>Triage &amp; Governance Editor — [${esc(currT.id)}]</h3>
              <button type="button" class="ei-btn ei-btn-danger ei-btn-xs" id="adm-del-ticket">${icon("trash", 13)}<span>Delete Ticket</span></button>
            </div>
            <div class="ei-form-grid">
              <div class="ei-field c-8">
                <label class="ei-label">Summary <span class="req">*</span></label>
                <input type="text" class="ei-input" name="summary" value="${esc(currT.summary)}" required />
              </div>
              <div class="ei-field c-4">
                <label class="ei-label">Target Deadline <span class="req">*</span></label>
                <input type="date" class="ei-input" name="due_date" value="${esc((currT.due_date || "").slice(0, 10))}" required />
              </div>
              <div class="ei-field c-3">
                <label class="ei-label">Priority</label>
                <select class="ei-select" name="priority_str">
                  ${Object.keys(cfg.priorities).map((p) => `<option value="${esc(p)}" ${p === currT.priority_str ? "selected" : ""}>${esc(p)}</option>`).join("")}
                </select>
              </div>
              <div class="ei-field c-3">
                <label class="ei-label">Stage</label>
                <select class="ei-select" name="status">
                  ${cfg.statuses.map((s) => `<option value="${esc(s)}" ${s === currT.status ? "selected" : ""}>${esc(s)}</option>`).join("")}
                </select>
              </div>
              <div class="ei-field c-3">
                <label class="ei-label">Assignee</label>
                <select class="ei-select" name="assigned_to">
                  <option value="Unassigned">Unassigned</option>
                  ${activeUsers.map((u) => `<option value="${esc(u)}" ${u === currT.assigned_to ? "selected" : ""}>${esc(u)}</option>`).join("")}
                </select>
              </div>
              <div class="ei-field c-3">
                <label class="ei-label">Story Points</label>
                <select class="ei-select" name="story_points">
                  ${[1, 2, 3, 5, 8, 13].map((p) => `<option value="${p}" ${Number(currT.story_points) === p ? "selected" : ""}>${p} pts</option>`).join("")}
                </select>
              </div>
              <div class="ei-field c-3">
                <label class="ei-label">Team</label>
                <select class="ei-select" name="team">
                  ${org.teams.map((tm) => `<option value="${esc(tm)}" ${tm === currT.team ? "selected" : ""}>${esc(tm)}</option>`).join("")}
                </select>
              </div>
              <div class="ei-field c-3">
                <label class="ei-label">Component</label>
                <select class="ei-select" name="component">
                  ${cfg.components.map((c) => `<option value="${esc(c)}" ${c === currT.component ? "selected" : ""}>${esc(c)}</option>`).join("")}
                </select>
              </div>
              <div class="ei-field c-3">
                <label class="ei-label">Sprint</label>
                <select class="ei-select" name="sprint">
                  ${cfg.sprints.map((s) => `<option value="${esc(s)}" ${s === currT.sprint ? "selected" : ""}>${esc(s)}</option>`).join("")}
                </select>
              </div>
              <div class="ei-field c-3">
                <label class="ei-label">Resolution</label>
                <select class="ei-select" name="resolution">
                  <option value="None">None</option>
                  ${cfg.resolutions.map((r) => `<option value="${esc(r)}" ${r === currT.resolution ? "selected" : ""}>${esc(r)}</option>`).join("")}
                </select>
              </div>
              <div class="ei-field c-6">
                <label class="ei-label">Blocked By (Key or Reason)</label>
                <input type="text" class="ei-input" name="blocked_by" value="${esc(currT.blocked_by || "")}" />
              </div>
              <div class="ei-field c-6">
                <label class="ei-label">Additional CC</label>
                <input type="text" class="ei-input" name="cc_emails" placeholder="lead@ei.study" />
              </div>
              <div class="ei-field c-12">
                <label class="ei-label">Admin Note / Comment (logged to ticket &amp; optional email)</label>
                <textarea class="ei-textarea" name="transition_note" style="min-height:64px;"></textarea>
              </div>
            </div>
            <div class="row-between">
              <div class="row" style="gap:16px;">
                <label class="ei-check"><input type="checkbox" name="notify_reporter" checked /><span>Notify Reporter</span></label>
                <label class="ei-check"><input type="checkbox" name="notify_assignee" checked /><span>Notify Assignee</span></label>
              </div>
              <button type="submit" class="ei-btn ei-btn-primary">${icon("check_circle", 15)}<span>Commit Triage Updates</span></button>
            </div>
          </form>`
          : ""
      }
    `;
  } else if (aTab === "leaderboard") {
    const reqMap = {};
    const assMap = {};
    tickets.forEach((t) => {
      const r = t.name || "Unknown";
      reqMap[r] = reqMap[r] || { name: r, total: 0, active: 0 };
      reqMap[r].total += 1;
      if (t.status !== "Done") reqMap[r].active += 1;

      const a = t.assigned_to || "Unassigned";
      assMap[a] = assMap[a] || { name: a, assigned: 0, active: 0, pts: 0 };
      assMap[a].assigned += 1;
      if (t.status !== "Done") assMap[a].active += 1;
      assMap[a].pts += Number(t.story_points || 2);
    });
    const topReq = Object.values(reqMap).sort((a, b) => b.total - a.total);
    const topAss = Object.values(assMap).sort((a, b) => b.pts - a.pts);

    subHtml = `
      <div class="grid-2">
        <div class="ei-card">
          <h4 class="mb-12">Top Requesters</h4>
          <div class="ei-table-wrap">
            <table class="ei-table">
              <thead><tr><th>Requester</th><th>Total Submitted</th><th>Active Open</th></tr></thead>
              <tbody>${topReq.map((r) => `<tr><td><b>${esc(r.name)}</b></td><td>${r.total}</td><td>${r.active}</td></tr>`).join("")}</tbody>
            </table>
          </div>
        </div>
        <div class="ei-card">
          <h4 class="mb-12">Team Member Workload</h4>
          <div class="ei-table-wrap">
            <table class="ei-table">
              <thead><tr><th>Assignee</th><th>Assigned</th><th>Active</th><th>Total Points</th></tr></thead>
              <tbody>${topAss.map((a) => `<tr><td><b>${esc(a.name)}</b></td><td>${a.assigned}</td><td>${a.active}</td><td class="mono">${a.pts}p</td></tr>`).join("")}</tbody>
            </table>
          </div>
        </div>
      </div>
    `;
  } else if (aTab === "users") {
    if (!store.ui.adminEditUserId && users.length) store.ui.adminEditUserId = users[0].id;
    const editU = users.find((u) => u.id === store.ui.adminEditUserId) || users[0];
    const defDept = org.departments[0] || "";
    const defTeams = org.dept_teams_map[defDept] || org.teams;

    subHtml = `
      <div class="ei-table-wrap mb-16">
        <table class="ei-table">
          <thead><tr><th>ID</th><th>Name</th><th>Email</th><th>Department</th><th>Team</th><th>Role</th><th>Work Email</th><th>Status</th></tr></thead>
          <tbody>
            ${users
              .map(
                (u) => `
                <tr class="clickable ${editU?.id === u.id ? "selected" : ""}" data-adm-pick-user="${esc(u.id)}">
                  <td class="mono">${esc(u.id)}</td>
                  <td><b>${esc(u.name)}</b></td>
                  <td>${esc(u.email)}</td>
                  <td>${esc(u.department)}</td>
                  <td>${esc(u.team)}</td>
                  <td>${esc(u.role)}</td>
                  <td><span class="pill ${u.has_email_linked ? "tone-emerald" : "tone-slate"}">${u.has_email_linked ? "Linked" : "Shared"}</span></td>
                  <td><span class="pill ${u.status === "Inactive" ? "tone-rose" : "tone-emerald"}">${esc(u.status || "Active")}</span></td>
                </tr>`
              )
              .join("")}
          </tbody>
        </table>
      </div>

      <div class="grid-2">
        <form id="adm-add-user-form" class="ei-card stack">
          <h4>Add New Team Member</h4>
          <div class="ei-form-grid">
            <div class="ei-field c-6"><label class="ei-label">Department*</label>
              <select class="ei-select" id="nu-dept" name="department">${org.departments.map((d) => `<option value="${esc(d)}">${esc(d)}</option>`).join("")}</select>
            </div>
            <div class="ei-field c-6"><label class="ei-label">Team*</label>
              <select class="ei-select" id="nu-team" name="team">${defTeams.map((t) => `<option value="${esc(t)}">${esc(t)}</option>`).join("")}</select>
            </div>
            <div class="ei-field c-6"><label class="ei-label">Full Name*</label><input type="text" class="ei-input" name="name" required /></div>
            <div class="ei-field c-6"><label class="ei-label">Work Email*</label><input type="email" class="ei-input" name="email" placeholder="name@ei.study" required /></div>
            <div class="ei-field c-6"><label class="ei-label">Role*</label>
              <select class="ei-select" name="role">${cfg.user_roles.map((r, i) => `<option value="${esc(r)}" ${i === 4 ? "selected" : ""}>${esc(r)}</option>`).join("")}</select>
            </div>
            <div class="ei-field c-6"><label class="ei-label">Portal Password*</label><input type="text" class="ei-input" name="portal_password" value="user123" required /></div>
            <div class="ei-field c-6"><label class="ei-label">Zoho App Password (Optional)</label><input type="password" class="ei-input" name="email_password" /></div>
            <div class="ei-field c-6"><label class="ei-label">Status</label><select class="ei-select" name="status"><option>Active</option><option>Inactive</option></select></div>
          </div>
          <button type="submit" class="ei-btn ei-btn-primary">${icon("plus", 15)}<span>Create User &amp; Send Welcome Email</span></button>
        </form>

        ${
          editU
            ? `<form id="adm-edit-user-form" class="ei-card stack">
                <div class="row-between">
                  <h4>Edit User — ${esc(editU.name)} (${esc(editU.id)})</h4>
                  <button type="button" class="ei-btn ei-btn-danger ei-btn-xs" id="adm-del-user">${icon("trash", 13)}<span>Delete</span></button>
                </div>
                <div class="ei-form-grid">
                  <div class="ei-field c-6"><label class="ei-label">Department</label>
                    <select class="ei-select" id="eu-dept" name="department">${org.departments.map((d) => `<option value="${esc(d)}" ${d === editU.department ? "selected" : ""}>${esc(d)}</option>`).join("")}</select>
                  </div>
                  <div class="ei-field c-6"><label class="ei-label">Team</label>
                    <select class="ei-select" id="eu-team" name="team">${(org.dept_teams_map[editU.department] || org.teams).map((t) => `<option value="${esc(t)}" ${t === editU.team ? "selected" : ""}>${esc(t)}</option>`).join("")}</select>
                  </div>
                  <div class="ei-field c-6"><label class="ei-label">Full Name*</label><input type="text" class="ei-input" name="name" value="${esc(editU.name)}" required /></div>
                  <div class="ei-field c-6"><label class="ei-label">Work Email*</label><input type="email" class="ei-input" name="email" value="${esc(editU.email)}" required /></div>
                  <div class="ei-field c-6"><label class="ei-label">Role</label>
                    <select class="ei-select" name="role">${cfg.user_roles.map((r) => `<option value="${esc(r)}" ${r === editU.role ? "selected" : ""}>${esc(r)}</option>`).join("")}</select>
                  </div>
                  <div class="ei-field c-6"><label class="ei-label">Portal Password*</label><input type="password" class="ei-input" name="portal_password" value="${esc(editU.portal_password || "user123")}" required /></div>
                  <div class="ei-field c-6"><label class="ei-label">Zoho App Password</label><input type="password" class="ei-input" name="email_password" value="${esc(editU.email_password || "")}" /></div>
                  <div class="ei-field c-6"><label class="ei-label">Status</label>
                    <select class="ei-select" name="status"><option ${editU.status !== "Inactive" ? "selected" : ""}>Active</option><option ${editU.status === "Inactive" ? "selected" : ""}>Inactive</option></select>
                  </div>
                </div>
                <button type="submit" class="ei-btn ei-btn-primary">${icon("check", 15)}<span>Save User Changes</span></button>
              </form>`
            : ""
        }
      </div>
    `;
  } else if (aTab === "org") {
    const pickedTm = store.ui.adminManageTeam && org.teams.includes(store.ui.adminManageTeam) ? store.ui.adminManageTeam : org.teams[0] || "";
    const orgRows = [];
    org.departments.forEach((d) => {
      (org.dept_teams_map[d] || []).forEach((tm) => {
        orgRows.push({
          dept: d,
          team: tm,
          members: users.filter((u) => u.team === tm && u.status !== "Inactive").length,
          open: tickets.filter((t) => t.team === tm && t.status !== "Done").length,
        });
      });
    });

    subHtml = `
      <div class="ei-table-wrap mb-16">
        <table class="ei-table">
          <thead><tr><th>Department</th><th>Team</th><th>Active Members</th><th>Open Tickets</th></tr></thead>
          <tbody>${orgRows.map((r) => `<tr><td>${esc(r.dept)}</td><td><b>${esc(r.team)}</b></td><td>${r.members}</td><td>${r.open}</td></tr>`).join("")}</tbody>
        </table>
      </div>
      <div class="grid-3">
        <form id="org-add-team" class="ei-card stack">
          <h4>Add Team to Department</h4>
          <div class="ei-field"><label class="ei-label">Parent Department</label>
            <select class="ei-select" name="department">${org.departments.map((d) => `<option value="${esc(d)}">${esc(d)}</option>`).join("")}</select>
          </div>
          <div class="ei-field"><label class="ei-label">New Team Name*</label><input type="text" class="ei-input" name="team" placeholder="e.g. AI & Automation Team" required /></div>
          <button type="submit" class="ei-btn ei-btn-primary">${icon("plus", 14)}<span>Add Team</span></button>
        </form>

        <form id="org-add-dept" class="ei-card stack">
          <h4>Create New Department</h4>
          <div class="ei-field"><label class="ei-label">Department Name*</label><input type="text" class="ei-input" name="department" placeholder="e.g. AI Research" required /></div>
          <div class="ei-field"><label class="ei-label">Initial Starter Team*</label><input type="text" class="ei-input" name="starter_team" placeholder="e.g. Applied ML Team" required /></div>
          <button type="submit" class="ei-btn ei-btn-primary">${icon("building", 14)}<span>Create Department</span></button>
        </form>

        <div class="ei-card stack">
          <h4>Rename or Remove Team</h4>
          <div class="ei-field"><label class="ei-label">Select Team</label>
            <select class="ei-select" id="org-pick-tm">${org.teams.map((t) => `<option value="${esc(t)}" ${t === pickedTm ? "selected" : ""}>${esc(t)}</option>`).join("")}</select>
          </div>
          <div class="ei-field"><label class="ei-label">Rename To</label><input type="text" class="ei-input" id="org-rename-val" value="${esc(pickedTm)}" /></div>
          <div class="row" style="gap:8px;">
            <button type="button" class="ei-btn ei-btn-primary ei-btn-sm grow" id="org-rename-btn">Save Rename</button>
            <button type="button" class="ei-btn ei-btn-danger ei-btn-sm" id="org-remove-btn">Remove</button>
          </div>
        </div>
      </div>
    `;
  } else if (aTab === "directory") {
    const idx = Math.max(0, Math.min(dir.length - 1, Number(store.ui.adminEditDirIdx || 0)));
    const curD = dir[idx] || null;
    const cats = ["Application", "Dashboard for School", "Internal Dashboard", "Content & Campaign", "Other"];

    subHtml = `
      <div class="grid-2">
        <form id="adm-dir-add" class="ei-card stack">
          <h4>Publish New Platform to Ei Apps &amp; Guides</h4>
          <div class="ei-field"><label class="ei-label">Platform Name*</label><input type="text" class="ei-input" name="title" required /></div>
          <div class="ei-field"><label class="ei-label">Category</label><select class="ei-select" name="type">${cats.map((c) => `<option value="${esc(c)}">${esc(c)}</option>`).join("")}</select></div>
          <div class="ei-field"><label class="ei-label">Live URL</label><input type="text" class="ei-input" name="url" placeholder="https://..." /></div>
          <div class="ei-field"><label class="ei-label">Overview / Description*</label><textarea class="ei-textarea" name="description" required></textarea></div>
          <div class="ei-field"><label class="ei-label">Step-by-Step Usage Guide</label><textarea class="ei-textarea" name="usage"></textarea></div>
          <button type="submit" class="ei-btn ei-btn-primary">${icon("plus", 14)}<span>Publish Platform</span></button>
        </form>

        ${
          curD
            ? `<form id="adm-dir-edit" class="ei-card stack">
                <div class="row-between">
                  <h4>Edit Existing Platform</h4>
                  <button type="button" class="ei-btn ei-btn-danger ei-btn-xs" id="adm-dir-del">${icon("trash", 13)}<span>Delete</span></button>
                </div>
                <div class="ei-field"><label class="ei-label">Select Platform</label>
                  <select class="ei-select" id="adm-dir-sel">${dir.map((d, i) => `<option value="${i}" ${i === idx ? "selected" : ""}>${esc(d.title)}</option>`).join("")}</select>
                </div>
                <div class="ei-field"><label class="ei-label">Platform Name*</label><input type="text" class="ei-input" name="title" value="${esc(curD.title)}" required /></div>
                <div class="ei-field"><label class="ei-label">Category</label><select class="ei-select" name="type">${cats.map((c) => `<option value="${esc(c)}" ${c === curD.type ? "selected" : ""}>${esc(c)}</option>`).join("")}</select></div>
                <div class="ei-field"><label class="ei-label">Live URL</label><input type="text" class="ei-input" name="url" value="${esc(curD.url || "")}" /></div>
                <div class="ei-field"><label class="ei-label">Description*</label><textarea class="ei-textarea" name="description" required>${esc(curD.description || "")}</textarea></div>
                <div class="ei-field"><label class="ei-label">Usage Guide</label><textarea class="ei-textarea" name="usage">${esc(curD.usage || "")}</textarea></div>
                <button type="submit" class="ei-btn ei-btn-primary">${icon("check", 14)}<span>Update Platform</span></button>
              </form>`
            : ""
        }
      </div>
    `;
  } else {
    subHtml = `
      <div class="grid-2 mb-16">
        <div class="ei-card stack">
          <h4>Load / Restore Starter Reference Cases</h4>
          <p class="muted">Idempotently loads any missing tickets from the 8-case Ei reference pack across all stages, issue types, deadlines, subtasks, and comments without overwriting existing tickets.</p>
          <div><button type="button" class="ei-btn ei-btn-primary" id="adm-seed-btn">${icon("refresh", 14)}<span>Load Missing Starter Cases</span></button></div>
        </div>
        <div class="ei-card stack">
          <h4>Download Full Workspace JSON Snapshot</h4>
          <p class="muted">Export a complete backup of all tickets, deadlines, users, org teams/departments, and platform directory entries.</p>
          <div><button type="button" class="ei-btn ei-btn-primary" id="adm-backup-btn">${icon("download", 14)}<span>Download Full Backup (.json)</span></button></div>
        </div>
      </div>

      <div class="ei-card">
        <h4 class="mb-12">Built-In 1-Click Request Templates (${(cfg.templates || []).length})</h4>
        <div class="ei-table-wrap">
          <table class="ei-table">
            <thead><tr><th>Template</th><th>Issue Type</th><th>Priority</th><th>Points</th><th>Default Team</th><th>Component</th><th>Subtasks</th></tr></thead>
            <tbody>
              ${(cfg.templates || [])
                .map(
                  (tp) => `<tr><td><b>${esc(tp.label)}</b></td><td>${esc(tp.issue_type)}</td><td>${esc(tp.priority)}</td><td class="mono">${tp.story_points}p</td><td>${esc(tp.team)}</td><td>${esc(tp.component)}</td><td>${(tp.subtasks || []).length}</td></tr>`
                )
                .join("")}
            </tbody>
          </table>
        </div>
      </div>
    `;
  }

  viewport.innerHTML = `
    ${renderPageHead({
      iconName: "shield",
      tone: "tone-violet",
      title: "Admin Console",
      subtitle: "Triage tickets & deadlines, view leaderboards, onboard users, manage departments/teams live, and publish platforms.",
      stats: [
        [tickets.length, "Tickets"],
        [users.length, "Users"],
        [org.teams.length, "Teams"],
        [dir.length, "Platforms"],
      ],
    })}

    ${renderSectionHelp("admin")}

    <div class="ei-tabs">
      <button type="button" class="ei-tab ${aTab === "triage" ? "active" : ""}" data-adm-tab="triage">${icon("sliders", 14)}<span>Issue Triage</span></button>
      <button type="button" class="ei-tab ${aTab === "leaderboard" ? "active" : ""}" data-adm-tab="leaderboard">${icon("trophy", 14)}<span>Leaderboard</span></button>
      <button type="button" class="ei-tab ${aTab === "users" ? "active" : ""}" data-adm-tab="users">${icon("users", 14)}<span>Users</span></button>
      <button type="button" class="ei-tab ${aTab === "org" ? "active" : ""}" data-adm-tab="org">${icon("building", 14)}<span>Teams &amp; Departments</span></button>
      <button type="button" class="ei-tab ${aTab === "directory" ? "active" : ""}" data-adm-tab="directory">${icon("grid", 14)}<span>Apps &amp; Guides CMS</span></button>
      <button type="button" class="ei-tab ${aTab === "backup" ? "active" : ""}" data-adm-tab="backup">${icon("database", 14)}<span>Starter Cases &amp; Backup</span></button>
    </div>

    ${subHtml}
  `;

  viewport.querySelectorAll("[data-adm-tab]").forEach((b) =>
    b.addEventListener("click", () => {
      store.ui.adminTab = b.getAttribute("data-adm-tab");
      renderAdminView(viewport);
    })
  );

  // Triage events
  document.getElementById("adm-search")?.addEventListener("input", (e) => {
    const pos = e.target.selectionStart;
    store.ui.adminSearch = e.target.value;
    renderAdminView(viewport);
    const next = document.getElementById("adm-search");
    if (next) {
      next.focus();
      next.setSelectionRange(pos, pos);
    }
  });
  document.getElementById("adm-scope")?.addEventListener("change", (e) => {
    store.ui.adminScope = e.target.value;
    renderAdminView(viewport);
  });
  viewport.querySelectorAll("[data-adm-pick]").forEach((tr) =>
    tr.addEventListener("click", (e) => {
      if (e.target.closest("[data-open-ticket]")) return;
      store.ui.adminSelectedId = tr.getAttribute("data-adm-pick");
      renderAdminView(viewport);
    })
  );
  viewport.querySelectorAll("[data-open-ticket]").forEach((b) =>
    b.addEventListener("click", (e) => {
      e.stopPropagation();
      openTicketDrawer(b.getAttribute("data-open-ticket"));
    })
  );

  document.getElementById("adm-triage-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const tid = store.ui.adminSelectedId;
    const fd = new FormData(e.currentTarget);
    const payload = Object.fromEntries(fd.entries());
    payload.notify_reporter = fd.has("notify_reporter");
    payload.notify_assignee = fd.has("notify_assignee");
    payload.add_note_as_comment = true;
    payload.require_blocker_reason = true;
    payload.log_history = true;
    try {
      const res = await api(`/api/tickets/${encodeURIComponent(tid)}`, { method: "PUT", body: payload });
      syncStoreTickets(res);
      toast(`Committed triage updates on ${tid}`);
      store.callbacks.renderAll();
    } catch (err) {
      toast(err.message, "error");
    }
  });

  document.getElementById("adm-del-ticket")?.addEventListener("click", async () => {
    const tid = store.ui.adminSelectedId;
    if (!tid || !confirm(`Permanently delete ticket ${tid}?`)) return;
    try {
      const res = await api(`/api/tickets/${encodeURIComponent(tid)}`, { method: "DELETE" });
      syncStoreTickets(res);
      store.ui.adminSelectedId = "";
      toast(`Deleted ticket ${tid}`);
      store.callbacks.renderAll();
    } catch (err) {
      toast(err.message, "error");
    }
  });

  // Users events (cascading Dept -> Team)
  viewport.querySelectorAll("[data-adm-pick-user]").forEach((tr) =>
    tr.addEventListener("click", () => {
      store.ui.adminEditUserId = tr.getAttribute("data-adm-pick-user");
      renderAdminView(viewport);
    })
  );
  const bindCascade = (deptSelId, teamSelId) => {
    document.getElementById(deptSelId)?.addEventListener("change", (e) => {
      const tms = org.dept_teams_map[e.target.value] || org.teams;
      const tSel = document.getElementById(teamSelId);
      if (tSel) tSel.innerHTML = tms.map((t) => `<option value="${esc(t)}">${esc(t)}</option>`).join("");
    });
  };
  bindCascade("nu-dept", "nu-team");
  bindCascade("eu-dept", "eu-team");

  document.getElementById("adm-add-user-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = Object.fromEntries(new FormData(e.currentTarget).entries());
    try {
      const res = await api("/api/admin/users", { method: "POST", body: payload });
      store.data.users = res.users;
      toast(`Created user ${res.user.name}`);
      store.callbacks.renderAll();
    } catch (err) {
      toast(err.message, "error");
    }
  });

  document.getElementById("adm-edit-user-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const uid = store.ui.adminEditUserId;
    const payload = Object.fromEntries(new FormData(e.currentTarget).entries());
    try {
      const res = await api(`/api/admin/users/${encodeURIComponent(uid)}`, { method: "PUT", body: payload });
      store.data.users = res.users;
      syncStoreTickets(res);
      if (store.user?.id === uid) {
        const me = res.users.find((u) => u.id === uid);
        if (me) persistUser(me);
      }
      toast("Updated user profile");
      store.callbacks.renderAll();
    } catch (err) {
      toast(err.message, "error");
    }
  });

  document.getElementById("adm-del-user")?.addEventListener("click", async () => {
    const uid = store.ui.adminEditUserId;
    if (!uid || !confirm("Delete this user and unassign their tickets?")) return;
    try {
      const res = await api(`/api/admin/users/${encodeURIComponent(uid)}`, { method: "DELETE" });
      store.data.users = res.users;
      syncStoreTickets(res);
      store.ui.adminEditUserId = "";
      toast("Deleted user");
      store.callbacks.renderAll();
    } catch (err) {
      toast(err.message, "error");
    }
  });

  // Org events
  document.getElementById("org-add-team")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const p = Object.fromEntries(new FormData(e.currentTarget).entries());
    try {
      const res = await api("/api/admin/org", { method: "POST", body: { action: "add_team", ...p } });
      store.data.org = res.org;
      toast(`Added team ${p.team}`);
      store.callbacks.renderAll();
    } catch (err) {
      toast(err.message, "error");
    }
  });
  document.getElementById("org-add-dept")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const p = Object.fromEntries(new FormData(e.currentTarget).entries());
    try {
      const res = await api("/api/admin/org", { method: "POST", body: { action: "add_department", ...p } });
      store.data.org = res.org;
      toast(`Created department ${p.department}`);
      store.callbacks.renderAll();
    } catch (err) {
      toast(err.message, "error");
    }
  });
  document.getElementById("org-pick-tm")?.addEventListener("change", (e) => {
    store.ui.adminManageTeam = e.target.value;
    renderAdminView(viewport);
  });
  document.getElementById("org-rename-btn")?.addEventListener("click", async () => {
    const old_team = document.getElementById("org-pick-tm").value;
    const new_team = document.getElementById("org-rename-val").value.trim();
    try {
      const res = await api("/api/admin/org", { method: "POST", body: { action: "rename_team", old_team, new_team } });
      store.data.org = res.org;
      store.data.users = res.users;
      syncStoreTickets(res);
      store.ui.adminManageTeam = new_team;
      toast(`Renamed team to ${new_team}`);
      store.callbacks.renderAll();
    } catch (err) {
      toast(err.message, "error");
    }
  });
  document.getElementById("org-remove-btn")?.addEventListener("click", async () => {
    const team = document.getElementById("org-pick-tm").value;
    if (!confirm(`Remove team "${team}" and migrate its members/tickets to a sibling team?`)) return;
    try {
      const res = await api("/api/admin/org", { method: "POST", body: { action: "remove_team", team } });
      store.data.org = res.org;
      store.data.users = res.users;
      syncStoreTickets(res);
      toast(`Removed team ${team}`);
      store.callbacks.renderAll();
    } catch (err) {
      toast(err.message, "error");
    }
  });

  // Directory CMS events
  document.getElementById("adm-dir-sel")?.addEventListener("change", (e) => {
    store.ui.adminEditDirIdx = Number(e.target.value);
    renderAdminView(viewport);
  });
  document.getElementById("adm-dir-add")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const p = Object.fromEntries(new FormData(e.currentTarget).entries());
    try {
      const res = await api("/api/admin/directory", { method: "POST", body: { action: "add", ...p } });
      store.data.directory = res.directory;
      toast(`Published ${p.title}`);
      store.callbacks.renderAll();
    } catch (err) {
      toast(err.message, "error");
    }
  });
  document.getElementById("adm-dir-edit")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const p = Object.fromEntries(new FormData(e.currentTarget).entries());
    try {
      const res = await api("/api/admin/directory", {
        method: "POST",
        body: { action: "update", index: Number(store.ui.adminEditDirIdx || 0), ...p },
      });
      store.data.directory = res.directory;
      toast(`Updated ${p.title}`);
      store.callbacks.renderAll();
    } catch (err) {
      toast(err.message, "error");
    }
  });
  document.getElementById("adm-dir-del")?.addEventListener("click", async () => {
    const idx = Number(store.ui.adminEditDirIdx || 0);
    if (!confirm(`Remove "${dir[idx]?.title}" from directory?`)) return;
    try {
      const res = await api("/api/admin/directory", { method: "POST", body: { action: "delete", index: idx } });
      store.data.directory = res.directory;
      store.ui.adminEditDirIdx = 0;
      toast("Removed platform");
      store.callbacks.renderAll();
    } catch (err) {
      toast(err.message, "error");
    }
  });

  // Seed & Backup events
  document.getElementById("adm-seed-btn")?.addEventListener("click", async () => {
    const res = await api("/api/admin/seed-cases", { method: "POST", body: {} });
    syncStoreTickets(res);
    toast(res.added ? `Loaded ${res.added} missing starter case(s)` : "All 8 starter cases are already present");
    store.callbacks.renderAll();
  });
  document.getElementById("adm-backup-btn")?.addEventListener("click", async () => {
    const headers = {};
    if (store.user?.id) headers["X-Actor-Id"] = store.user.id;
    const res = await fetch(`${BASE}/api/admin/backup`, { headers });
    if (!res.ok) {
      toast("Could not download backup", "error");
      return;
    }
    const txt = await res.text();
    downloadTextFile(`ei_workspace_backup_${new Date().toISOString().slice(0, 10)}.json`, txt, "application/json");
    toast("Workspace JSON backup downloaded");
  });
}

// ============================================================
// 9. GUIDE, TOUR & PERMISSIONS
// ============================================================
export function renderGuideView(viewport) {
  const gTab = store.ui.guideTab || "quickstart";
  const guides = store.data?.guide?.section_guides || [];
  const rbac = store.data?.guide?.rbac_matrix || [];
  const cfg = store.data.config;

  let body = "";
  if (gTab === "quickstart") {
    body = `
      <div class="grid-2 mb-16">
        <div class="ei-card stack-sm">
          <h3>${icon("kanban", 18)} Product 1: Ei Ajwine Workspace (<code>/</code>)</h3>
          <ul style="margin:0;padding-left:18px;color:var(--ink-2);display:flex;flex-direction:column;gap:6px;">
            <li><b>Instant Ticket ID Search (Cmd/Ctrl+K)</b>: Jump to any Ticket ID (<code>EI-1001</code> or <code>1001</code>) from anywhere.</li>
            <li><b>Mandatory Deadlines &amp; Live Timers</b>: Every ticket has a live ticking countdown timer plus an optional active work stopwatch.</li>
            <li><b>Accept or Propose New Deadlines</b>: Assignees confirm deadlines in 1 click or propose realistic new dates with justification.</li>
            <li><b>Drag &amp; Drop Work Board &amp; Backlog</b>: Move cards smoothly, groom sprints, balance capacity, and run org governance.</li>
          </ul>
        </div>
        <div class="ei-card stack-sm">
          <h3>${icon("grid", 18)} Product 2: Ei Apps &amp; Guides (<code>/app&amp;guide</code>)</h3>
          <ul style="margin:0;padding-left:18px;color:var(--ink-2);display:flex;flex-direction:column;gap:6px;">
            <li><b>Explore All ${(store.data?.directory || []).length} Live Platforms</b> across Web Apps, Dashboards, School Portals &amp; Campaigns.</li>
            <li><b>Operating Guides</b> with structured numbered steps and persisted onboarding checklists.</li>
            <li><b>Tool Finder</b> matching 15 real operational scenarios to the right platform in seconds.</li>
            <li><b>Pin Daily Favorites</b> into your Quick-Launch dock and raise pre-filled support tickets in 1 click.</li>
          </ul>
        </div>
      </div>
      <div class="grid-3">
        <div class="ei-card stack-sm"><h4>New Team Member</h4><ol class="small muted" style="padding-left:18px;margin:0;display:flex;flex-direction:column;gap:6px;"><li>Star your daily tools in <b>Ei Apps &amp; Guides</b>.</li><li>Sign in to <b>My Workspace</b> and link your Zoho App Password.</li><li>Accept deadlines or propose new dates on assigned tickets and use the live Work Timer.</li></ol></div>
        <div class="ei-card stack-sm"><h4>Team Lead / Manager</h4><ol class="small muted" style="padding-left:18px;margin:0;display:flex;flex-direction:column;gap:6px;"><li>Review pending deadline proposals on <b>Overview</b> or <b>Backlog</b>.</li><li>Open <b>Team &amp; Insights → Capacity</b> and run Smart Workload Rebalancer.</li><li>Copy daily Markdown updates from <b>Standup Generator</b>.</li></ol></div>
        <div class="ei-card stack-sm"><h4>Workspace Administrator</h4><ol class="small muted" style="padding-left:18px;margin:0;display:flex;flex-direction:column;gap:6px;"><li>Triage tickets &amp; deadlines in <b>Admin Console</b>.</li><li>Create Teams &amp; Departments live and onboard users.</li><li>Publish platforms to Apps &amp; Guides and download JSON backups.</li></ol></div>
      </div>
    `;
  } else if (gTab === "sections") {
    const pf = store.ui.guideProductFilter;
    const filtered = pf === "all" ? guides : guides.filter((g) => g.product === pf);
    body = `
      <div class="ei-chips mb-16">
        ${[
          ["all", "All Sections"],
          ["Ei Ajwine", "Ei Ajwine Workspace"],
          ["Ei Apps & Guides", "Ei Apps & Guides"],
        ]
          .map(([k, lbl]) => `<button type="button" class="ei-chip-btn ${pf === k ? "active" : ""}" data-gd-pf="${esc(k)}">${esc(lbl)}</button>`)
          .join("")}
      </div>
      <div class="grid-2">
        ${filtered
          .map(
            (g) => `
            <div class="ei-card stack-sm">
              <div class="row-between">
                <h3>${icon(g.svg || "sparkles", 17)} ${esc(g.title)}</h3>
                <span class="pill tone-teal">${esc(g.product)}</span>
              </div>
              <p class="small muted"><b>Significance:</b> ${esc(g.significance)}</p>
              <ol class="small" style="margin:0;padding-left:18px;color:var(--ink-2);display:flex;flex-direction:column;gap:4px;">
                ${(g.how_to || []).map((s) => `<li>${esc(s)}</li>`).join("")}
              </ol>
              <div class="small muted"><b>Access:</b> ${esc(g.access)}</div>
            </div>`
          )
          .join("")}
      </div>
    `;
  } else if (gTab === "rbac") {
    body = `
      <div class="ei-table-wrap">
        <table class="ei-table">
          <thead><tr><th>Capability / Action</th><th>Guest</th><th>Team Member</th><th>Lead / Manager / Head</th><th>Administrator</th></tr></thead>
          <tbody>
            ${rbac
              .map(
                (r) => `<tr><td><b>${esc(r.capability)}</b></td><td>${esc(r.guest)}</td><td>${esc(r.member)}</td><td>${esc(r.lead)}</td><td><b>${esc(r.admin)}</b></td></tr>`
              )
              .join("")}
          </tbody>
        </table>
      </div>
    `;
  } else if (gTab === "playbooks") {
    body = `
      <div class="grid-2">
        <div class="ei-card stack-sm">
          <h4>1. How to Accept or Propose a New Ticket Deadline</h4>
          <div class="step-card"><div class="h"><span class="step-num">1</span><span>Open Any Ticket</span></div><div class="b">Click the ticket card, search its ID in the top bar (Cmd+K), or open My Workspace.</div></div>
          <div class="step-card"><div class="h"><span class="step-num">2</span><span>Accept or Propose New Date</span></div><div class="b">Click "Accept Deadline" if achievable, or click "Propose New Deadline", select your realistic target date, and add a brief reason.</div></div>
          <div class="step-card"><div class="h"><span class="step-num">3</span><span>1-Click Approval</span></div><div class="b">The requester, lead, or admin sees the proposal highlighted on Overview, Backlog, and Track Ticket and can approve it in 1 click.</div></div>
        </div>
        <div class="ei-card stack-sm">
          <h4>2. How to Create Teams, Onboard Users &amp; Link Zoho Mail</h4>
          <div class="step-card"><div class="h"><span class="step-num">1</span><span>Create Department or Team</span></div><div class="b">Sign in as Admin → Admin Console → Teams & Departments. New teams sync across all forms and boards immediately.</div></div>
          <div class="step-card"><div class="h"><span class="step-num">2</span><span>Onboard User</span></div><div class="b">In Admin Console → Users, pick Department (Team dropdown updates automatically) and click Create User to dispatch a welcome email.</div></div>
          <div class="step-card"><div class="h"><span class="step-num">3</span><span>Verify Personal Zoho SMTP</span></div><div class="b">In My Workspace → Handover & Profile, save your Zoho App Password and click Send Test Email.</div></div>
        </div>
      </div>
    `;
  } else {
    body = `
      <div class="stack">
        ${renderStoryPointGuide(true)}
        <div class="grid-2">
          <div class="ei-card">
            <h4 class="mb-12">Core Workspace Formulas</h4>
            <div class="ei-table-wrap">
              <table class="ei-table">
                <thead><tr><th>Metric</th><th>Formula / Rule</th></tr></thead>
                <tbody>
                  <tr><td><b>Estimated Hours</b></td><td>Story Points × 2 hours (editable per ticket)</td></tr>
                  <tr><td><b>Live Deadline Countdown</b></td><td>Real-time ticking delta to target deadline (Due Soon &lt; 48h, Overdue &lt; 0s)</td></tr>
                  <tr><td><b>Active Work Stopwatch</b></td><td>Live elapsed timer convertible directly into logged work hours</td></tr>
                  <tr><td><b>Capacity Health</b></td><td>Available (&lt;=5 pts), Balanced (6–10 pts), Overloaded (&gt;10 pts)</td></tr>
                </tbody>
              </table>
            </div>
          </div>
          <div class="ei-card">
            <h4 class="mb-12">Priority SLA Targets</h4>
            <div class="ei-table-wrap">
              <table class="ei-table">
                <thead><tr><th>Priority</th><th>First Response</th><th>Target Resolution</th></tr></thead>
                <tbody>
                  ${Object.entries(cfg.priorities)
                    .map(([k, v]) => `<tr><td><b>P${v.level} — ${esc(k)}</b></td><td>${esc(v.sla_response)}</td><td>${esc(v.sla_resolve)}</td></tr>`)
                    .join("")}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    `;
  }

  viewport.innerHTML = `
    ${renderPageHead({
      iconName: "book_open",
      tone: "tone-teal",
      title: "Guide, Interactive Tour & Permissions",
      subtitle: "Walkthrough of every section, role permissions ('who can do what'), deadline & team playbooks, and metrics.",
      actionsHtml: `<button type="button" class="ei-btn ei-btn-primary" id="gd-launch-tour">${icon("compass", 15)}<span>Start 7-Step Tour</span></button>`,
    })}

    <div class="ei-tabs">
      <button type="button" class="ei-tab ${gTab === "quickstart" ? "active" : ""}" data-gd-tab="quickstart">Quick Start</button>
      <button type="button" class="ei-tab ${gTab === "sections" ? "active" : ""}" data-gd-tab="sections">Every Section</button>
      <button type="button" class="ei-tab ${gTab === "rbac" ? "active" : ""}" data-gd-tab="rbac">Who Can Do What (Roles)</button>
      <button type="button" class="ei-tab ${gTab === "playbooks" ? "active" : ""}" data-gd-tab="playbooks">Playbooks</button>
      <button type="button" class="ei-tab ${gTab === "glossary" ? "active" : ""}" data-gd-tab="glossary">Metrics &amp; SLAs</button>
    </div>

    ${body}
  `;

  document.getElementById("gd-launch-tour")?.addEventListener("click", () => openGuidedTourModal(0));
  viewport.querySelectorAll("[data-gd-tab]").forEach((b) =>
    b.addEventListener("click", () => {
      store.ui.guideTab = b.getAttribute("data-gd-tab");
      renderGuideView(viewport);
    })
  );
  viewport.querySelectorAll("[data-gd-pf]").forEach((b) =>
    b.addEventListener("click", () => {
      store.ui.guideProductFilter = b.getAttribute("data-gd-pf");
      renderGuideView(viewport);
    })
  );
}
