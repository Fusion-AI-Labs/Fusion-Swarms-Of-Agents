import { createStore } from "/js/AlpineStore.js";

const model = {
  activeDashboard: null,
  surfaces: [],
  zones: {},
  dataModel: {},
  loading: false,
  error: null,

  init() {
    // Listen for genui_update socket events
    document.addEventListener("genui-dashboard-update", (e) => {
      this.setDashboard(e.detail);
    });
  },

  setDashboard(dashboard) {
    if (!dashboard) return;
    this.activeDashboard = dashboard;
    this.surfaces = dashboard.surfaces || [];
    this.dataModel = dashboard.data_model || {};
    this.loading = false;
    this.error = null;
    // Organize surfaces by zone
    this._organizeZones();
  },

  _organizeZones() {
    const z = { hero: [], metrics: [], insights: [], content: [], media: [], resources: [], tags: [] };
    for (const surface of this.surfaces) {
      const zone = surface.zone || "content";
      if (!z[zone]) z[zone] = [];
      z[zone].push(surface);
    }
    // Sort each zone by order
    for (const key of Object.keys(z)) {
      z[key].sort((a, b) => (a.order || 0) - (b.order || 0));
    }
    this.zones = z;
  },

  get gridTemplate() {
    if (!this.activeDashboard) return "";
    const strategy = this.activeDashboard.layout_strategy || "card_mosaic";
    return this._getGridForStrategy(strategy);
  },

  _getGridForStrategy(strategy) {
    const grids = {
      hero_flow: "grid-template-rows: auto 1fr auto; grid-template-columns: 1fr 1fr;",
      metrics_first: "grid-template-rows: auto 1fr auto; grid-template-columns: 1fr 1fr 1fr;",
      media_rich: "grid-template-rows: auto 1fr auto; grid-template-columns: 2fr 1fr;",
      data_dense: "grid-template-rows: auto 1fr auto; grid-template-columns: 1fr 1fr 1fr 1fr;",
      narrative_flow: "grid-template-rows: auto auto 1fr auto; grid-template-columns: 1fr;",
      comparison_grid: "grid-template-rows: auto 1fr auto; grid-template-columns: 1fr 1fr;",
      timeline_view: "grid-template-rows: auto 1fr auto; grid-template-columns: 1fr;",
      card_mosaic: "grid-template-rows: auto; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));",
      split_panel: "grid-template-rows: auto 1fr auto; grid-template-columns: 1fr 1fr;",
      full_bleed: "grid-template-rows: auto auto auto; grid-template-columns: 1fr;",
    };
    return grids[strategy] || grids.card_mosaic;
  },

  renderComponent(surface) {
    if (!surface || !surface.component_type) return "<div class='genui-empty'>No component</div>";
    const type = surface.component_type;
    const props = surface.props || {};
    const renderer = COMPONENT_RENDERERS[type];
    if (renderer) return renderer(props, surface);
    return defaultRenderer(type, props);
  },

  clear() {
    this.activeDashboard = null;
    this.surfaces = [];
    this.zones = {};
    this.dataModel = {};
    this.loading = false;
    this.error = null;
  },

  get hasDashboard() {
    return this.activeDashboard !== null && this.surfaces.length > 0;
  },

  get surfaceCount() {
    return this.surfaces.length;
  },

  get uniqueTypes() {
    return [...new Set(this.surfaces.map(s => s.component_type))];
  },
};

// ── Component Renderers ─────────────────────────────────────────
function esc(s) { return String(s || "").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;"); }

function defaultRenderer(type, props) {
  const title = esc(props.title || type.replace(/_/g, " "));
  const content = esc(props.content || props.text || props.description || "");
  return `<div class="genui-card genui-${type}"><div class="genui-card-title">${title}</div><div class="genui-card-body">${content}</div></div>`;
}

const COMPONENT_RENDERERS = {
  // ── News ──
  news_card: (p) => `<div class="genui-card genui-news-card"><div class="genui-card-badge">NEWS</div><div class="genui-card-title">${esc(p.title||"")}</div><div class="genui-card-body">${esc(p.summary||p.content||"")}</div>${p.source?`<div class="genui-card-footer">${esc(p.source)}</div>`:""}</div>`,
  news_hero: (p) => `<div class="genui-hero genui-news-hero"><div class="genui-hero-title">${esc(p.title||"")}</div><div class="genui-hero-subtitle">${esc(p.subtitle||p.content||"")}</div></div>`,
  breaking_banner: (p) => `<div class="genui-banner genui-breaking"><span class="genui-banner-icon">&#9888;</span><span>${esc(p.title||p.text||"Breaking")}</span></div>`,
  source_card: (p) => `<div class="genui-card genui-source-card"><div class="genui-card-title">${esc(p.name||p.title||"")}</div><div class="genui-card-body">${esc(p.url||"")}</div></div>`,
  news_grid: (p) => { const items=(p.items||[]).slice(0,6).map(i=>`<div class="genui-grid-item"><strong>${esc(i.title||"")}</strong><p>${esc(i.summary||"")}</p></div>`).join(""); return `<div class="genui-grid genui-news-grid">${items||"No items"}</div>`; },
  news_timeline: (p) => { const items=(p.items||[]).map(i=>`<div class="genui-timeline-item"><div class="genui-timeline-dot"></div><div class="genui-timeline-content"><strong>${esc(i.date||"")}</strong><p>${esc(i.title||i.text||"")}</p></div></div>`).join(""); return `<div class="genui-timeline">${items||"No events"}</div>`; },

  // ── Media ──
  image_card: (p) => `<div class="genui-card genui-image-card">${p.src?`<img src="${esc(p.src)}" alt="${esc(p.alt||"")}" class="genui-img"/>`:""}<div class="genui-card-title">${esc(p.title||p.caption||"")}</div></div>`,
  image_gallery: (p) => { const imgs=(p.images||[]).slice(0,8).map(i=>`<div class="genui-gallery-item"><img src="${esc(i.src||i)}" alt="${esc(i.alt||"")}"/></div>`).join(""); return `<div class="genui-gallery">${imgs||"No images"}</div>`; },
  video_embed: (p) => `<div class="genui-card genui-video"><div class="genui-card-title">${esc(p.title||"Video")}</div><div class="genui-video-placeholder">${esc(p.url||"No URL")}</div></div>`,
  audio_player: (p) => `<div class="genui-card genui-audio"><div class="genui-card-title">${esc(p.title||"Audio")}</div><div class="genui-audio-controls">&#9654; ${esc(p.duration||"")}</div></div>`,
  media_carousel: (p) => `<div class="genui-carousel"><div class="genui-card-title">${esc(p.title||"Media")}</div><div class="genui-carousel-track">${(p.items||[]).slice(0,5).map(i=>`<div class="genui-carousel-slide">${esc(i.title||i)}</div>`).join("")}</div></div>`,
  media_grid: (p) => { const items=(p.items||[]).slice(0,6).map(i=>`<div class="genui-grid-item">${esc(i.title||i)}</div>`).join(""); return `<div class="genui-grid genui-media-grid">${items||"No items"}</div>`; },

  // ── Data ──
  metrics_card: (p) => { const metrics=(p.metrics||[]).slice(0,6).map(m=>`<div class="genui-metric"><div class="genui-metric-value">${esc(m.value||"0")}</div><div class="genui-metric-label">${esc(m.label||"")}</div></div>`).join(""); return `<div class="genui-metrics-card">${metrics||"No metrics"}</div>`; },
  stat_card: (p) => `<div class="genui-stat-card"><div class="genui-stat-value">${esc(p.value||"0")}</div><div class="genui-stat-label">${esc(p.label||"")}</div>${p.trend?`<div class="genui-stat-trend genui-trend-${p.trend>0?"up":"down"}">${p.trend>0?"+":""}${esc(p.trend)}%</div>`:""}</div>`,
  data_table: (p) => { const headers=(p.headers||[]).map(h=>`<th>${esc(h)}</th>`).join(""); const rows=(p.rows||[]).slice(0,20).map(r=>`<tr>${(Array.isArray(r)?r:[r]).map(c=>`<td>${esc(c)}</td>`).join("")}</tr>`).join(""); return `<div class="genui-table-wrap"><table class="genui-table"><thead><tr>${headers}</tr></thead><tbody>${rows}</tbody></table></div>`; },
  bar_chart: (p) => { const items=(p.items||p.data||[]).slice(0,10).map(i=>{const pct=Math.min(100,Math.max(0,Number(i.value)||0));return`<div class="genui-bar-row"><span class="genui-bar-label">${esc(i.label||"")}</span><div class="genui-bar-track"><div class="genui-bar-fill" style="width:${pct}%"></div></div><span class="genui-bar-value">${esc(i.value||0)}</span></div>`;}).join(""); return `<div class="genui-card genui-bar-chart"><div class="genui-card-title">${esc(p.title||"Chart")}</div>${items}</div>`; },
  line_chart: (p) => `<div class="genui-card genui-line-chart"><div class="genui-card-title">${esc(p.title||"Trend")}</div><div class="genui-chart-placeholder">Line chart: ${(p.data||[]).length} data points</div></div>`,
  pie_chart: (p) => `<div class="genui-card genui-pie-chart"><div class="genui-card-title">${esc(p.title||"Distribution")}</div><div class="genui-chart-placeholder">Pie chart: ${(p.segments||[]).length} segments</div></div>`,
  progress_tracker: (p) => `<div class="genui-card genui-progress"><div class="genui-card-title">${esc(p.title||"Progress")}</div><div class="genui-progress-bar"><div class="genui-progress-fill" style="width:${Math.min(100,Number(p.value||0))}%"></div></div><div class="genui-progress-label">${esc(p.value||0)}%</div></div>`,

  // ── Lists ──
  bullet_list: (p) => `<div class="genui-card genui-list"><div class="genui-card-title">${esc(p.title||"")}</div><ul>${(p.items||[]).map(i=>`<li>${esc(typeof i==="string"?i:i.text||"")}</li>`).join("")}</ul></div>`,
  numbered_list: (p) => `<div class="genui-card genui-list"><div class="genui-card-title">${esc(p.title||"")}</div><ol>${(p.items||[]).map(i=>`<li>${esc(typeof i==="string"?i:i.text||"")}</li>`).join("")}</ol></div>`,
  check_list: (p) => `<div class="genui-card genui-checklist"><div class="genui-card-title">${esc(p.title||"")}</div>${(p.items||[]).map(i=>`<div class="genui-check-item"><span class="genui-check ${i.checked?"checked":""}"></span>${esc(typeof i==="string"?i:i.text||"")}</div>`).join("")}</div>`,
  accordion_list: (p) => `<div class="genui-card genui-accordion"><div class="genui-card-title">${esc(p.title||"")}</div>${(p.items||[]).map(i=>`<details class="genui-accordion-item"><summary>${esc(i.title||"")}</summary><div>${esc(i.content||"")}</div></details>`).join("")}</div>`,
  timeline_list: (p) => { const items=(p.items||[]).map(i=>`<div class="genui-timeline-item"><div class="genui-timeline-dot"></div><div class="genui-timeline-content"><strong>${esc(i.date||i.time||"")}</strong><p>${esc(i.text||i.title||"")}</p></div></div>`).join(""); return `<div class="genui-timeline">${items}</div>`; },

  // ── Resources ──
  link_card: (p) => `<div class="genui-card genui-link-card"><a class="genui-link" href="${esc(p.url||"#")}" target="_blank" rel="noopener">${esc(p.title||p.url||"Link")}</a><div class="genui-card-body">${esc(p.description||"")}</div></div>`,
  download_card: (p) => `<div class="genui-card genui-download"><span class="genui-download-icon">&#8615;</span><div class="genui-card-title">${esc(p.title||p.filename||"Download")}</div><div class="genui-card-body">${esc(p.size||"")}</div></div>`,
  bookmark_grid: (p) => { const items=(p.items||[]).slice(0,8).map(i=>`<div class="genui-bookmark"><strong>${esc(i.title||"")}</strong><div>${esc(i.url||"")}</div></div>`).join(""); return `<div class="genui-grid">${items||"No bookmarks"}</div>`; },
  resource_list: (p) => `<div class="genui-card genui-resource-list"><div class="genui-card-title">${esc(p.title||"Resources")}</div>${(p.links||p.items||[]).map(i=>`<div class="genui-resource-item"><a href="${esc(i.url||"#")}" target="_blank" rel="noopener">${esc(i.text||i.title||i.url||"")}</a></div>`).join("")}</div>`,
  api_endpoint: (p) => `<div class="genui-card genui-api-endpoint"><div class="genui-api-method">${esc(p.method||"GET")}</div><code class="genui-api-path">${esc(p.path||p.url||"")}</code><div class="genui-card-body">${esc(p.description||"")}</div></div>`,

  // ── People ──
  person_card: (p) => `<div class="genui-card genui-person"><div class="genui-person-avatar">${(p.name||"?")[0]}</div><div class="genui-card-title">${esc(p.name||"")}</div><div class="genui-card-body">${esc(p.role||p.title||"")}</div></div>`,
  team_grid: (p) => { const members=(p.members||p.items||[]).slice(0,8).map(m=>`<div class="genui-team-member"><div class="genui-person-avatar">${(m.name||"?")[0]}</div><div>${esc(m.name||"")}</div><div class="genui-muted">${esc(m.role||"")}</div></div>`).join(""); return `<div class="genui-grid genui-team-grid">${members||"No members"}</div>`; },
  quote_block: (p) => `<blockquote class="genui-quote"><p>${esc(p.text||p.quote||"")}</p><footer>— ${esc(p.author||p.attribution||"")}</footer></blockquote>`,
  testimonial_card: (p) => `<div class="genui-card genui-testimonial"><div class="genui-quote-mark">&ldquo;</div><div class="genui-card-body">${esc(p.text||p.quote||"")}</div><div class="genui-card-footer">${esc(p.author||"")}</div></div>`,
  author_bio: (p) => `<div class="genui-card genui-author"><div class="genui-person-avatar">${(p.name||"?")[0]}</div><div class="genui-card-title">${esc(p.name||"")}</div><div class="genui-card-body">${esc(p.bio||p.description||"")}</div></div>`,

  // ── Summary ──
  executive_summary: (p) => `<div class="genui-card genui-summary genui-executive"><div class="genui-card-badge">SUMMARY</div><div class="genui-card-title">${esc(p.title||"Executive Summary")}</div><div class="genui-card-body">${esc(p.content||"")}</div></div>`,
  key_takeaways: (p) => `<div class="genui-card genui-summary genui-takeaways"><div class="genui-card-badge">KEY TAKEAWAYS</div><ul>${(p.items||p.takeaways||[]).map(i=>`<li>${esc(typeof i==="string"?i:i.text||"")}</li>`).join("")}</ul></div>`,
  abstract_block: (p) => `<div class="genui-card genui-summary genui-abstract"><div class="genui-card-badge">ABSTRACT</div><div class="genui-card-body">${esc(p.content||p.text||"")}</div></div>`,
  tldr_card: (p) => `<div class="genui-card genui-summary genui-tldr"><div class="genui-card-badge">TL;DR</div><div class="genui-card-body">${esc(p.content||p.text||"")}</div></div>`,
  insight_panel: (p) => `<div class="genui-card genui-summary genui-insight"><div class="genui-card-badge">INSIGHT</div><div class="genui-card-title">${esc(p.title||"")}</div><div class="genui-card-body">${esc(p.content||"")}</div></div>`,

  // ── Comparison ──
  comparison_table: (p) => { const headers=(p.headers||[]).map(h=>`<th>${esc(h)}</th>`).join(""); const rows=(p.rows||[]).map(r=>`<tr>${(Array.isArray(r)?r:[r]).map(c=>`<td>${esc(c)}</td>`).join("")}</tr>`).join(""); return `<div class="genui-card genui-comparison"><div class="genui-card-title">${esc(p.title||"Comparison")}</div><div class="genui-table-wrap"><table class="genui-table"><thead><tr>${headers}</tr></thead><tbody>${rows}</tbody></table></div></div>`; },
  pros_cons_card: (p) => `<div class="genui-card genui-pros-cons"><div class="genui-card-title">${esc(p.title||"Pros & Cons")}</div><div class="genui-pros"><strong>Pros</strong><ul>${(p.pros||[]).map(i=>`<li>${esc(i)}</li>`).join("")}</ul></div><div class="genui-cons"><strong>Cons</strong><ul>${(p.cons||[]).map(i=>`<li>${esc(i)}</li>`).join("")}</ul></div></div>`,
  feature_matrix: (p) => `<div class="genui-card genui-feature-matrix"><div class="genui-card-title">${esc(p.title||"Features")}</div>${(p.features||[]).map(f=>`<div class="genui-feature-row"><span>${esc(f.name||"")}</span><span class="genui-feature-check">${f.supported?"&#10003;":"&#10007;"}</span></div>`).join("")}</div>`,
  rating_card: (p) => `<div class="genui-card genui-rating"><div class="genui-card-title">${esc(p.title||p.name||"")}</div><div class="genui-rating-stars">${"&#9733;".repeat(Math.min(5,Math.round(Number(p.rating||0))))}${"&#9734;".repeat(Math.max(0,5-Math.round(Number(p.rating||0))))}</div><div class="genui-card-body">${esc(p.review||"")}</div></div>`,
  vs_block: (p) => `<div class="genui-card genui-vs"><div class="genui-vs-left">${esc(p.left||p.option_a||"A")}</div><div class="genui-vs-divider">VS</div><div class="genui-vs-right">${esc(p.right||p.option_b||"B")}</div></div>`,

  // ── Instructional ──
  step_by_step: (p) => `<div class="genui-card genui-steps"><div class="genui-card-title">${esc(p.title||"Steps")}</div><ol class="genui-steps-list">${(p.steps||p.items||[]).map(s=>`<li class="genui-step">${esc(typeof s==="string"?s:s.text||s.title||"")}</li>`).join("")}</ol></div>`,
  code_snippet: (p) => `<div class="genui-card genui-code"><div class="genui-code-header">${esc(p.language||p.title||"Code")}</div><pre class="genui-code-block"><code>${esc(p.code||p.content||"")}</code></pre></div>`,
  tip_card: (p) => `<div class="genui-card genui-tip"><span class="genui-tip-icon">&#128161;</span><div class="genui-card-title">${esc(p.title||"Tip")}</div><div class="genui-card-body">${esc(p.content||p.text||"")}</div></div>`,
  warning_block: (p) => `<div class="genui-card genui-warning-block"><span class="genui-warning-icon">&#9888;</span><div class="genui-card-title">${esc(p.title||"Warning")}</div><div class="genui-card-body">${esc(p.content||p.text||"")}</div></div>`,
  how_to_guide: (p) => `<div class="genui-card genui-howto"><div class="genui-card-badge">HOW-TO</div><div class="genui-card-title">${esc(p.title||"")}</div><div class="genui-card-body">${esc(p.content||"")}</div></div>`,

  // ── Layout ──
  section_header: (p) => `<div class="genui-section-header genui-h${p.level||2}"><h${p.level||2}>${esc(p.title||"")}</h${p.level||2}></div>`,
  divider: () => `<hr class="genui-divider"/>`,
  spacer: (p) => `<div class="genui-spacer" style="height:${esc(p.height||"1rem")}"></div>`,
  two_column: (p) => `<div class="genui-two-col"><div class="genui-col">${esc(p.left||"")}</div><div class="genui-col">${esc(p.right||"")}</div></div>`,
  tab_group: (p) => `<div class="genui-card genui-tabs"><div class="genui-tab-headers">${(p.tabs||[]).map((t,i)=>`<button class="genui-tab-btn${i===0?" active":""}">${esc(t.title||t.label||"Tab")}</button>`).join("")}</div><div class="genui-tab-content">${esc((p.tabs||[])[0]?.content||"")}</div></div>`,

  // ── Tags ──
  tag_cloud: (p) => `<div class="genui-tag-cloud">${(p.tags||[]).map(t=>`<span class="genui-tag">${esc(typeof t==="string"?t:t.name||"")}</span>`).join("")}</div>`,
  category_chips: (p) => `<div class="genui-chips">${(p.categories||p.items||[]).map(c=>`<span class="genui-chip">${esc(typeof c==="string"?c:c.name||"")}</span>`).join("")}</div>`,
  status_badge: (p) => `<span class="genui-status-badge genui-status-${esc(p.status||"default")}">${esc(p.label||p.status||"")}</span>`,
  label_strip: (p) => `<div class="genui-label-strip">${(p.labels||[]).map(l=>`<span class="genui-label">${esc(typeof l==="string"?l:l.text||"")}</span>`).join("")}</div>`,
  filter_bar: (p) => `<div class="genui-filter-bar">${(p.filters||[]).map(f=>`<button class="genui-filter-btn">${esc(typeof f==="string"?f:f.label||"")}</button>`).join("")}</div>`,
};

export const store = createStore("genUiStore", model);
