/**
 * Ei Workspace — Application Orchestrator, Router, Global Ticket-ID Omnibox & Live Timer Loop
 */
import {
  closeModal,
  closeTicketDrawer,
  openGuidedTourModal,
  openLoginModal,
  openQuickCreateModal,
  openStopWorkTimerModal,
  openTicketDrawer,
  openToolQuickViewModal,
  renderTicketDrawer,
} from "./drawer.js";
import { avatarColor, avatarInitials, icon, toolIconName } from "./icons.js";
import {
  api,
  computeDeadlineInfo,
  copyText,
  esc,
  formatHMS,
  getWorkTimerElapsedSec,
  issueTypeTone,
  pauseWorkTimer,
  persistUser,
  renderCountdownBadge,
  renderDeliveryRowsHtml,
  searchDirectoryClient,
  searchTicketsClient,
  startWorkTimer,
  statusTone,
  store,
  tickLiveTimers,
  toast,
} from "./utils.js";
import {
  renderBacklogView,
  renderCreateTicketView,
  renderOverviewView,
  renderTrackTicketView,
  renderWorkBoardView,
} from "./views_ajwine_core.js";
import {
  renderAdminView,
  renderGuideView,
  renderInsightsView,
  renderMyWorkspaceView,
} from "./views_ajwine_team.js";
import { renderAppsView } from "./views_apps.js";

const AJWINE_TITLES = {
  overview: "Overview",
  board: "Work Board",
  backlog: "Backlog & Deadlines",
  create: "New Ticket",
  track: "Track Ticket",
  insights: "Team & Insights",
  workspace: "My Workspace",
  admin: "Admin Console",
  guide: "Guide & Roles",
};

const APPS_TITLES = {
  explore: "Explore Apps",
  manuals: "Operating Guides",
  finder: "Tool Finder",
  pinned: "Pinned Favorites",
  playbook: "Playbook & Export",
};

function applyTheme(theme) {
  store.theme = theme === "dark" ? "dark" : "light";
  document.documentElement.setAttribute("data-theme", store.theme);
  localStorage.setItem("ei_theme_v2", store.theme);
  const btn = document.getElementById("btn-theme-toggle");
  if (btn) btn.innerHTML = icon(store.theme === "dark" ? "sun" : "moon", 17);
}

function getLockedAppMode() {
  const attr = (document.documentElement.getAttribute("data-app") || "").toLowerCase();
  if (attr === "apps") return "apps";
  if (attr === "ajwine") return "ajwine";
  const path = window.location.pathname.toLowerCase();
  return path.includes("app&guide") || path === "/apps" || path.startsWith("/apps/") ? "apps" : "ajwine";
}

function parseInitialUrl() {
  const params = new URLSearchParams(window.location.search);

  const qpTheme = (params.get("theme") || "").toLowerCase();
  if (qpTheme === "dark" || qpTheme === "light") applyTheme(qpTheme);
  else applyTheme(store.theme);

  // Strictly lock this window to either Ei Ajwine (/) or Ei Apps & Guides (/app&guide)
  store.product = getLockedAppMode();

  const tab = (params.get("tab") || params.get("page") || params.get("route") || "").toLowerCase();
  if (store.product === "apps") {
    if (["manuals", "manual", "guides", "guide"].includes(tab)) store.dirPage = "manuals";
    else if (["finder", "which"].includes(tab)) store.dirPage = "finder";
    else if (["pinned", "favorites", "fav"].includes(tab)) store.dirPage = "pinned";
    else if (["playbook", "export"].includes(tab)) store.dirPage = "playbook";
    else store.dirPage = "explore";
  } else {
    if (["create", "request", "issue"].includes(tab)) {
      store.page = "create";
    } else if (["board", "kanban", "agile", "sprint"].includes(tab)) {
      store.page = "board";
    } else if (["plan", "backlog", "roadmap", "epics", "deadlines"].includes(tab)) {
      store.page = "backlog";
    } else if (["insights", "analytics", "standup", "workflow", "capacity", "team", "workload"].includes(tab)) {
      store.page = "insights";
      if (["analytics"].includes(tab)) store.ui.insightsTab = "analytics";
      else if (["standup"].includes(tab)) store.ui.insightsTab = "standup";
      else if (["workflow"].includes(tab)) store.ui.insightsTab = "workflow";
      else store.ui.insightsTab = "capacity";
    } else if (["track", "status"].includes(tab)) {
      store.page = "track";
    } else if (["portal", "my", "myportal", "workspace"].includes(tab)) {
      store.page = "workspace";
    } else if (["admin", "adminportal", "users", "teams"].includes(tab)) {
      store.page = "admin";
    } else if (["guide", "help", "roles", "tour"].includes(tab)) {
      store.page = "guide";
    }
  }

  const qpTicket = (params.get("ticket") || "").trim();
  const qpTool = (params.get("tool") || "").trim();
  return { qpTicket, qpTool, openTour: store.product === "ajwine" && tab === "tour" };
}

function navigate(product, targetPage) {
  const targetProd = product === "apps" ? "apps" : "ajwine";
  // Keep Ei Ajwine and Ei Apps & Guides strictly separate apps
  if (targetProd !== store.product) {
    if (targetProd === "apps") {
      window.open("/Ajwine/app&guide", "_blank", "noopener");
    } else {
      const qs = targetPage && targetPage !== "overview" ? `/Ajwine?tab=${encodeURIComponent(targetPage)}` : "/Ajwine";
      window.open(qs, "_blank", "noopener");
    }
    return;
  }

  if (store.product === "apps") {
    store.dirPage = targetPage || store.dirPage || "explore";
  } else {
    store.page = targetPage || store.page || "overview";
  }
  closeMobileSidebar();
  renderAll();
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function closeMobileSidebar() {
  document.getElementById("sidebar")?.classList.remove("open");
  document.getElementById("sidebar-backdrop")?.classList.remove("open");
}

// ============================================================
// SIDEBAR RENDERER (SINGLE-APP FOCUSED)
// ============================================================
function renderSidebar() {
  const tickets = store.data?.tickets || [];
  const dir = store.data?.directory || [];
  const active = tickets.filter((t) => t.status !== "Done");
  const backlogCnt = tickets.filter((t) => t.status === "Backlog").length;
  const dlActionCnt = active.filter((t) => t.deadline_status === "Proposed" || computeDeadlineInfo(t).bucket === "overdue").length;

  // Brand lockup for this dedicated app
  const bLink = document.getElementById("brand-home-link");
  const bKicker = document.getElementById("brand-kicker");
  const bName = document.getElementById("brand-name");
  if (store.product === "apps") {
    if (bLink) bLink.setAttribute("href", "/Ajwine/app&guide");
    if (bKicker) bKicker.textContent = "Platform Directory";
    if (bName) bName.textContent = "Ei Apps & Guides";
  } else {
    if (bLink) bLink.setAttribute("href", "/Ajwine");
    if (bKicker) bKicker.textContent = "Ticketing & Deadlines";
    if (bName) bName.textContent = "Ei Ajwine";
  }

  // Nav items
  const nav = document.getElementById("sidebar-nav");
  if (nav) {
    if (store.product === "ajwine") {
      const myCnt = store.user ? active.filter((t) => t.assigned_to === store.user.name).length : 0;
      const groups = [
        {
          label: "Tickets",
          items: [
            { key: "overview", label: "Overview", ic: "home" },
            { key: "board", label: "Work Board", ic: "kanban", badge: active.length },
            {
              key: "backlog",
              label: "Backlog & Deadlines",
              ic: "inbox",
              badge: dlActionCnt || backlogCnt,
              alert: dlActionCnt > 0,
            },
            { key: "create", label: "New Ticket", ic: "plus" },
            { key: "track", label: "Track Ticket", ic: "search" },
          ],
        },
        {
          label: "Team",
          items: [
            { key: "insights", label: "Team & Insights", ic: "chart_bar" },
            { key: "workspace", label: "My Workspace", ic: "user", badge: myCnt || null },
          ],
        },
        {
          label: "System",
          items: [
            { key: "admin", label: "Admin Console", ic: "shield" },
            { key: "guide", label: "Guide & Tour", ic: "book_open" },
          ],
        },
      ];

      nav.innerHTML = groups
        .map(
          (g) => `
          <div class="ei-sb-section">${esc(g.label)}</div>
          ${g.items
            .map(
              (it) => `
              <button type="button" class="ei-nav-item ${store.page === it.key ? "active" : ""}" data-nav-aj="${it.key}">
                ${icon(it.ic, 16)}
                <span>${esc(it.label)}</span>
                ${it.badge ? `<span class="ei-nav-badge ${it.alert ? "alert" : ""}">${it.badge}</span>` : ""}
              </button>`
            )
            .join("")}`
        )
        .join("");

      nav.querySelectorAll("[data-nav-aj]").forEach((b) =>
        b.addEventListener("click", () => navigate("ajwine", b.getAttribute("data-nav-aj")))
      );
    } else {
      const pinCnt = dir.filter((d) => store.pinnedTools.has(d.title)).length;
      const items = [
        { key: "explore", label: "Explore Apps", ic: "grid", badge: dir.length },
        { key: "manuals", label: "Operating Guides", ic: "book_open" },
        { key: "finder", label: "Tool Finder", ic: "compass" },
        { key: "pinned", label: "Pinned Favorites", ic: "star", badge: pinCnt || null },
        { key: "playbook", label: "Playbook & Export", ic: "file_text" },
      ];
      nav.innerHTML = `
        <div class="ei-sb-section">Directory</div>
        ${items
          .map(
            (it) => `
            <button type="button" class="ei-nav-item apps ${store.dirPage === it.key ? "active" : ""}" data-nav-apps="${it.key}">
              ${icon(it.ic, 16)}
              <span>${esc(it.label)}</span>
              ${it.badge ? `<span class="ei-nav-badge">${it.badge}</span>` : ""}
            </button>`
          )
          .join("")}
      `;
      nav.querySelectorAll("[data-nav-apps]").forEach((b) =>
        b.addEventListener("click", () => navigate("apps", b.getAttribute("data-nav-apps")))
      );
    }
  }

  // Footer
  const foot = document.getElementById("sidebar-footer");
  if (foot) {
    if (store.product === "ajwine") {
      const u = store.user;
      foot.innerHTML = `
        ${
          u
            ? `<div class="ei-sb-user">
                <span class="ei-avatar lg" style="background:${avatarColor(u.name)}">${esc(avatarInitials(u.name))}</span>
                <div class="grow" style="overflow:hidden;">
                  <div style="font-weight:700; font-size:0.83rem; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(u.name)}</div>
                  <div class="small muted" style="white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(u.role)}</div>
                </div>
                <button type="button" class="ei-icon-btn sm" id="sb-logout-btn" title="Sign Out">${icon("logout", 14)}</button>
              </div>`
            : `<button type="button" class="ei-btn ei-btn-sm ei-btn-block" id="sb-signin-btn">${icon("login", 14)}<span>Sign In</span></button>`
        }
        <a class="ei-ext-app-link" href="/Ajwine/app&guide" target="_blank" rel="noopener">
          <span>${icon("grid", 14)} Ei Apps &amp; Guides</span>
          ${icon("external_link", 13)}
        </a>
      `;
      document.getElementById("sb-signin-btn")?.addEventListener("click", () => openLoginModal());
      document.getElementById("sb-logout-btn")?.addEventListener("click", () => {
        persistUser(null);
        toast("Signed out");
        renderAll();
      });
    } else {
      foot.innerHTML = `
        <div class="ei-sb-status">
          <span><span class="ei-live-dot"></span>Live Catalog</span>
          <span>${dir.length} platforms</span>
        </div>
        <a class="ei-ext-app-link" href="/Ajwine" target="_blank" rel="noopener">
          <span>${icon("kanban", 14)} Ei Ajwine Tickets</span>
          ${icon("external_link", 13)}
        </a>
      `;
    }
  }
}

// ============================================================
// TOPBAR, ACTIVE WORK TIMER & DEADLINE ALERTS (AJWINE ONLY)
// ============================================================
function renderHeaderTimers() {
  const timerSlot = document.getElementById("active-work-timer-slot");
  const alertSlot = document.getElementById("deadline-alert-slot");

  if (store.product === "apps") {
    if (timerSlot) timerSlot.innerHTML = "";
    if (alertSlot) alertSlot.innerHTML = "";
    return;
  }

  if (timerSlot) {
    const wt = store.workTimer;
    if (!wt) {
      timerSlot.innerHTML = "";
    } else {
      const elapsed = formatHMS(getWorkTimerElapsedSec());
      timerSlot.innerHTML = `
        <div class="ei-worktimer">
          ${wt.running ? `<span class="ei-rec-dot"></span>` : icon("pause", 12)}
          <span style="cursor:pointer;" id="hdr-wt-open" title="Open ${esc(wt.ticketId)}">${esc(wt.ticketId)} · <span data-live-worktimer>${elapsed}</span></span>
          <button type="button" class="ei-icon-btn sm" id="hdr-wt-toggle" title="${wt.running ? "Pause" : "Resume"}">${icon(wt.running ? "pause" : "play", 12)}</button>
          <button type="button" class="ei-btn ei-btn-xs ei-btn-primary" id="hdr-wt-stop">Log</button>
        </div>
      `;
      document.getElementById("hdr-wt-open")?.addEventListener("click", () => openTicketDrawer(wt.ticketId, "checklist"));
      document.getElementById("hdr-wt-toggle")?.addEventListener("click", () => {
        if (wt.running) pauseWorkTimer();
        else startWorkTimer(wt.ticketId);
        renderTicketDrawer();
      });
      document.getElementById("hdr-wt-stop")?.addEventListener("click", openStopWorkTimerModal);
    }
  }

  if (alertSlot && store.data) {
    const active = store.data.tickets.filter((t) => t.status !== "Done");
    const overdue = active.filter((t) => computeDeadlineInfo(t).bucket === "overdue").length;
    const proposed = active.filter((t) => t.deadline_status === "Proposed").length;
    const total = overdue + proposed;
    if (total > 0) {
      alertSlot.innerHTML = `
        <button type="button" class="ei-icon-btn ei-alert-btn" id="hdr-dl-alerts" title="${overdue} overdue · ${proposed} deadline proposal(s)">
          ${icon("bell", 17)}
          <span class="ei-alert-count">${total}</span>
        </button>
      `;
      document.getElementById("hdr-dl-alerts")?.addEventListener("click", () => {
        store.ui.backlogTab = proposed > 0 ? "queue" : "schedule";
        if (proposed > 0) store.ui.backlogFilter = "proposed_dl";
        navigate("ajwine", "backlog");
      });
    } else {
      alertSlot.innerHTML = "";
    }
  }
}

function renderTopbar() {
  const titleEl = document.getElementById("topbar-title");
  if (titleEl) {
    titleEl.textContent =
      store.product === "apps" ? APPS_TITLES[store.dirPage] || "Explore Apps" : AJWINE_TITLES[store.page] || "Overview";
  }

  const searchInp = document.getElementById("global-ticket-search");
  if (searchInp) {
    searchInp.placeholder =
      store.product === "apps"
        ? "Search Ei platforms, dashboards, or guides..."
        : "Search ticket by ID (EI-1001 or 1001), title, or email...";
  }

  const quickBtn = document.getElementById("btn-quick-create-top");
  if (quickBtn) quickBtn.classList.toggle("hidden", store.product === "apps");

  renderHeaderTimers();

  const uSlot = document.getElementById("topbar-user-slot");
  if (uSlot) {
    if (store.product === "apps") {
      uSlot.innerHTML = "";
    } else if (store.user) {
      uSlot.innerHTML = `
        <button type="button" class="ei-btn ei-btn-sm" id="top-user-btn" title="Open My Workspace">
          <span class="ei-avatar" style="background:${avatarColor(store.user.name)}; width:22px; height:22px;">${esc(avatarInitials(store.user.name))}</span>
          <span class="ei-hide-sm">${esc(store.user.name.split(" ")[0])}</span>
        </button>
      `;
      document.getElementById("top-user-btn")?.addEventListener("click", () => navigate("ajwine", "workspace"));
    } else {
      uSlot.innerHTML = `<button type="button" class="ei-btn ei-btn-sm" id="top-signin-btn">${icon("login", 14)}<span class="ei-hide-sm">Sign In</span></button>`;
      document.getElementById("top-signin-btn")?.addEventListener("click", () => openLoginModal());
    }
  }
}

// ============================================================
// GLOBAL ACTION RECEIPT BANNER
// ============================================================
function renderGlobalReceipt() {
  const slot = document.getElementById("global-receipt-slot");
  if (!slot) return;
  const r = store.receipt;
  if (!r) {
    slot.innerHTML = "";
    return;
  }
  const deliv = r.delivery_report || [];
  const sentCnt = deliv.filter((d) => d.status === "sent").length;

  slot.innerHTML = `
    <div class="ei-receipt">
      <div class="row-between">
        <div class="row" style="gap:12px;">
          <span style="color:var(--emerald);">${icon("check_circle", 22)}</span>
          <div>
            <div class="ei-receipt-title">${esc(r.title)}</div>
            <div class="small muted">${esc(r.subtitle || "")}</div>
          </div>
          ${
            r.ticket_id
              ? `<button type="button" class="ei-copy-id" id="rcpt-copy-id" title="Click to copy Ticket ID">
                  <span>${esc(r.ticket_id)}</span>${icon("copy", 14)}
                </button>`
              : ""
          }
        </div>
        <div class="row" style="gap:8px;">
          ${r.ticket_id ? `<button type="button" class="ei-btn ei-btn-xs ei-btn-primary" id="rcpt-open">Open ${esc(r.ticket_id)}</button>` : ""}
          ${r.ticket_id ? `<button type="button" class="ei-btn ei-btn-xs" id="rcpt-track">Track Status</button>` : ""}
          <button type="button" class="ei-icon-btn sm" id="rcpt-dismiss" title="Dismiss">${icon("close", 14)}</button>
        </div>
      </div>
      ${
        deliv.length
          ? `<details class="ei-details mt-12">
              <summary>${icon("mail", 14)}<span>Email Notification Receipt (${sentCnt} sent)</span><span class="chev">${icon("chevron_down", 14)}</span></summary>
              <div class="body mt-8">${renderDeliveryRowsHtml(deliv)}</div>
            </details>`
          : ""
      }
    </div>
  `;

  document.getElementById("rcpt-copy-id")?.addEventListener("click", () => copyText(r.ticket_id, `Copied Ticket ID ${r.ticket_id}`));
  document.getElementById("rcpt-open")?.addEventListener("click", () => openTicketDrawer(r.ticket_id));
  document.getElementById("rcpt-track")?.addEventListener("click", () => {
    store.trackQuery = r.ticket_id;
    navigate("ajwine", "track");
  });
  document.getElementById("rcpt-dismiss")?.addEventListener("click", () => {
    store.receipt = null;
    renderGlobalReceipt();
  });
}

// ============================================================
// DEDICATED SINGLE-APP SEARCH OMNIBOX (CMD+K / INSTANT SEARCH)
// ============================================================
function initOmnibox() {
  const input = document.getElementById("global-ticket-search");
  const dropdown = document.getElementById("omnibox-dropdown");
  const wrap = document.getElementById("omnibox-wrap");
  if (!input || !dropdown) return;

  function updateDropdown() {
    const q = input.value.trim();
    if (!q || !store.data) {
      dropdown.classList.add("hidden");
      dropdown.innerHTML = "";
      return;
    }

    if (store.product === "apps") {
      const dMatches = searchDirectoryClient(store.data.directory, q).slice(0, 8);
      if (!dMatches.length) {
        dropdown.innerHTML = `<div class="ei-omni-empty">No Ei platform matched "<b>${esc(q)}</b>".</div>`;
        dropdown.classList.remove("hidden");
        return;
      }
      dropdown.innerHTML = `
        <div class="ei-omni-group">Ei Platforms &amp; Guides (Enter to Open Top Match)</div>
        ${dMatches
          .map(
            (d, idx) => `
            <div class="ei-omni-item ${idx === 0 ? "active" : ""}" data-omni-tool="${idx}">
              ${icon(toolIconName(d), 16)}
              <div class="grow" style="min-width:0;">
                <div class="title">${esc(d.title)}</div>
                <div class="small muted">${esc(d.type)}</div>
              </div>
              <span class="chip">Guide / Launch</span>
            </div>`
          )
          .join("")}
      `;
      dropdown.classList.remove("hidden");
      dropdown.querySelectorAll("[data-omni-tool]").forEach((el) =>
        el.addEventListener("click", () => {
          const tool = dMatches[Number(el.getAttribute("data-omni-tool"))];
          dropdown.classList.add("hidden");
          input.value = "";
          if (tool) openToolQuickViewModal(tool);
        })
      );
      return;
    }

    // Ei Ajwine — Tickets ONLY
    const tMatches = searchTicketsClient(store.data.tickets, q).slice(0, 8);
    if (!tMatches.length) {
      dropdown.innerHTML = `<div class="ei-omni-empty">No ticket ID or keyword matched "<b>${esc(q)}</b>".</div>`;
      dropdown.classList.remove("hidden");
      return;
    }

    dropdown.innerHTML = `
      <div class="ei-omni-group">Tickets (Press Enter to Open Top Match)</div>
      ${tMatches
        .map(
          (t, i) => `
          <div class="ei-omni-item ${i === 0 ? "active" : ""}" data-omni-ticket="${esc(t.id)}">
            <span class="key-badge ${issueTypeTone(t.issue_type)}">${esc(t.id)}</span>
            <div class="grow" style="min-width:0;">
              <div class="title">${esc(t.summary)}</div>
              <div class="small muted">${esc(t.assigned_to)} · ${esc(t.team)}</div>
            </div>
            ${renderCountdownBadge(t, false)}
            <span class="pill ${statusTone(t.status)}">${esc(t.status)}</span>
          </div>`
        )
        .join("")}
    `;
    dropdown.classList.remove("hidden");

    dropdown.querySelectorAll("[data-omni-ticket]").forEach((el) =>
      el.addEventListener("click", () => {
        const tid = el.getAttribute("data-omni-ticket");
        dropdown.classList.add("hidden");
        input.value = "";
        openTicketDrawer(tid);
      })
    );
  }

  input.addEventListener("input", updateDropdown);
  input.addEventListener("focus", updateDropdown);
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      const q = input.value.trim();
      if (!q || !store.data) return;
      if (store.product === "apps") {
        const dMatches = searchDirectoryClient(store.data.directory, q);
        if (dMatches.length) {
          e.preventDefault();
          dropdown.classList.add("hidden");
          input.value = "";
          input.blur();
          openToolQuickViewModal(dMatches[0]);
        }
      } else {
        const tMatches = searchTicketsClient(store.data.tickets, q);
        if (tMatches.length) {
          e.preventDefault();
          dropdown.classList.add("hidden");
          input.value = "";
          input.blur();
          openTicketDrawer(tMatches[0].id);
        }
      }
    } else if (e.key === "Escape") {
      dropdown.classList.add("hidden");
      input.blur();
    }
  });

  document.addEventListener("click", (e) => {
    if (wrap && !wrap.contains(e.target)) dropdown.classList.add("hidden");
  });
}

// ============================================================
// MAIN VIEWPORT RENDERER
// ============================================================
function renderViewport() {
  const vp = document.getElementById("page-viewport");
  if (!vp || !store.data) return;

  if (store.product === "apps") {
    renderAppsView(vp);
  } else {
    const p = store.page;
    if (p === "overview") renderOverviewView(vp);
    else if (p === "board") renderWorkBoardView(vp);
    else if (p === "backlog") renderBacklogView(vp);
    else if (p === "create") renderCreateTicketView(vp);
    else if (p === "track") renderTrackTicketView(vp);
    else if (p === "insights") renderInsightsView(vp);
    else if (p === "workspace") renderMyWorkspaceView(vp);
    else if (p === "admin") renderAdminView(vp);
    else if (p === "guide") renderGuideView(vp);
    else renderOverviewView(vp);
  }

  vp.querySelectorAll("[data-open-tour]").forEach((b) =>
    b.addEventListener("click", () => openGuidedTourModal(Number(b.getAttribute("data-open-tour") || 0)))
  );
}

function renderAll() {
  renderSidebar();
  renderTopbar();
  renderGlobalReceipt();
  renderViewport();
  if (store.product === "ajwine" && store.openTicketId) renderTicketDrawer();
}

// ============================================================
// BOOTSTRAP & GLOBAL LISTENERS
// ============================================================
async function boot() {
  store.callbacks.renderAll = renderAll;
  store.callbacks.renderHeaderTimers = renderHeaderTimers;
  store.callbacks.openTicket = openTicketDrawer;
  store.callbacks.navigate = navigate;

  const setHtml = (id, h) => {
    const el = document.getElementById(id);
    if (el) el.innerHTML = h;
  };
  setHtml("omnibox-search-icon", icon("search", 16));
  setHtml("top-plus-icon", icon("plus", 15));
  setHtml("mobile-menu-btn", icon("menu", 18));
  setHtml("sidebar-close-mobile", icon("close", 17));

  const { qpTicket, qpTool, openTour } = parseInitialUrl();

  document.getElementById("brand-home-link")?.addEventListener("click", (e) => {
    e.preventDefault();
    if (store.product === "apps") navigate("apps", "explore");
    else navigate("ajwine", "overview");
  });
  document.getElementById("btn-theme-toggle")?.addEventListener("click", () => {
    applyTheme(store.theme === "dark" ? "light" : "dark");
  });
  document.getElementById("btn-quick-create-top")?.addEventListener("click", () => {
    if (store.data && store.product === "ajwine") openQuickCreateModal();
  });

  // Mobile sidebar
  document.getElementById("mobile-menu-btn")?.addEventListener("click", () => {
    document.getElementById("sidebar")?.classList.add("open");
    document.getElementById("sidebar-backdrop")?.classList.add("open");
  });
  document.getElementById("sidebar-close-mobile")?.addEventListener("click", closeMobileSidebar);
  document.getElementById("sidebar-backdrop")?.addEventListener("click", closeMobileSidebar);

  // Drawer & Modal backdrop clicks
  document.getElementById("drawer-backdrop")?.addEventListener("click", closeTicketDrawer);
  document.getElementById("modal-backdrop")?.addEventListener("click", (e) => {
    if (e.target.id === "modal-backdrop") closeModal();
  });

  // Global keyboard shortcuts (Cmd/Ctrl+K search, Esc close modal/drawer)
  document.addEventListener("keydown", (e) => {
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      const inp = document.getElementById("global-ticket-search");
      inp?.focus();
      inp?.select();
    } else if (e.key === "/" && !["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement?.tagName || "")) {
      e.preventDefault();
      document.getElementById("global-ticket-search")?.focus();
    } else if (e.key === "Escape") {
      if (!document.getElementById("modal-backdrop")?.classList.contains("hidden")) {
        closeModal();
      } else if (store.openTicketId) {
        closeTicketDrawer();
      }
    }
  });

  initOmnibox();

  try {
    const bootData = await api("/api/bootstrap");
    store.data = bootData;
    if (bootData.current_user) persistUser(bootData.current_user);

    // Pre-fill tool support ticket if opened from Ei Apps & Guides (?tab=create&tool=...)
    if (store.product === "ajwine" && qpTool) {
      const matchedTool = (bootData.directory || []).find(
        (d) => String(d.title || "").toLowerCase() === qpTool.toLowerCase()
      );
      if (matchedTool) store.prefillTool = matchedTool;
    }

    renderAll();

    if (store.product === "ajwine" && qpTicket) {
      const matched = bootData.tickets.find((t) => t.id.toLowerCase() === qpTicket.toLowerCase());
      if (matched) openTicketDrawer(matched.id);
    } else if (openTour) {
      openGuidedTourModal(0);
    }
  } catch (err) {
    const vp = document.getElementById("page-viewport");
    if (vp) {
      vp.innerHTML = `<div class="ei-card"><h3 style="color:var(--rose);">Failed to load workspace</h3><p class="mt-8 muted">${esc(err.message)}</p></div>`;
    }
  }

  // Start 1-second live timer updater for all deadline countdowns & active work stopwatches
  if (store.product === "ajwine") {
    setInterval(tickLiveTimers, 1000);
  }
}

boot();
