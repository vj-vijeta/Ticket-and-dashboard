/**
 * Ei Ajwine — Vidit Sahai's Structured 21-Point Video Creation Request Form
 * Phases: 01 Pre-Production (Brief, Format, Script & Reference), 02 Production, 03 Post-Production
 */
import { icon } from "./icons.js";
import { esc } from "./utils.js";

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

export function renderVideoRequestFormHtml(defaultDue = "") {
  return `
    <div class="vr-wrap stack" id="vr-form-root">
      <div class="vr-header">
        <div class="row-between">
          <div>
            <div class="vr-kicker">Ei · Educational Initiatives · Content Request (Plan · Script · Format)</div>
            <h3 style="margin-top:3px;">${icon("play", 16)} Video Creation Request — Vidit Sahai</h3>
          </div>
          <span class="pill tone-violet">21-Point Brief</span>
        </div>
        <div class="small muted mt-8">
          Tick all boxes that apply. <span class="req">*</span> = required. Anything left blank is <b>Vidit's call</b>. Attach script, references &amp; footage link below.
        </div>
      </div>

      <!-- PHASE 01 · PRE-PRODUCTION -->
      <div class="vr-phase">
        <div class="vr-phase-head">PHASE 01 · PRE-PRODUCTION (PLAN · SCRIPT · FORMAT)</div>

        <div class="vr-subhead">Brief</div>
        <div class="vr-grid">
          <div class="vr-item c-12">
            <div class="vr-q">01. Purpose &amp; audience <span class="req">*</span></div>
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

          <div class="vr-item c-12">
            <div class="vr-q">02. Video is about <span class="req">*</span></div>
            ${chkGroup("topic", ["Product", "Event", "Festival", "Marketing", "Themed"])}
            <div class="mt-8">
              <input type="text" class="ei-input" name="vr_topic_specify" placeholder="Specify (e.g. ASSET, Skill Book, Diwali Campaign)..." />
            </div>
          </div>

          <div class="vr-item c-6">
            <div class="vr-q">03. Video type</div>
            ${chkGroup("video_type", ["Social reel", "Demo video", "Course / lesson", "Ad film", "Internal comms", "Explainer", "Testimonial", "Event / webinar", "Other"])}
            <div class="mt-8">
              <input type="text" class="ei-input" name="vr_video_type_other" placeholder="Other video type..." />
            </div>
          </div>

          <div class="vr-item c-6">
            <div class="vr-q">04. Distribution channel</div>
            ${chkGroup("channel", ["WhatsApp", "Instagram", "YouTube", "Webinar", "Internal", "Vidit's call"])}
          </div>
        </div>

        <div class="vr-subhead">Format</div>
        <div class="vr-grid">
          <div class="vr-item c-6">
            <div class="vr-q">05. Length</div>
            ${chkGroup("length", ["Under 30 sec", "30–60 sec", "1–3 min", "3+ min", "Long format", "Vidit's call"])}
          </div>
          <div class="vr-item c-6">
            <div class="vr-q">06. Aspect ratio</div>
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
          <div class="vr-item c-12">
            <div class="vr-q">07. Script status <span class="req">*</span> <span class="small muted">(tick each stage as it's done)</span></div>
            ${chkGroup("script_status", ["Vidit to write", "Co-write", "Draft", "Final", "Locked"])}
            <div class="mt-8">
              <input type="text" class="ei-input" name="vr_script_approved_by" placeholder="Approved &amp; locked by: (name)" />
            </div>
          </div>

          <div class="vr-item c-6">
            <div class="vr-q">08. Must-say points <span class="small muted">(top 3 the video must land)</span></div>
            ${chkGroup("must_say", ["Shared", "None", "Vidit's call"])}
            <div class="mt-8">
              <input type="text" class="ei-input" name="vr_must_say_notes" placeholder="Optional: list key points..." />
            </div>
          </div>

          <div class="vr-item c-6">
            <div class="vr-q">09. Hook / opening line</div>
            ${chkGroup("hook", ["Provided", "Formal salutation", "No salutation", "Creative hook", "Opening line", "Vidit's call"])}
          </div>

          <div class="vr-item c-6">
            <div class="vr-q">10. Call to action</div>
            ${chkGroup("cta", ["Register", "Book demo", "Visit link", "WhatsApp us", "None", "Vidit's call"])}
            <div class="mt-8">
              <input type="text" class="ei-input" name="vr_cta_other" placeholder="Other CTA..." />
            </div>
          </div>

          <div class="vr-item c-6">
            <div class="vr-q">11. Facts &amp; claims verified <span class="req">*</span></div>
            ${chkGroup("facts_verified", ["Yes, source attached", "No data used"])}
          </div>

          <div class="vr-item c-6">
            <div class="vr-q">12. Tone</div>
            ${chkGroup("tone", ["Formal", "Conversational", "Energetic", "Emotional", "Other", "Vidit's call"])}
            <div class="mt-8">
              <input type="text" class="ei-input" name="vr_tone_other" placeholder="Other tone..." />
            </div>
          </div>

          <div class="vr-item c-6">
            <div class="vr-q">13. On-screen text / captions copy</div>
            ${chkGroup("captions", ["Provided", "Formal", "Creative", "Vidit's call"])}
          </div>

          <div class="vr-item c-12">
            <div class="vr-q">14. Reference video / link</div>
            ${chkGroup("reference", ["Reference shared", "None", "Vidit's call"])}
            <div class="mt-8">
              <input type="text" class="ei-input" name="vr_reference_keywords" placeholder="Paste reference link or describe in keywords..." />
            </div>
          </div>
        </div>
      </div>

      <!-- PHASE 02 · PRODUCTION -->
      <div class="vr-phase">
        <div class="vr-phase-head">PHASE 02 · PRODUCTION</div>
        <div class="vr-grid">
          <div class="vr-item c-6">
            <div class="vr-q">15. Shoot needed?</div>
            ${chkGroup("shoot", ["Yes", "No", "Vidit's call"])}
            <div class="mt-8">
              <input type="text" class="ei-input" name="vr_shoot_details" placeholder="Location · talent · date..." />
            </div>
          </div>

          <div class="vr-item c-6">
            <div class="vr-q">16. Audio</div>
            ${chkGroup("audio", ["Own VO", "Vidit's VO", "AI-cloned VO (Indian)", "AI-cloned VO (Foreign)", "No music", "Background music", "Vidit's call"])}
          </div>

          <div class="vr-item c-12">
            <div class="vr-q">17. Language</div>
            ${chkGroup("language", ["English", "Hindi", "Hinglish", "Regional", "Vidit's call"])}
            <div class="mt-8">
              <textarea class="ei-textarea" name="vr_keywords_notes" style="min-height:60px;" placeholder="Keywords / Notes for production..."></textarea>
            </div>
          </div>
        </div>
      </div>

      <!-- PHASE 03 · POST-PRODUCTION -->
      <div class="vr-phase">
        <div class="vr-phase-head">PHASE 03 · POST-PRODUCTION</div>
        <div class="vr-grid">
          <div class="vr-item c-6">
            <div class="vr-q">18. Edit scope</div>
            ${chkGroup("edit_scope", ["Full edit", "Light trim", "No edit", "Graphic heavy", "Vidit's call"])}
          </div>

          <div class="vr-item c-6">
            <div class="vr-q">19. Extras</div>
            ${chkGroup("extras", ["Subtitles", "Music", "End card", "Thumbnail", "Vidit's call"])}
          </div>

          <div class="vr-item c-6">
            <div class="vr-q">20. Final approver <span class="req">*</span></div>
            <input type="text" class="ei-input mb-8" name="vr_final_approver" placeholder="Final approver full name..." />
            ${chkGroup("approval_rounds", ["Round 1", "Round 2", "More rounds"])}
          </div>

          <div class="vr-item c-6">
            <div class="vr-q">21. Deadline <span class="req">*</span></div>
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
    </div>
  `;
}

export function collectAndValidateVideoRequestForm(container) {
  if (!container) return { ok: false, error: "Video request form not found." };

  const getChecks = (name) =>
    [...container.querySelectorAll(`input[name="vr_${name}"]:checked`)].map((el) => el.value);
  const getVal = (name) => (container.querySelector(`[name="vr_${name}"]`)?.value || "").trim();
  const orVidit = (arr) => (arr.length ? arr : ["Vidit's call"]);

  const audience = getChecks("audience");
  const purpose = getVal("purpose");
  if (!audience.length && !purpose) {
    return { ok: false, error: "01. Purpose & audience is required — tick at least one audience or enter Purpose." };
  }

  const topic = getChecks("topic");
  const topicSpecify = getVal("topic_specify");
  if (!topic.length && !topicSpecify) {
    return { ok: false, error: "02. Video is about is required — tick at least one option or specify." };
  }

  const scriptStatus = getChecks("script_status");
  if (!scriptStatus.length) {
    return { ok: false, error: "07. Script status is required — tick at least one script stage." };
  }

  const factsVerified = getChecks("facts_verified");
  if (!factsVerified.length) {
    return { ok: false, error: "11. Facts & claims verified is required — select 'Yes, source attached' or 'No data used'." };
  }

  const finalApprover = getVal("final_approver");
  if (!finalApprover) {
    return { ok: false, error: "20. Final approver name is required." };
  }

  const deadline = getVal("deadline");
  if (!deadline) {
    return { ok: false, error: "21. Deadline date is required." };
  }

  const data = {
    type: "vidit_video_request",
    title: "Video Creation Request",
    organization: "Ei · Educational Initiatives",
    category: "Content Request (Plan · Script · Format)",
    assignee: "Vidit Sahai",
    audience,
    audience_other: getVal("audience_other"),
    purpose,
    topic,
    topic_specify: topicSpecify,
    video_type: orVidit(getChecks("video_type")),
    video_type_other: getVal("video_type_other"),
    channel: orVidit(getChecks("channel")),
    length: orVidit(getChecks("length")),
    aspect_ratio: orVidit(getChecks("aspect_ratio")),
    script_status: scriptStatus,
    script_approved_by: getVal("script_approved_by"),
    must_say: orVidit(getChecks("must_say")),
    must_say_notes: getVal("must_say_notes"),
    hook: orVidit(getChecks("hook")),
    cta: orVidit(getChecks("cta")),
    cta_other: getVal("cta_other"),
    facts_verified: factsVerified,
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
    final_approver: finalApprover,
    approval_rounds: getChecks("approval_rounds"),
    deadline,
    delivered_on: getVal("delivered_on"),
  };

  const fmt = (arr, extra = "") => {
    const base = (arr || []).join(", ");
    return extra ? `${base}${base ? " — " : ""}${extra}` : base || "Vidit's call";
  };

  const formattedText = [
    "=== VIDEO CREATION REQUEST (Ei · Educational Initiatives) ===",
    "PHASE 01 · PRE-PRODUCTION",
    `01. Purpose & Audience: ${fmt(data.audience, [data.audience_other, data.purpose].filter(Boolean).join(" | "))}`,
    `02. Video Is About: ${fmt(data.topic, data.topic_specify)}`,
    `03. Video Type: ${fmt(data.video_type, data.video_type_other)}`,
    `04. Distribution Channel: ${fmt(data.channel)}`,
    `05. Length: ${fmt(data.length)}`,
    `06. Aspect Ratio: ${fmt(data.aspect_ratio)}`,
    `07. Script Status: ${fmt(data.script_status, data.script_approved_by ? `Approved & locked by: ${data.script_approved_by}` : "")}`,
    `08. Must-Say Points: ${fmt(data.must_say, data.must_say_notes)}`,
    `09. Hook / Opening Line: ${fmt(data.hook)}`,
    `10. Call to Action: ${fmt(data.cta, data.cta_other)}`,
    `11. Facts & Claims Verified: ${fmt(data.facts_verified)}`,
    `12. Tone: ${fmt(data.tone, data.tone_other)}`,
    `13. On-Screen Text / Captions: ${fmt(data.captions)}`,
    `14. Reference Video / Link: ${fmt(data.reference, data.reference_keywords)}`,
    "",
    "PHASE 02 · PRODUCTION",
    `15. Shoot Needed: ${fmt(data.shoot, data.shoot_details)}`,
    `16. Audio: ${fmt(data.audio)}`,
    `17. Language: ${fmt(data.language, data.keywords_notes)}`,
    "",
    "PHASE 03 · POST-PRODUCTION",
    `18. Edit Scope: ${fmt(data.edit_scope)}`,
    `19. Extras: ${fmt(data.extras)}`,
    `20. Final Approver: ${data.final_approver}${data.approval_rounds.length ? ` (${data.approval_rounds.join(", ")})` : ""}`,
    `21. Deadline: ${data.deadline}${data.delivered_on ? ` | Delivered On: ${data.delivered_on}` : ""}`,
  ].join("\n");

  return { ok: true, data, formattedText };
}

export function renderVideoRequestSummaryHtml(cf) {
  if (!cf || cf.type !== "vidit_video_request") return "";
  const fmt = (arr, extra = "") => {
    const base = Array.isArray(arr) ? arr.join(", ") : String(arr || "");
    return extra ? `${base}${base ? " — " : ""}${extra}` : base || "Vidit's call";
  };

  const rows = [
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
    ["15. Shoot Needed", fmt(cf.shoot, cf.shoot_details)],
    ["16. Audio", fmt(cf.audio)],
    ["17. Language & Notes", fmt(cf.language, cf.keywords_notes)],
    ["18. Edit Scope", fmt(cf.edit_scope)],
    ["19. Extras", fmt(cf.extras)],
    ["20. Final Approver", `${cf.final_approver || "-"}${cf.approval_rounds?.length ? ` (${cf.approval_rounds.join(", ")})` : ""}`],
    ["21. Deadline", `${cf.deadline || "-"}${cf.delivered_on ? ` · Delivered: ${cf.delivered_on}` : ""}`],
  ];

  return `
    <div class="ei-card tight" style="border-left:3px solid var(--violet);">
      <div class="row-between mb-12">
        <h4>${icon("play", 15)} Video Creation Request Brief (21 Points)</h4>
        <span class="pill tone-violet">Content Request</span>
      </div>
      <dl class="ei-kv">
        ${rows.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join("")}
      </dl>
    </div>
  `;
}
