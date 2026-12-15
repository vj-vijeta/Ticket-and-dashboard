/**
 * Ei Ajwine — Vidit Sahai's Structured 21-Point Video Creation Request Form
 * Phase = Category | Sub-category Selections = Live Ticket Checklist (Subtasks)
 */
import { icon } from "./icons.js";
import { esc } from "./utils.js";

export const VIDEO_PHASE_CATEGORIES = [
  { key: "ALL", label: "All Phases · Video Creation Request (01 · 02 · 03)", short: "All Phases" },
  { key: "PHASE_01", label: "PHASE 01 · PRE-PRODUCTION (PLAN · SCRIPT · FORMAT)", short: "Phase 01 · Pre-Production" },
  { key: "PHASE_02", label: "PHASE 02 · PRODUCTION", short: "Phase 02 · Production" },
  { key: "PHASE_03", label: "PHASE 03 · POST-PRODUCTION", short: "Phase 03 · Post-Production" },
];

export function isViditVideoRequest(assignee, issueType) {
  const it = String(issueType || "").trim().toLowerCase();
  const ass = String(assignee || "").trim().toLowerCase();
  return it === "video creation request" || (ass.includes("vidit") && it.includes("video"));
}

function chkGroup(name, options) {
  return `
    <div class="vr-checks">
      ${options
        .map(
          (opt) => `
          <label class="ei-check vr-chk">
            <input type="checkbox" name="vr_${esc(name)}" value="${esc(opt)}" />
            <span>${esc(opt)}</span>
          </label>`
        )
        .join("")}
    </div>
  `;
}

function subCatHeader(num, title, subKey, required = false, hint = "") {
  return `
    <div class="vr-q row-between" style="gap:8px;">
      <label class="ei-check" style="font-weight:700; color:var(--ink);">
        <input
          type="checkbox"
          class="vr-subcat-include"
          data-vr-subcat="${esc(subKey)}"
          checked
          ${required ? "disabled" : ""}
        />
        <span>${esc(num)}. ${esc(title)} ${required ? `<span class="req">*</span>` : ""}</span>
        ${hint ? `<span class="small muted" style="font-weight:400;">(${esc(hint)})</span>` : ""}
      </label>
      <span class="pill ${required ? "tone-rose" : "tone-slate"}" style="font-size:0.68rem;">${required ? "Required" : "Checklist Item"}</span>
    </div>
  `;
}

export function renderVideoRequestFormHtml(defaultDue = "", activePhase = "ALL") {
  const showP1 = activePhase === "ALL" || activePhase === "PHASE_01";
  const showP2 = activePhase === "ALL" || activePhase === "PHASE_02";
  const showP3 = activePhase === "ALL" || activePhase === "PHASE_03";

  return `
    <div class="vr-wrap stack" id="vr-form-root" data-active-phase="${esc(activePhase)}">
      <div class="vr-header">
        <div class="row-between">
          <div>
            <div class="vr-kicker">Ei · Educational Initiatives · Content Request (Plan · Script · Format)</div>
            <h3 style="margin-top:3px;">${icon("play", 16)} Video Creation Request — Vidit Sahai</h3>
          </div>
          <span class="pill tone-violet">Phase = Category · Sub-Categories = Checklist</span>
        </div>
        <div class="small muted mt-8">
          Select a <b>Phase (Category)</b> below, then tick all <b>Sub-category</b> boxes that apply. Every included sub-category selection is attached to the ticket as a checklist item. <span class="req">*</span> = required. Anything left blank is <b>Vidit's call</b>.
        </div>

        <!-- Phase (Category) Selector Pills -->
        <div class="ei-chips mt-12">
          ${VIDEO_PHASE_CATEGORIES.map(
            (ph) => `
            <button type="button" class="ei-chip-btn ${activePhase === ph.key ? "active" : ""}" data-vr-phase-pick="${esc(ph.key)}">
              ${esc(ph.short)}
            </button>`
          ).join("")}
        </div>
      </div>

      <!-- PHASE 01 · PRE-PRODUCTION -->
      <div class="vr-phase ${showP1 ? "" : "hidden"}" data-vr-phase-block="PHASE_01">
        <div class="vr-phase-head">CATEGORY · PHASE 01 · PRE-PRODUCTION (PLAN · SCRIPT · FORMAT)</div>

        <div class="vr-subhead">Brief</div>
        <div class="vr-grid">
          <div class="vr-item c-12" data-vr-card="01">
            ${subCatHeader("01", "Purpose & audience", "01", true)}
            ${chkGroup("audience", ["Principals", "Teachers", "Parents", "Students", "Internal", "Other"])}
            <div class="ei-form-grid mt-8">
              <div class="ei-field c-4">
                <input type="text" class="ei-input" name="vr_audience_other" placeholder="Other audience (if ticked)..." />
              </div>
              <div class="ei-field c-8">
                <input type="text" class="ei-input" name="vr_purpose" placeholder="Purpose: e.g. Drive registrations for ASSET 2026..." />
              </div>
            </div>
          </div>

          <div class="vr-item c-12" data-vr-card="02">
            ${subCatHeader("02", "Video is about", "02", true)}
            ${chkGroup("topic", ["Product", "Event", "Festival", "Marketing", "Themed"])}
            <div class="mt-8">
              <input type="text" class="ei-input" name="vr_topic_specify" placeholder="Specify (e.g. ASSET, Skill Book, Diwali Campaign)..." />
            </div>
          </div>

          <div class="vr-item c-6" data-vr-card="03">
            ${subCatHeader("03", "Video type", "03", false)}
            ${chkGroup("video_type", ["Social reel", "Demo video", "Course / lesson", "Ad film", "Internal comms", "Explainer", "Testimonial", "Event / webinar", "Other"])}
            <div class="mt-8">
              <input type="text" class="ei-input" name="vr_video_type_other" placeholder="Other video type..." />
            </div>
          </div>

          <div class="vr-item c-6" data-vr-card="04">
            ${subCatHeader("04", "Distribution channel", "04", false)}
            ${chkGroup("channel", ["WhatsApp", "Instagram", "YouTube", "Webinar", "Internal", "Vidit's call"])}
          </div>
        </div>

        <div class="vr-subhead">Format</div>
        <div class="vr-grid">
          <div class="vr-item c-6" data-vr-card="05">
            ${subCatHeader("05", "Length", "05", false)}
            ${chkGroup("length", ["Under 30 sec", "30–60 sec", "1–3 min", "3+ min", "Long format", "Vidit's call"])}
          </div>
          <div class="vr-item c-6" data-vr-card="06">
            ${subCatHeader("06", "Aspect ratio", "06", false)}
            ${chkGroup("aspect_ratio", [
              "9:16 Portrait (Reels, Shorts, Status)",
              "16:9 Landscape (YouTube, webinars, decks)",
              "1:1 Square (Feed posts)",
              "4:5 Vertical (Insta & LinkedIn feed)",
              "Multiple",
              "Vidit's call",
            ])}
          </div>
        </div>

        <div class="vr-subhead">Script &amp; Reference</div>
        <div class="vr-grid">
          <div class="vr-item c-12" data-vr-card="07">
            ${subCatHeader("07", "Script status", "07", true, "tick each stage as it's done")}
            ${chkGroup("script_status", ["Vidit to write", "Co-write", "Draft", "Final", "Locked"])}
            <div class="mt-8">
              <input type="text" class="ei-input" name="vr_script_approved_by" placeholder="Approved &amp; locked by: (name)" />
            </div>
          </div>

          <div class="vr-item c-6" data-vr-card="08">
            ${subCatHeader("08", "Must-say points", "08", false, "top 3 the video must land")}
            ${chkGroup("must_say", ["Shared", "None", "Vidit's call"])}
            <div class="mt-8">
              <input type="text" class="ei-input" name="vr_must_say_notes" placeholder="Optional: list top 3 points..." />
            </div>
          </div>

          <div class="vr-item c-6" data-vr-card="09">
            ${subCatHeader("09", "Hook / opening line", "09", false)}
            ${chkGroup("hook", ["Provided", "Formal salutation", "No salutation", "Creative hook", "Opening line", "Vidit's call"])}
          </div>

          <div class="vr-item c-6" data-vr-card="10">
            ${subCatHeader("10", "Call to action", "10", false)}
            ${chkGroup("cta", ["Register", "Book demo", "Visit link", "WhatsApp us", "None", "Vidit's call"])}
            <div class="mt-8">
              <input type="text" class="ei-input" name="vr_cta_other" placeholder="Other CTA..." />
            </div>
          </div>

          <div class="vr-item c-6" data-vr-card="11">
            ${subCatHeader("11", "Facts & claims verified", "11", true)}
            ${chkGroup("facts_verified", ["Yes, source attached", "No data used"])}
          </div>

          <div class="vr-item c-6" data-vr-card="12">
            ${subCatHeader("12", "Tone", "12", false)}
            ${chkGroup("tone", ["Formal", "Conversational", "Energetic", "Emotional", "Other", "Vidit's call"])}
            <div class="mt-8">
              <input type="text" class="ei-input" name="vr_tone_other" placeholder="Other tone..." />
            </div>
          </div>

          <div class="vr-item c-6" data-vr-card="13">
            ${subCatHeader("13", "On-screen text / captions copy", "13", false)}
            ${chkGroup("captions", ["Provided", "Formal", "Creative", "Vidit's call"])}
          </div>

          <div class="vr-item c-12" data-vr-card="14">
            ${subCatHeader("14", "Reference video / link", "14", false)}
            ${chkGroup("reference", ["Reference shared", "None", "Vidit's call"])}
            <div class="mt-8">
              <input type="text" class="ei-input" name="vr_reference_keywords" placeholder="Paste reference link or describe in keywords..." />
            </div>
          </div>
        </div>
      </div>

      <!-- PHASE 02 · PRODUCTION -->
      <div class="vr-phase ${showP2 ? "" : "hidden"}" data-vr-phase-block="PHASE_02">
        <div class="vr-phase-head">CATEGORY · PHASE 02 · PRODUCTION</div>
        <div class="vr-grid">
          <div class="vr-item c-6" data-vr-card="15">
            ${subCatHeader("15", "Shoot needed?", "15", false)}
            ${chkGroup("shoot", ["Yes", "No", "Vidit's call"])}
            <div class="mt-8">
              <input type="text" class="ei-input" name="vr_shoot_details" placeholder="Location · talent · date..." />
            </div>
          </div>

          <div class="vr-item c-6" data-vr-card="16">
            ${subCatHeader("16", "Audio", "16", false)}
            ${chkGroup("audio", ["Own VO", "Vidit's VO", "AI-cloned VO (Indian)", "AI-cloned VO (Foreign)", "No music", "Background music", "Vidit's call"])}
          </div>

          <div class="vr-item c-12" data-vr-card="17">
            ${subCatHeader("17", "Language & Keywords / Notes", "17", false)}
            ${chkGroup("language", ["English", "Hindi", "Hinglish", "Regional", "Vidit's call"])}
            <div class="mt-8">
              <textarea class="ei-textarea" name="vr_keywords_notes" style="min-height:60px;" placeholder="Keywords / Notes for production..."></textarea>
            </div>
          </div>
        </div>
      </div>

      <!-- PHASE 03 · POST-PRODUCTION -->
      <div class="vr-phase ${showP3 ? "" : "hidden"}" data-vr-phase-block="PHASE_03">
        <div class="vr-phase-head">CATEGORY · PHASE 03 · POST-PRODUCTION</div>
        <div class="vr-grid">
          <div class="vr-item c-6" data-vr-card="18">
            ${subCatHeader("18", "Edit scope", "18", false)}
            ${chkGroup("edit_scope", ["Full edit", "Light trim", "No edit", "Graphic heavy", "Vidit's call"])}
          </div>

          <div class="vr-item c-6" data-vr-card="19">
            ${subCatHeader("19", "Extras", "19", false)}
            ${chkGroup("extras", ["Subtitles", "Music", "End card", "Thumbnail", "Vidit's call"])}
          </div>

          <div class="vr-item c-6" data-vr-card="20">
            ${subCatHeader("20", "Final approver", "20", true)}
            <input type="text" class="ei-input mb-8" name="vr_final_approver" placeholder="Final approver full name..." />
            ${chkGroup("approval_rounds", ["Round 1", "Round 2", "More rounds"])}
          </div>

          <div class="vr-item c-6" data-vr-card="21">
            ${subCatHeader("21", "Deadline", "21", true)}
            <div class="ei-form-grid">
              <div class="ei-field c-6">
                <label class="ei-label">Target Date <span class="req">*</span></label>
                <input type="date" class="ei-input" id="vr-deadline-date" name="vr_deadline" value="${esc(defaultDue)}" />
              </div>
              <div class="ei-field c-6">
                <label class="ei-label">Delivered On (Optional)</label>
                <input type="date" class="ei-input" name="vr_delivered_on" />
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Live Sub-Category Checklist Summary -->
      <div class="ei-cascade-checklist" id="vr-live-checklist-box"></div>
    </div>
  `;
}

function readFormState(container) {
  const root = container?.querySelector("#vr-form-root");
  const activePhase = root?.getAttribute("data-active-phase") || "ALL";
  const getChecks = (name) =>
    [...(container?.querySelectorAll(`input[name="vr_${name}"]:checked`) || [])].map((el) => el.value);
  const getVal = (name) => (container?.querySelector(`[name="vr_${name}"]`)?.value || "").trim();
  const isIncluded = (key) => {
    const el = container?.querySelector(`input.vr-subcat-include[data-vr-subcat="${key}"]`);
    return el ? el.checked : true;
  };
  const orVidit = (arr) => (arr.length ? arr : ["Vidit's call"]);
  const fmt = (arr, extra = "") => {
    const base = (arr || []).join(", ");
    return extra ? `${base}${base ? " — " : ""}${extra}` : base || "Vidit's call";
  };

  const data = {
    type: "vidit_video_request",
    title: "Video Creation Request",
    organization: "Ei · Educational Initiatives",
    phase_category_key: activePhase,
    phase_category: VIDEO_PHASE_CATEGORIES.find((p) => p.key === activePhase)?.label || VIDEO_PHASE_CATEGORIES[0].label,
    category: VIDEO_PHASE_CATEGORIES.find((p) => p.key === activePhase)?.label || "Content Request (Plan · Script · Format)",
    assignee: "Vidit Sahai",
    audience: getChecks("audience"),
    audience_other: getVal("audience_other"),
    purpose: getVal("purpose"),
    topic: getChecks("topic"),
    topic_specify: getVal("topic_specify"),
    video_type: orVidit(getChecks("video_type")),
    video_type_other: getVal("video_type_other"),
    channel: orVidit(getChecks("channel")),
    length: orVidit(getChecks("length")),
    aspect_ratio: orVidit(getChecks("aspect_ratio")),
    script_status: getChecks("script_status"),
    script_approved_by: getVal("script_approved_by"),
    must_say: orVidit(getChecks("must_say")),
    must_say_notes: getVal("must_say_notes"),
    hook: orVidit(getChecks("hook")),
    cta: orVidit(getChecks("cta")),
    cta_other: getVal("cta_other"),
    facts_verified: getChecks("facts_verified"),
    tone: orVidit(getChecks("tone")),
    tone_other: getVal("tone_other"),
    captions: orVidit(getChecks("captions")),
    reference: orVidit(getChecks("reference")),
    reference_keywords: getVal("reference_keywords"),
    shoot: orVidit(getChecks("shoot")),
    shoot_details: getVal("shoot_details"),
    audio: orVidit(getChecks("audio")),
    language: orVidit(getChecks("language")),
    keywords_notes: getVal("keywords_notes"),
    edit_scope: orVidit(getChecks("edit_scope")),
    extras: orVidit(getChecks("extras")),
    final_approver: getVal("final_approver"),
    approval_rounds: getChecks("approval_rounds"),
    deadline: getVal("deadline"),
    delivered_on: getVal("delivered_on"),
  };

  const p1 = "PHASE 01 · PRE-PRODUCTION";
  const p2 = "PHASE 02 · PRODUCTION";
  const p3 = "PHASE 03 · POST-PRODUCTION";

  const showP1 = activePhase === "ALL" || activePhase === "PHASE_01";
  const showP2 = activePhase === "ALL" || activePhase === "PHASE_02";
  const showP3 = activePhase === "ALL" || activePhase === "PHASE_03";

  const checklistItems = [];
  const pushIf = (phaseOk, key, phaseTag, label, val) => {
    if (!phaseOk || !isIncluded(key)) return;
    checklistItems.push(`[${phaseTag}] ${label}: ${val}`);
  };

  pushIf(showP1, "01", p1, "01. Purpose & audience", fmt(data.audience, [data.audience_other, data.purpose].filter(Boolean).join(" | ")));
  pushIf(showP1, "02", p1, "02. Video is about", fmt(data.topic, data.topic_specify));
  pushIf(showP1, "03", p1, "03. Video type", fmt(data.video_type, data.video_type_other));
  pushIf(showP1, "04", p1, "04. Distribution channel", fmt(data.channel));
  pushIf(showP1, "05", p1, "05. Length", fmt(data.length));
  pushIf(showP1, "06", p1, "06. Aspect ratio", fmt(data.aspect_ratio));
  pushIf(showP1, "07", p1, "07. Script status", fmt(data.script_status, data.script_approved_by ? `Locked by: ${data.script_approved_by}` : ""));
  pushIf(showP1, "08", p1, "08. Must-say points", fmt(data.must_say, data.must_say_notes));
  pushIf(showP1, "09", p1, "09. Hook / opening line", fmt(data.hook));
  pushIf(showP1, "10", p1, "10. Call to action", fmt(data.cta, data.cta_other));
  pushIf(showP1, "11", p1, "11. Facts & claims verified", fmt(data.facts_verified));
  pushIf(showP1, "12", p1, "12. Tone", fmt(data.tone, data.tone_other));
  pushIf(showP1, "13", p1, "13. On-screen text / captions copy", fmt(data.captions));
  pushIf(showP1, "14", p1, "14. Reference video / link", fmt(data.reference, data.reference_keywords));

  pushIf(showP2, "15", p2, "15. Shoot needed?", fmt(data.shoot, data.shoot_details));
  pushIf(showP2, "16", p2, "16. Audio", fmt(data.audio));
  pushIf(showP2, "17", p2, "17. Language", fmt(data.language, data.keywords_notes));

  pushIf(showP3, "18", p3, "18. Edit scope", fmt(data.edit_scope));
  pushIf(showP3, "19", p3, "19. Extras", fmt(data.extras));
  pushIf(showP3, "20", p3, "20. Final approver", `${data.final_approver || "TBD"}${data.approval_rounds.length ? ` (${data.approval_rounds.join(", ")})` : ""}`);
  pushIf(showP3, "21", p3, "21. Deadline", `${data.deadline || "TBD"}${data.delivered_on ? ` · Delivered: ${data.delivered_on}` : ""}`);

  return { activePhase, showP1, showP2, showP3, data, checklistItems };
}

export function bindVideoRequestFormEvents(container, { onPhaseChange } = {}) {
  const root = container?.querySelector("#vr-form-root");
  if (!root) return;

  const refreshLiveChecklist = () => {
    const box = root.querySelector("#vr-live-checklist-box");
    if (!box) return;
    const { checklistItems, data } = readFormState(container);
    box.innerHTML = `
      <div class="row-between mb-8">
        <div class="row" style="gap:8px;">
          <strong style="font-size:0.85rem;">${icon("clipboard_check", 14)} Sub-Category Checklist Preview (${checklistItems.length} item${checklistItems.length === 1 ? "" : "s"})</strong>
          <span class="pill tone-teal">${esc(data.phase_category)}</span>
        </div>
        <span class="small muted">Untick any optional sub-category header above to exclude it</span>
      </div>
      <div class="small muted" style="max-height:160px; overflow-y:auto; display:flex; flex-direction:column; gap:4px;">
        ${checklistItems.map((ln) => `<div class="vr-preview-line">${esc(ln)}</div>`).join("")}
      </div>
    `;

    // Dim excluded sub-category cards visually
    root.querySelectorAll("input.vr-subcat-include").forEach((cb) => {
      const card = cb.closest(".vr-item");
      if (card) card.classList.toggle("vr-excluded", !cb.checked);
    });
  };

  const applyPhase = (phaseKey) => {
    root.setAttribute("data-active-phase", phaseKey);
    root.querySelectorAll("[data-vr-phase-pick]").forEach((btn) => {
      btn.classList.toggle("active", btn.getAttribute("data-vr-phase-pick") === phaseKey);
    });
    root.querySelectorAll("[data-vr-phase-block]").forEach((blk) => {
      const bk = blk.getAttribute("data-vr-phase-block");
      blk.classList.toggle("hidden", phaseKey !== "ALL" && phaseKey !== bk);
    });
    refreshLiveChecklist();
  };

  root.querySelectorAll("[data-vr-phase-pick]").forEach((btn) =>
    btn.addEventListener("click", () => {
      const pk = btn.getAttribute("data-vr-phase-pick");
      applyPhase(pk);
      onPhaseChange?.(pk);
    })
  );

  root.addEventListener("change", refreshLiveChecklist);
  root.addEventListener("input", refreshLiveChecklist);

  refreshLiveChecklist();
  return { applyPhase, refreshLiveChecklist };
}

export function collectAndValidateVideoRequestForm(container) {
  if (!container) return { ok: false, error: "Video request form not found." };
  const { showP1, showP3, data, checklistItems } = readFormState(container);

  if (showP1) {
    if (!data.audience.length && !data.purpose) {
      return { ok: false, error: "Phase 01 · 01. Purpose & audience is required — tick at least one audience or enter Purpose." };
    }
    if (!data.topic.length && !data.topic_specify) {
      return { ok: false, error: "Phase 01 · 02. Video is about is required — tick at least one option or specify." };
    }
    if (!data.script_status.length) {
      return { ok: false, error: "Phase 01 · 07. Script status is required — tick at least one script stage." };
    }
    if (!data.facts_verified.length) {
      return { ok: false, error: "Phase 01 · 11. Facts & claims verified is required — select 'Yes, source attached' or 'No data used'." };
    }
  }

  if (showP3) {
    if (!data.final_approver) {
      return { ok: false, error: "Phase 03 · 20. Final approver name is required." };
    }
    if (!data.deadline) {
      return { ok: false, error: "Phase 03 · 21. Deadline date is required." };
    }
  }

  data.checklist_items = checklistItems;

  const formattedText = [
    `=== VIDEO CREATION REQUEST · ${data.phase_category} ===`,
    "Organization: Ei · Educational Initiatives | Assignee: Vidit Sahai",
    "",
    ...checklistItems,
  ].join("\n");

  return { ok: true, data, checklistItems, formattedText };
}

export function renderVideoRequestSummaryHtml(cf) {
  if (!cf || cf.type !== "vidit_video_request") return "";
  const fmt = (arr, extra = "") => {
    const base = Array.isArray(arr) ? arr.join(", ") : String(arr || "");
    return extra ? `${base}${base ? " — " : ""}${extra}` : base || "Vidit's call";
  };

  const activePhase = cf.phase_category_key || "ALL";
  const showP1 = activePhase === "ALL" || activePhase === "PHASE_01";
  const showP2 = activePhase === "ALL" || activePhase === "PHASE_02";
  const showP3 = activePhase === "ALL" || activePhase === "PHASE_03";

  const sections = [];
  if (showP1) {
    sections.push({
      phase: "PHASE 01 · PRE-PRODUCTION (PLAN · SCRIPT · FORMAT)",
      rows: [
        ["01. Purpose & Audience", fmt(cf.audience, [cf.audience_other, cf.purpose].filter(Boolean).join(" | "))],
        ["02. Video Is About", fmt(cf.topic, cf.topic_specify)],
        ["03. Video Type", fmt(cf.video_type, cf.video_type_other)],
        ["04. Distribution Channel", fmt(cf.channel)],
        ["05. Length", fmt(cf.length)],
        ["06. Aspect Ratio", fmt(cf.aspect_ratio)],
        ["07. Script Status", fmt(cf.script_status, cf.script_approved_by ? `Locked by: ${cf.script_approved_by}` : "")],
        ["08. Must-Say Points", fmt(cf.must_say, cf.must_say_notes)],
        ["09. Hook / Opening Line", fmt(cf.hook)],
        ["10. Call to Action", fmt(cf.cta, cf.cta_other)],
        ["11. Facts & Claims Verified", fmt(cf.facts_verified)],
        ["12. Tone", fmt(cf.tone, cf.tone_other)],
        ["13. On-Screen Text / Captions", fmt(cf.captions)],
        ["14. Reference Video / Link", fmt(cf.reference, cf.reference_keywords)],
      ],
    });
  }
  if (showP2) {
    sections.push({
      phase: "PHASE 02 · PRODUCTION",
      rows: [
        ["15. Shoot Needed", fmt(cf.shoot, cf.shoot_details)],
        ["16. Audio", fmt(cf.audio)],
        ["17. Language & Notes", fmt(cf.language, cf.keywords_notes)],
      ],
    });
  }
  if (showP3) {
    sections.push({
      phase: "PHASE 03 · POST-PRODUCTION",
      rows: [
        ["18. Edit Scope", fmt(cf.edit_scope)],
        ["19. Extras", fmt(cf.extras)],
        ["20. Final Approver", `${cf.final_approver || "-"}${cf.approval_rounds?.length ? ` (${cf.approval_rounds.join(", ")})` : ""}`],
        ["21. Deadline", `${cf.deadline || "-"}${cf.delivered_on ? ` · Delivered: ${cf.delivered_on}` : ""}`],
      ],
    });
  }

  return `
    <div class="ei-card tight stack" style="border-left:3px solid var(--violet);">
      <div class="row-between">
        <h4>${icon("play", 15)} Video Creation Request Brief</h4>
        <span class="pill tone-violet">${esc(cf.phase_category || "Content Request")}</span>
      </div>
      ${sections
        .map(
          (sec) => `
          <div>
            <div class="vr-phase-head mb-8">${esc(sec.phase)}</div>
            <dl class="ei-kv">
              ${sec.rows.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join("")}
            </dl>
          </div>`
        )
        .join("")}
    </div>
  `;
}
