import { createStore } from "/js/AlpineStore.js";

const model = {
  activePage: "chat",
  _initialized: false,

  pages: {
    chat:       { icon: "chat",             label: "Chat",           group: "core" },
    dashboard:  { icon: "dashboard",        label: "Dashboard",      group: "core" },
    messaging:  { icon: "forum",            label: "Messaging",      group: "core" },
    voice:      { icon: "record_voice_over",label: "Voice",          group: "core" },
    providers:  { icon: "cloud",            label: "Providers",      group: "ai" },
    tiers:      { icon: "account_balance",  label: "Tiers & Budget", group: "ai" },
    prompts:    { icon: "description",      label: "Prompts",        group: "ai" },
    evaluation: { icon: "analytics",        label: "Evaluation",     group: "perf" },
    meter:      { icon: "monitoring",       label: "Cost Meter",     group: "perf" },
    performance:{ icon: "speed",            label: "Performance",    group: "perf" },
    imagegen:   { icon: "image",            label: "Image Gen",      group: "gen" },
    batch:      { icon: "batch_prediction", label: "Batch",          group: "gen" },
    training:   { icon: "model_training",   label: "Training",       group: "gen" },
    workflows:  { icon: "account_tree",     label: "Workflows",      group: "auto" },
    agents:     { icon: "smart_toy",        label: "Agents",         group: "auto" },
    tools:      { icon: "build",            label: "Tools & Browser",group: "auto" },
    htmlextractor: { icon: "code",          label: "HTML Extractor", group: "auto" },
    deployment: { icon: "rocket_launch",    label: "Deployment",     group: "infra" },
    blackarch:  { icon: "security",          label: "BlackArch Arsenal", group: "infra" },
    kali:       { icon: "terminal",         label: "Kali Toolkit",   group: "infra" },
    security:   { icon: "shield",           label: "Security",       group: "infra" },
    mcp:        { icon: "hub",              label: "MCP",            group: "infra" },
    memory:     { icon: "psychology",       label: "Memory",         group: "infra" },
    chatarchive:{ icon: "inventory_2",      label: "Chat Archive",   group: "infra" },
    uigen:      { icon: "palette",          label: "UI Gen",         group: "gen" },
    genui:      { icon: "auto_awesome",    label: "GenUI",          group: "gen" },
    stitch:     { icon: "design_services",   label: "Stitch",         group: "auto" },
    swarms:     { icon: "hive",             label: "Swarms",         group: "auto" },
    settings:   { icon: "settings",         label: "Settings",       group: "infra" },
  },

  groups: {
    perf:  { label: "Performance",    order: 0 },
    core:  { label: "Core",           order: 1 },
    ai:    { label: "AI & Models",    order: 2 },
    gen:   { label: "Generation",     order: 3 },
    auto:  { label: "Automation",     order: 4 },
    infra: { label: "Infrastructure", order: 5 },
  },

  init() {
    if (this._initialized) return;
    this._initialized = true;
    const saved = localStorage.getItem("dashboardActivePage");
    if (saved && this.pages[saved]) {
      this.activePage = saved;
    }
  },

  navigate(pageId) {
    if (!this.pages[pageId]) return;
    this.activePage = pageId;
    localStorage.setItem("dashboardActivePage", pageId);

    // If navigating to chat, restore the chat/welcome view
    if (pageId === "chat" && typeof globalThis.deselectChat === "function") {
      globalThis.deselectChat();
    }

    // Auto-open window when navigating to a dashboard page
    if (pageId !== "chat") {
      const wm = typeof Alpine !== "undefined" && Alpine.store("windowManager");
      if (wm && typeof wm.open === "function") wm.open();
    }
  },

  isActive(pageId) {
    return this.activePage === pageId;
  },

  getComponentPath(pageId) {
    const map = {
      dashboard:  "dashboard/command-center.html",
      messaging:  "messaging/messaging-dashboard.html",
      voice:      "voice/voice-dashboard.html",
      providers:  "providers/providers-dashboard.html",
      tiers:      "tiers/tiers-dashboard.html",
      prompts:    "prompts/prompts-dashboard.html",
      evaluation: "evaluation/eval-dashboard.html",
      imagegen:   "image-gen/image-gen-dashboard.html",
      batch:      "batch/batch-dashboard.html",
      training:   "training/training-dashboard.html",
      workflows:  "workflows/workflows-dashboard.html",
      agents:     "agents/agents-dashboard.html",
      tools:      "tools/tools-dashboard.html",
      htmlextractor: "htmlextractor/htmlextractor-dashboard.html",
      deployment: "deployment/deploy-dashboard.html",
      blackarch:  "blackarch/blackarch-dashboard.html",
      kali:       "kali/kali-dashboard.html",
      security:   "security/security-dashboard.html",
      mcp:        "mcp/mcp-dashboard.html",
      memory:     "memory/memory-dashboard.html",
      chatarchive:"chat-archive/chat-archive-dashboard.html",
      uigen:      "ui-gen/ui-gen-dashboard.html",
      genui:      "genui/genui-dashboard.html",
      stitch:     "stitch/stitch-dashboard.html",
      swarms:     "swarms/swarms-dashboard.html",
      meter:      "meter/meter-explorer.html",
      performance:"modals/performance/performance-dashboard.html",
      settings:   "settings/settings-dashboard.html",
    };
    return map[pageId] || null;
  },

  getPagesByGroup(groupId) {
    return Object.entries(this.pages)
      .filter(([, p]) => p.group === groupId)
      .map(([id, p]) => ({ id, ...p }));
  },

  isDashboardPage() {
    return this.activePage !== "chat";
  },
};

export const store = createStore("dashboardNav", model);
