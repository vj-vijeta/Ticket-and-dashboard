/**
 * Ei Workspace — Product 2: Ei Apps & Guides (/app&guide)
 */
import { openToolQuickViewModal } from "./drawer.js";
import { icon, toolIconName } from "./icons.js";
import {
  categoryTone,
  downloadTextFile,
  esc,
  objectsToCsv,
  parseUsageSteps,
  renderPageHead,
  renderSectionHelp,
  renderStoryPointGuide,
  searchDirectoryClient,
  store,
  toggleManualStep,
  togglePinTool,
} from "./utils.js";

function isValidUrl(u) {
  return /^https?:\/\//i.test(String(u || "").trim());
}

function extractHost(u) {
  if (!isValidUrl(u)) return String(u || "Internal").trim() || "Internal";
  try {
    const p = new URL(u.trim());
    const path = p.pathname.replace(/\/$/, "");
    return path && path.length <= 18 ? `${p.host}${path}` : p.host;
  } catch {
    return u;
  }
}

function renderPlatformCardHtml(item, idx) {
  const valid = isValidUrl(item.url);
  const tone = categoryTone(item.type);
  const pinned = store.pinnedTools.has(item.title);
  const firstPara = String(item.description || "No overview provided.").split("\n\n")[0].trim();
  const shortDesc = firstPara.length > 130 ? firstPara.slice(0, 127).trimEnd() + "..." : firstPara;

  return `
    <div class="app-card ${tone}">
      <div class="row-between" style="align-items:flex-start;">
        <div class="row" style="gap:11px; align-items:flex-start; flex:1; min-width:0;">
          <div class="app-icon ${tone}">${icon(toolIconName(item), 20)}</div>
          <div class="grow">
            <div class="app-title">${esc(item.title)}</div>
            <div class="mt-8"><span class="pill ${tone}">${esc(item.type || "Platform")}</span></div>
          </div>
        </div>
        <button type="button" class="star-btn ${pinned ? "on" : ""}" data-pin-tool="${esc(item.title)}" title="${pinned ? "Unpin from Quick-Launch" : "Pin to Quick-Launch"}">
          ${icon("star", 17, pinned)}
        </button>
      </div>

      <div>
        <span class="host-pill">
          <span style="width:6px;height:6px;border-radius:50%;background:${valid ? "#10b981" : "#d97706"};flex-shrink:0;"></span>
          <span>${esc(extractHost(item.url))}</span>
        </span>
      </div>

      <p class="app-desc">${esc(shortDesc)}</p>

      <div class="row" style="gap:8px; margin-top:auto;">
        ${
          valid
            ? `<a class="ei-btn ei-btn-primary ei-btn-sm grow" style="justify-content:center;" href="${esc(item.url)}" target="_blank" rel="noopener">${icon("external_link", 13)}<span>Launch</span></a>`
            : `<button type="button" class="ei-btn ei-btn-sm grow" style="justify-content:center;" disabled>${icon("clock", 13)}<span>Upcoming</span></button>`
        }
        <button type="button" class="ei-btn ei-btn-sm" data-qv-idx="${idx}">${icon("book_open", 13)}<span>Guide</span></button>
      </div>
    </div>
  `;
}

export function renderAppsView(viewport) {
  const dir = store.data?.directory || [];
  const sub = store.dirPage || "explore";

  if (sub === "explore") renderExploreApps(viewport, dir);
  else if (sub === "manuals") renderOperatingManuals(viewport, dir);
  else if (sub === "finder") renderToolFinder(viewport, dir);
  else if (sub === "pinned") renderPinnedFavorites(viewport, dir);
  else if (sub === "playbook") renderPlaybookExport(viewport, dir);
  else renderExploreApps(viewport, dir);
}

// ============================================================
// 1. EXPLORE APPS
// ============================================================
function renderExploreApps(viewport, dir) {
  const appCnt = dir.filter((d) => d.type === "Application").length;
  const dashCnt = dir.filter((d) => d.type === "Internal Dashboard").length;
  const schCnt = dir.filter((d) => d.type === "Dashboard for School").length;
  const pinnedItems = dir.filter((d) => store.pinnedTools.has(d.title));

  const cats = [
    ["All", `All (${dir.length})`],
    ["Application", `Web Apps (${appCnt})`],
    ["Internal Dashboard", `Dashboards (${dashCnt})`],
    ["Dashboard for School", `School Portals (${schCnt})`],
    ["Content & Campaign", `Campaigns (${dir.filter((d) => d.type === "Content & Campaign").length})`],
    ["Pinned", `Pinned (${pinnedItems.length})`],
  ];

  const filtered = searchDirectoryClient(dir, store.ui.dirSearch, store.ui.dirCat, store.pinnedTools);

  viewport.innerHTML = `
    ${renderPageHead({
      iconName: "grid",
      tone: "tone-indigo",
      title: "Ei Apps & Guides",
      subtitle: "Central enterprise launchpad for live Ei web applications, executive dashboards, and partner school portals.",
      stats: [
        [dir.length, "Platforms"],
        [appCnt, "Web Apps"],
        [dashCnt, "Dashboards"],
        [schCnt, "School Portals"],
      ],
    })}

    ${renderSectionHelp("explore")}

    ${
      pinnedItems.length
        ? `<div class="ei-card tight mb-16" style="border-left:4px solid var(--amber);">
            <div class="row-between">
              <div class="row" style="gap:8px;">
                <span style="color:#f59e0b;">${icon("star", 16, true)}</span>
                <strong>Pinned Quick-Launch</strong>
                <span class="small muted">Your starred daily platforms</span>
              </div>
              <div class="row" style="gap:8px;">
                ${pinnedItems
                  .slice(0, 5)
                  .map((p) =>
                    isValidUrl(p.url)
                      ? `<a class="ei-btn ei-btn-xs" href="${esc(p.url)}" target="_blank" rel="noopener">${icon("external_link", 12)}<span>${esc(p.title.slice(0, 24))}</span></a>`
                      : `<span class="chip">${esc(p.title.slice(0, 22))}</span>`
                  )
                  .join("")}
              </div>
            </div>
          </div>`
        : ""
    }

    <div class="row-between mb-12">
      <div class="ei-search grow" style="max-width:520px;">
        ${icon("search", 15)}
        <input type="text" class="ei-input" id="dir-search-input" value="${esc(store.ui.dirSearch)}" placeholder="Search by platform name, domain, acronym (ATS, CRM, PAN, CEP, KLE)..." />
      </div>
      <div class="ei-seg">
        <button type="button" class="${store.ui.dirLayout === "grid" ? "active" : ""}" data-dir-layout="grid">${icon("grid", 13)}<span>Cards Grid</span></button>
        <button type="button" class="${store.ui.dirLayout === "table" ? "active" : ""}" data-dir-layout="table">${icon("list", 13)}<span>Compact Table</span></button>
      </div>
    </div>

    <div class="ei-chips mb-16">
      ${cats
        .map(
          ([val, lbl]) =>
            `<button type="button" class="ei-chip-btn ${store.ui.dirCat === val ? "active" : ""}" data-dir-cat="${esc(val)}">${esc(lbl)}</button>`
        )
        .join("")}
    </div>

    ${
      !filtered.length
        ? `<div class="ei-empty">${icon("search", 22)}<div>No platforms matched your current filter. Try another keyword or switch to <b>Tool Finder</b>.</div></div>`
        : store.ui.dirLayout === "table"
        ? `<div class="ei-table-wrap">
            <table class="ei-table">
              <thead><tr><th>Platform</th><th>Category</th><th>Overview</th><th>Status</th><th>Action</th></tr></thead>
              <tbody>
                ${filtered
                  .map((it, idx) => {
                    const valid = isValidUrl(it.url);
                    return `
                    <tr>
                      <td><b>${esc(it.title)}</b></td>
                      <td><span class="pill ${categoryTone(it.type)}">${esc(it.type)}</span></td>
                      <td class="small muted">${esc((it.description || "").split("\n")[0].slice(0, 115))}</td>
                      <td><span class="pill ${valid ? "tone-emerald" : "tone-amber"}">${valid ? "Live" : esc(it.url || "Upcoming")}</span></td>
                      <td class="nowrap">
                        <div class="row" style="gap:6px;">
                          ${valid ? `<a class="ei-btn ei-btn-xs ei-btn-primary" href="${esc(it.url)}" target="_blank" rel="noopener">Launch</a>` : ""}
                          <button type="button" class="ei-btn ei-btn-xs" data-qv-idx="${idx}">Guide</button>
                        </div>
                      </td>
                    </tr>`;
                  })
                  .join("")}
              </tbody>
            </table>
          </div>`
        : `<div class="grid-3">${filtered.map((it, idx) => renderPlatformCardHtml(it, idx)).join("")}</div>`
    }
  `;

  const sIn = document.getElementById("dir-search-input");
  sIn?.addEventListener("input", (e) => {
    const pos = e.target.selectionStart;
    store.ui.dirSearch = e.target.value;
    renderExploreApps(viewport, dir);
    const next = document.getElementById("dir-search-input");
    if (next) {
      next.focus();
      next.setSelectionRange(pos, pos);
    }
  });

  viewport.querySelectorAll("[data-dir-layout]").forEach((b) =>
    b.addEventListener("click", () => {
      store.ui.dirLayout = b.getAttribute("data-dir-layout");
      renderExploreApps(viewport, dir);
    })
  );

  viewport.querySelectorAll("[data-dir-cat]").forEach((b) =>
    b.addEventListener("click", () => {
      store.ui.dirCat = b.getAttribute("data-dir-cat");
      renderExploreApps(viewport, dir);
    })
  );

  viewport.querySelectorAll("[data-pin-tool]").forEach((b) =>
    b.addEventListener("click", () => {
      togglePinTool(b.getAttribute("data-pin-tool"));
      store.callbacks.renderAll();
    })
  );

  viewport.querySelectorAll("[data-qv-idx]").forEach((b) =>
    b.addEventListener("click", () => {
      const tool = filtered[Number(b.getAttribute("data-qv-idx"))];
      if (tool) openToolQuickViewModal(tool);
    })
  );
}

// ============================================================
// 2. OPERATING GUIDES
// ============================================================
function renderOperatingManuals(viewport, dir) {
  const filtered = searchDirectoryClient(dir, store.ui.manualSearch, store.ui.manualCat);
  if (filtered.length && (!store.selectedGuideTitle || !filtered.some((d) => d.title === store.selectedGuideTitle))) {
    store.selectedGuideTitle = filtered[0].title;
  }
  const currIdx = Math.max(0, filtered.findIndex((d) => d.title === store.selectedGuideTitle));
  const tool = filtered[currIdx] || null;
  const steps = tool ? parseUsageSteps(tool.usage) : [];
  const doneCnt = tool ? steps.filter((_, i) => store.checklistState[`${tool.title}::${i}`]).length : 0;
  const chkPct = steps.length ? Math.round((doneCnt / steps.length) * 100) : 0;
  const mTab = store.ui.manualTab || "steps";

  viewport.innerHTML = `
    ${renderPageHead({
      iconName: "book_open",
      tone: "tone-indigo",
      title: "Operating Guides",
      subtitle: "Step-by-step operating manuals, interactive onboarding checklists, and 1-click ticket escalation for every platform.",
      stats: [[dir.length, "Manuals"]],
    })}

    ${renderSectionHelp("manuals")}

    <div class="row mb-16" style="gap:10px;">
      <div class="ei-search grow">
        ${icon("search", 15)}
        <input type="text" class="ei-input" id="man-search" value="${esc(store.ui.manualSearch)}" placeholder="Search procedures across all manuals (e.g. filters, PAN, export, badges)..." />
      </div>
      <select class="ei-select" id="man-cat" style="width:220px;">
        ${["All Categories", "Application", "Internal Dashboard", "Dashboard for School", "Content & Campaign", "Other"]
          .map((c) => `<option value="${esc(c)}" ${store.ui.manualCat === c ? "selected" : ""}>${esc(c)}</option>`)
          .join("")}
      </select>
    </div>

    ${
      !tool
        ? `<div class="ei-empty">No operating guides matched your filter.</div>`
        : `
        <div style="display:grid; grid-template-columns: 290px minmax(0, 1fr); gap:18px;" class="man-split">
          <div class="ei-card tight">
            <div class="small muted mb-8"><b>Platforms (${filtered.length})</b></div>
            <div class="guide-list">
              ${filtered
                .map(
                  (d) => `
                  <button type="button" class="${d.title === tool.title ? "active" : ""}" data-pick-guide="${esc(d.title)}">
                    ${store.pinnedTools.has(d.title) ? `<span style="color:#f59e0b">${icon("star", 13, true)}</span>` : icon(toolIconName(d), 14)}
                    <span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${esc(d.title)}</span>
                  </button>`
                )
                .join("")}
            </div>
          </div>

          <div class="ei-card stack">
            <div class="row-between">
              <div class="row" style="gap:12px;">
                <div class="app-icon ${categoryTone(tool.type)}">${icon(toolIconName(tool), 22)}</div>
                <div>
                  <h2>${esc(tool.title)}</h2>
                  <div class="row mt-8" style="gap:6px;">
                    <span class="pill ${categoryTone(tool.type)}">${esc(tool.type)}</span>
                    <span class="pill ${isValidUrl(tool.url) ? "tone-emerald" : "tone-amber"}">${isValidUrl(tool.url) ? "Live Production" : "Upcoming"}</span>
                  </div>
                </div>
              </div>
              <div class="row" style="gap:8px;">
                <button type="button" class="ei-icon-btn" id="man-pin-btn" title="Pin / Unpin">
                  ${icon("star", 16, store.pinnedTools.has(tool.title))}
                </button>
                ${
                  isValidUrl(tool.url)
                    ? `<a class="ei-btn ei-btn-primary ei-btn-sm" href="${esc(tool.url)}" target="_blank" rel="noopener">${icon("external_link", 13)}<span>Launch</span></a>`
                    : ""
                }
              </div>
            </div>

            <div class="ei-tabs" style="margin-bottom:0;">
              <button type="button" class="ei-tab ${mTab === "steps" ? "active" : ""}" data-man-tab="steps">${icon("list", 14)}<span>How to Use (${steps.length} Steps)</span></button>
              <button type="button" class="ei-tab ${mTab === "checklist" ? "active" : ""}" data-man-tab="checklist">${icon("clipboard_check", 14)}<span>Onboarding Checklist</span><span class="count">${doneCnt}/${steps.length}</span></button>
              <button type="button" class="ei-tab ${mTab === "overview" ? "active" : ""}" data-man-tab="overview">${icon("file_text", 14)}<span>Overview &amp; Support</span></button>
            </div>

            ${
              mTab === "steps"
                ? `<div class="stack-sm">
                    ${steps
                      .map(
                        (s, i) => `
                        <div class="step-card">
                          <div class="h"><span class="step-num">${i + 1}</span><span>${esc(s.heading)}</span></div>
                          <div class="b">${esc(s.body)}</div>
                        </div>`
                      )
                      .join("")}
                  </div>`
                : mTab === "checklist"
                ? `<div class="stack">
                    <div>
                      <div class="ei-progress-label"><span>Onboarding Verification Progress</span><span>${doneCnt}/${steps.length} (${chkPct}%)</span></div>
                      <div class="ei-progress"><div style="width:${chkPct}%"></div></div>
                    </div>
                    <div class="stack-sm">
                      ${steps
                        .map((s, i) => {
                          const done = Boolean(store.checklistState[`${tool.title}::${i}`]);
                          return `
                            <label class="ei-subtask ${done ? "done" : ""}" style="cursor:pointer;">
                              <input type="checkbox" ${done ? "checked" : ""} data-man-chk="${i}" style="width:16px;height:16px;accent-color:var(--brand);" />
                              <span class="t"><b>Step ${i + 1}:</b> ${esc(s.heading)}</span>
                            </label>`;
                        })
                        .join("")}
                    </div>
                  </div>`
                : `<div class="stack">
                    <div style="white-space:pre-line; font-size:0.88rem; color:var(--ink-2);">${esc(tool.description || "")}</div>
                    <div class="ei-soft row-between">
                      <div>
                        <strong>Need Support or an Enhancement for ${esc(tool.title)}?</strong>
                        <div class="small muted">Opens a pre-filled ticket in Ei Ajwine with this platform attached.</div>
                      </div>
                      <button type="button" class="ei-btn ei-btn-primary ei-btn-sm" id="man-req-support">${icon("ticket", 14)}<span>Request Support</span></button>
                    </div>
                  </div>`
            }

            <div class="row-between" style="border-top:1px solid var(--border); padding-top:12px;">
              <button type="button" class="ei-btn ei-btn-sm" id="man-prev" ${currIdx <= 0 ? "disabled" : ""}>${icon("arrow_left", 13)}<span>Previous Guide</span></button>
              <span class="small muted">Guide ${currIdx + 1} of ${filtered.length}</span>
              <button type="button" class="ei-btn ei-btn-sm" id="man-next" ${currIdx >= filtered.length - 1 ? "disabled" : ""}><span>Next Guide</span>${icon("arrow_right", 13)}</button>
            </div>
          </div>
        </div>`
    }
  `;

  document.getElementById("man-search")?.addEventListener("input", (e) => {
    const pos = e.target.selectionStart;
    store.ui.manualSearch = e.target.value;
    renderOperatingManuals(viewport, dir);
    const next = document.getElementById("man-search");
    if (next) {
      next.focus();
      next.setSelectionRange(pos, pos);
    }
  });
  document.getElementById("man-cat")?.addEventListener("change", (e) => {
    store.ui.manualCat = e.target.value;
    renderOperatingManuals(viewport, dir);
  });
  viewport.querySelectorAll("[data-pick-guide]").forEach((b) =>
    b.addEventListener("click", () => {
      store.selectedGuideTitle = b.getAttribute("data-pick-guide");
      renderOperatingManuals(viewport, dir);
    })
  );
  viewport.querySelectorAll("[data-man-tab]").forEach((b) =>
    b.addEventListener("click", () => {
      store.ui.manualTab = b.getAttribute("data-man-tab");
      renderOperatingManuals(viewport, dir);
    })
  );
  viewport.querySelectorAll("[data-man-chk]").forEach((c) =>
    c.addEventListener("change", () => {
      toggleManualStep(tool.title, Number(c.getAttribute("data-man-chk")));
      renderOperatingManuals(viewport, dir);
    })
  );
  document.getElementById("man-pin-btn")?.addEventListener("click", () => {
    togglePinTool(tool.title);
    store.callbacks.renderAll();
  });
  document.getElementById("man-req-support")?.addEventListener("click", () => {
    store.prefillTool = tool;
    store.callbacks.navigate("ajwine", "create");
  });
  document.getElementById("man-prev")?.addEventListener("click", () => {
    if (currIdx > 0) {
      store.selectedGuideTitle = filtered[currIdx - 1].title;
      renderOperatingManuals(viewport, dir);
    }
  });
  document.getElementById("man-next")?.addEventListener("click", () => {
    if (currIdx < filtered.length - 1) {
      store.selectedGuideTitle = filtered[currIdx + 1].title;
      renderOperatingManuals(viewport, dir);
    }
  });
}

// ============================================================
// 3. TOOL FINDER
// ============================================================
function renderToolFinder(viewport, dir) {
  const cases = store.data?.guide?.tool_use_cases || [];
  const dirByLow = Object.fromEntries(dir.map((d) => [String(d.title || "").toLowerCase(), d]));
  const q = store.ui.finderSearch.trim().toLowerCase();
  const aud = store.ui.finderAudience;

  const matched = cases.filter((row) => {
    if (aud !== "All" && row.audience !== aud) return false;
    if (!q) return true;
    return `${row.scenario} ${row.audience} ${row.tool_match}`.toLowerCase().includes(q);
  });

  const audiences = ["All", "Leadership & Sales", "ATS & Schools", "Marketing & Events", "Students & Educators"];

  viewport.innerHTML = `
    ${renderPageHead({
      iconName: "compass",
      tone: "tone-orange",
      title: "Which Ei Tool Do I Need?",
      subtitle: "Describe your operational goal in plain language to jump straight to the right Ei platform and its manual.",
      stats: [[cases.length, "Scenarios"]],
    })}

    <div class="ei-search mb-12" style="max-width:540px;">
      ${icon("search", 15)}
      <input type="text" class="ei-input" id="tf-search" value="${esc(store.ui.finderSearch)}" placeholder="Describe your task (e.g., send badges, verify PAN, school revenue, field visits, leads)..." />
    </div>

    <div class="ei-chips mb-16">
      ${audiences
        .map(
          (a) =>
            `<button type="button" class="ei-chip-btn ${aud === a ? "active" : ""}" data-tf-aud="${esc(a)}">${esc(a === "All" ? "All Teams" : a)}</button>`
        )
        .join("")}
    </div>

    ${
      !matched.length
        ? `<div class="ei-empty">No scenario matched "${esc(store.ui.finderSearch)}". Switch to <b>Explore Apps</b> for full catalog search.</div>`
        : `<div class="grid-2">
            ${matched
              .map((row) => {
                const tool = dirByLow[String(row.tool_match || "").toLowerCase()];
                const valid = tool && isValidUrl(tool.url);
                return `
                  <div class="ei-card tight stack-sm">
                    <div class="row" style="gap:12px; align-items:flex-start;">
                      <div class="app-icon tone-orange">${icon(row.svg || "compass", 20)}</div>
                      <div class="grow">
                        <h4>${esc(row.scenario)}</h4>
                        <div class="row mt-8" style="gap:6px;">
                          <span class="pill tone-teal">${icon("arrow_right", 11)}<span>${esc(row.tool_match)}</span></span>
                          <span class="pill tone-slate">${esc(row.audience)}</span>
                        </div>
                      </div>
                    </div>
                    <div class="row mt-8" style="gap:8px;">
                      ${
                        valid
                          ? `<a class="ei-btn ei-btn-primary ei-btn-sm grow" style="justify-content:center;" href="${esc(tool.url)}" target="_blank" rel="noopener">${icon("external_link", 13)}<span>Launch</span></a>`
                          : `<button type="button" class="ei-btn ei-btn-sm grow" disabled>Upcoming</button>`
                      }
                      ${
                        tool
                          ? `<button type="button" class="ei-btn ei-btn-sm" data-tf-guide="${esc(tool.title)}">${icon("book_open", 13)}<span>Read Guide</span></button>`
                          : ""
                      }
                    </div>
                  </div>`;
              })
              .join("")}
          </div>`
    }
  `;

  document.getElementById("tf-search")?.addEventListener("input", (e) => {
    const pos = e.target.selectionStart;
    store.ui.finderSearch = e.target.value;
    renderToolFinder(viewport, dir);
    const next = document.getElementById("tf-search");
    if (next) {
      next.focus();
      next.setSelectionRange(pos, pos);
    }
  });
  viewport.querySelectorAll("[data-tf-aud]").forEach((b) =>
    b.addEventListener("click", () => {
      store.ui.finderAudience = b.getAttribute("data-tf-aud");
      renderToolFinder(viewport, dir);
    })
  );
  viewport.querySelectorAll("[data-tf-guide]").forEach((b) =>
    b.addEventListener("click", () => {
      store.selectedGuideTitle = b.getAttribute("data-tf-guide");
      store.callbacks.navigate("apps", "manuals");
    })
  );
}

// ============================================================
// 4. PINNED FAVORITES
// ============================================================
function renderPinnedFavorites(viewport, dir) {
  const pinned = dir.filter((d) => store.pinnedTools.has(d.title));

  viewport.innerHTML = `
    ${renderPageHead({
      iconName: "star",
      tone: "tone-amber",
      title: "Pinned Favorites",
      subtitle: "Your personal quick-launch deck for the Ei platforms and dashboards you open every day.",
      stats: [
        [pinned.length, "Pinned"],
        [dir.length, "Total Catalog"],
      ],
    })}

    ${
      !pinned.length
        ? `<div class="ei-card stack">
            <h3>Build Your Daily Launchpad</h3>
            <p class="muted">Click any platform below or click the star icon on any card in <b>Explore Apps</b> to bookmark it here.</p>
            <div class="grid-3">
              ${dir
                .slice(0, 6)
                .map(
                  (d) =>
                    `<button type="button" class="ei-btn" data-pin-tool="${esc(d.title)}">${icon("star", 14)}<span>Pin ${esc(d.title.slice(0, 26))}</span></button>`
                )
                .join("")}
            </div>
          </div>`
        : `<div class="grid-3">${pinned.map((it, idx) => renderPlatformCardHtml(it, idx)).join("")}</div>`
    }
  `;

  viewport.querySelectorAll("[data-pin-tool]").forEach((b) =>
    b.addEventListener("click", () => {
      togglePinTool(b.getAttribute("data-pin-tool"));
      store.callbacks.renderAll();
    })
  );
  viewport.querySelectorAll("[data-qv-idx]").forEach((b) =>
    b.addEventListener("click", () => {
      const tool = pinned[Number(b.getAttribute("data-qv-idx"))];
      if (tool) openToolQuickViewModal(tool);
    })
  );
}

// ============================================================
// 5. PLAYBOOK & DIRECTORY EXPORT
// ============================================================
function renderPlaybookExport(viewport, dir) {
  viewport.innerHTML = `
    ${renderPageHead({
      iconName: "file_text",
      tone: "tone-violet",
      title: "Playbook & Catalog Export",
      subtitle: "Workspace architecture standards, Fibonacci story-point guide, and clean CSV/JSON catalog downloads.",
    })}

    <div class="grid-2 mb-16">
      <div class="ei-card stack">
        <h3>Two-Product Workspace Architecture</h3>
        <ul style="margin:0; padding-left:18px; color:var(--ink-2); display:flex; flex-direction:column; gap:8px;">
          <li><b>Ei Ajwine Workspace (<code>/</code>)</b>: Ticket intake with mandatory deadlines, live countdown &amp; work timers, deadline acceptance/proposal workflow, drag-and-drop Kanban, Backlog grooming, Team Capacity, and Admin Governance.</li>
          <li><b>Ei Apps &amp; Guides (<code>/app&amp;guide</code>)</b>: Enterprise directory for all ${dir.length} live Ei web applications, internal dashboards, school portals, and step-by-step operating manuals.</li>
          <li><b>1-Click Escalation</b>: Open any platform's Guide and click <i>Request Support</i> to create a pre-filled Ajwine ticket automatically.</li>
        </ul>
        <div>
          <button type="button" class="ei-btn ei-btn-primary" id="pb-go-ajwine">${icon("kanban", 15)}<span>Open Ajwine Work Board</span></button>
        </div>
      </div>

      <div class="ei-card stack">
        <h3>Export Live Platform Catalog (${dir.length} Platforms)</h3>
        <p class="muted">Download all registered platforms, live URLs, descriptions, and operating guides for onboarding decks or governance archives.</p>
        <div class="row" style="gap:10px;">
          <button type="button" class="ei-btn ei-btn-primary" id="pb-dl-csv">${icon("download", 15)}<span>Download Catalog CSV</span></button>
          <button type="button" class="ei-btn" id="pb-dl-json">${icon("download", 15)}<span>Download Catalog JSON</span></button>
        </div>
      </div>
    </div>

    ${renderStoryPointGuide(true)}
  `;

  document.getElementById("pb-go-ajwine")?.addEventListener("click", () => store.callbacks.navigate("ajwine", "board"));
  document.getElementById("pb-dl-csv")?.addEventListener("click", () => {
    downloadTextFile("ei_apps_and_guides_directory.csv", objectsToCsv(dir), "text/csv;charset=utf-8");
  });
  document.getElementById("pb-dl-json")?.addEventListener("click", () => {
    downloadTextFile("ei_apps_and_guides_directory.json", JSON.stringify(dir, null, 2), "application/json;charset=utf-8");
  });
}
