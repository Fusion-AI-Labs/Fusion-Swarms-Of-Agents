/**
 * Live Preview Panel Store
 * Separates markdown text from code blocks.
 * Renders markdown via marked.js, highlights code with neon colors.
 *
 * Modes:
 *   - "docked"   : inline flexbox inside .container (default)
 *   - "detached" : floating popup window (drag anywhere, dual monitors)
 */

// Load neon highlighter dynamically — fallback to inline if unavailable
let _neonEsc = (s) => s.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#x27;");
let _neonHighlight = (code, lang) => _neonEsc(code); // plain fallback
try {
  const _nh = await import("./neon-highlight.js");
  _neonEsc = _nh.escHtml;
  _neonHighlight = _nh.highlightCode;
} catch (_e) {
  console.warn("[LivePreview] neon-highlight.js not available, using plain text fallback");
}

// Load marked dynamically to avoid module import blocking store registration
let _marked = null;
try {
  const m = await import("../vendor/marked/marked.esm.js");
  _marked = m.marked;
} catch (_e) {
  console.warn("[LivePreview] Could not load marked.js, markdown will render as plain text");
}

function _parseMarkdown(str) {
  if (_marked) {
    try { return _marked.parse(str, { breaks: true }); } catch (_e) { /* fall through */ }
  }
  // Fallback: escape and convert newlines
  return str.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/\n/g,"<br>");
}

function _registerStore() {
  Alpine.store("livePreview", {
    // State
    isOpen: false,
    isStreaming: false,
    activeTab: "code",       // code | media | html | diff
    tabs: [],                // dynamic tabs based on content
    mode: "docked",          // "docked" | "detached"
    _popupWindow: null,
    _popupInterval: null,

    // Separated content
    markdownHtml: "",        // rendered markdown (text outside code blocks)
    codeBlocks: [],          // [{lang, code, filename}]
    codeFilename: "",
    codeLang: "",
    codeLines: 0,
    codeContent: "",         // kept for backward compat

    // Dedup tracking — prevent looping/duplicate renders
    _lastContentHash: "",    // hash of last content processed
    _processedFiles: [],     // filenames already added from tool_args

    // Media state
    mediaItems: [],

    // HTML preview state
    htmlContent: "",

    // Diff state
    diffHunks: [],
    diffFilename: "",

    // Stats
    totalUpdates: 0,
    lastUpdateTime: null,

    // ===================== Open / Close =====================
    open() {
      this.isOpen = true;
      const container = document.querySelector(".container");
      if (container) container.classList.add("lp-active");
      this._showResizeHandle(true);
      this._restoreWidth();
      localStorage.setItem("lp-open", "1");
    },

    close() {
      this.isOpen = false;
      this.isStreaming = false;
      const container = document.querySelector(".container");
      if (container) container.classList.remove("lp-active");
      this._showResizeHandle(false);
      if (this._popupWindow && !this._popupWindow.closed) {
        this._popupWindow.close();
      }
      this._popupWindow = null;
      this.mode = "docked";
      const panel = document.getElementById("live-preview-panel");
      if (panel) panel.classList.remove("detached");
      localStorage.setItem("lp-open", "0");
    },

    toggle() {
      if (this.isOpen) this.close();
      else this.open();
    },

    setTab(tab) {
      this.activeTab = tab;
      this._syncPopup();
    },

    // ===================== Detach / Dock =====================
    detach() {
      if (this.mode === "detached") return;
      this.mode = "detached";

      const panel = document.getElementById("live-preview-panel");
      if (panel) panel.classList.add("detached");
      this._showResizeHandle(false);

      const w = 560, h = 700;
      const left = window.screenX + window.outerWidth;
      const top = window.screenY;
      this._popupWindow = window.open(
        "", "FusionLivePreview",
        `width=${w},height=${h},left=${left},top=${top},resizable=yes,scrollbars=yes`
      );

      if (!this._popupWindow) {
        this.dock();
        return;
      }

      this._writePopupContent();

      this._popupInterval = setInterval(() => {
        if (this._popupWindow && !this._popupWindow.closed) {
          this._syncPopup();
        } else {
          this.dock();
        }
      }, 300);
    },

    dock() {
      this.mode = "docked";
      if (this._popupInterval) {
        clearInterval(this._popupInterval);
        this._popupInterval = null;
      }
      if (this._popupWindow && !this._popupWindow.closed) {
        this._popupWindow.close();
      }
      this._popupWindow = null;

      const panel = document.getElementById("live-preview-panel");
      if (panel) panel.classList.remove("detached");
      if (this.isOpen) this._showResizeHandle(true);
    },

    toggleDetach() {
      if (this.mode === "detached") this.dock();
      else this.detach();
    },

    // ===================== Feed Messages =====================
    // Show: response text (markdown), fenced code blocks, tool-written code files.
    // Hide: agent JSON/status, info banners, warnings, hints, progress updates.
    feedMessage(type, heading, content, kvps) {

      if (!content && !kvps) return;

      const str = typeof content === "string" ? content : "";

      // --- DEDUP: skip identical content ---
      // Include kvps keys in hash so tool updates with same content but different args pass through
      const kvpsSig = kvps ? (kvps.path || kvps.file || kvps.filename || kvps.tool_name || "") : "";
      const hash = this._quickHash(type + "|" + str + "|" + kvpsSig);
      if (hash === this._lastContentHash) return;
      this._lastContentHash = hash;

      // --- SKIP: system messages we never want in preview ---
      if (type === "info" || type === "warning" || type === "hint" ||
          type === "progress" || type === "error" || type === "util" ||
          type === "browser" || type === "user") {
        return;
      }

      // --- AGENT type: only allow if it has tool_args (code/file data) ---
      if (type === "agent") {
        // Agent messages without tool_args are just status/reasoning — skip them
        if (!kvps?.tool_args && !kvps?.tool_name) return;
      }

      let foundContent = false;

      // --- Resolve tool args ---
      // Server sends tool type messages with args directly in kvps (e.g. kvps.path, kvps.content)
      // Agent type messages may have kvps.tool_args as a nested object or JSON string
      let toolArgs = null;
      let toolName = (heading || "").toLowerCase();

      if (kvps) {
        // Check for nested tool_args first (agent messages)
        if (kvps.tool_args) {
          let raw = kvps.tool_args;
          if (typeof raw === "string") {
            try { raw = JSON.parse(raw); } catch(_) { raw = null; }
          }
          if (raw && typeof raw === "object") toolArgs = raw;
          toolName = (kvps.tool_name || kvps.name || heading || "").toLowerCase();
        }
        // For tool type: kvps IS the args directly (has path/content/file fields)
        else if (type === "tool" || type === "code_exe") {
          if (kvps.path || kvps.file || kvps.filename || kvps.content || kvps.code) {
            toolArgs = kvps;
          }
        }
      }

      // 1) TOOL WRITES + CODE EXECUTION: extract code from tools
      if (toolArgs) {
        const isWriteTool = toolName.includes("write") || toolName.includes("save") ||
                           toolName.includes("create") || toolName.includes("update") ||
                           toolName.includes("edit");
        const isCodeExec = toolName.includes("code_exe") || toolName.includes("execute") ||
                          toolName.includes("code_execution");

        if (isWriteTool || isCodeExec) {
          let fname = toolArgs.path || toolArgs.file || toolArgs.filename || "";
          const codeBody = toolArgs.content || toolArgs.code || toolArgs.text ||
                          toolArgs.body || toolArgs.source || toolArgs.new_content || "";

          // For code_execution_tool: generate a filename from runtime
          if (!fname && isCodeExec && codeBody) {
            const rt = (toolArgs.runtime || "script").toLowerCase();
            const session = toolArgs.session != null ? toolArgs.session : "";
            const rtMap = { python: "py", nodejs: "js", terminal: "sh", bash: "sh", shell: "sh" };
            const ext = rtMap[rt] || rt;
            fname = `exec_${rt}${session !== "" ? "_s" + session : ""}.${ext}`;
          }

          if (typeof codeBody === "string" && codeBody.trim().length > 0) {
            // Use filename or generate a fallback
            if (!fname) fname = "untitled";

            const lang = this._guessLangFromFilename(fname) || this._guessLang(codeBody);
            const existingIdx = this.codeBlocks.findIndex(b => b.filename === fname);
            if (existingIdx >= 0) {
              this.codeBlocks[existingIdx].code = codeBody;
              this.codeBlocks[existingIdx].lang = lang || this.codeBlocks[existingIdx].lang;
            } else {
              this.codeBlocks.push({ lang, code: codeBody, filename: fname, _source: "tool" });
            }
            this.codeFilename = fname;
            foundContent = true;
          }
        }
      }

      // 1b) EDIT DETECTION: file_ops:edit with old_string -> build diff
      if (toolArgs && toolArgs.old_string != null && toolArgs.new_string != null) {
        const editFile = toolArgs.file_path || toolArgs.path || toolArgs.file || toolArgs.filename || "";
        this._buildEditDiff(editFile, String(toolArgs.old_string), String(toolArgs.new_string));
        foundContent = true;
      } else if (toolArgs && toolName.includes("edit") && toolArgs.old_string != null) {
        // Fallback: old_string present but new_string might be empty string
        const editFile = toolArgs.file_path || toolArgs.path || toolArgs.file || toolArgs.filename || "";
        this._buildEditDiff(editFile, String(toolArgs.old_string), String(toolArgs.new_string || ""));
        foundContent = true;
      }

      // 2) RESPONSE / DELEGATION: extract markdown text AND fenced code blocks
      if (type === "response" || type === "delegation") {
        const { markdown, blocks } = this._splitContent(str);

        // Render markdown text (the non-code parts of the response)
        if (markdown && markdown.trim().length > 0) {
          this.markdownHtml = _parseMarkdown(markdown);
          foundContent = true;
        }

        // Extract fenced code blocks
        if (blocks.length > 0) {
          // Replace previous response-sourced blocks (streaming resends full content)
          this.codeBlocks = this.codeBlocks.filter(b => b._source !== "response");

          for (const b of blocks) {
            const lang = b.lang || this._guessLang(b.code);
            const fname = this._extractFilename(heading, str, kvps) || (lang || "code");
            this.codeBlocks.push({ lang, code: b.code, filename: fname, _source: "response" });
          }
          foundContent = true;
        }
      }

      // --- Only proceed if we found something to display ---
      if (!foundContent) return;
      this._updateCodeStats();
      this._ensureTab("code");
      // Only switch to code tab if diff tab wasn't just activated by edit detection
      if (this.activeTab !== "diff") {
        this.activeTab = "code";
      }
      this.isStreaming = true;
      this.totalUpdates++;
      this.lastUpdateTime = new Date();
      this._autoOpen();

      // Auto-scroll last code block into view
      requestAnimationFrame(() => {
        const lastIdx = this.codeBlocks.length - 1;
        if (lastIdx >= 0) {
          const el = document.getElementById("lp-code-scroll-" + lastIdx);
          if (el) el.scrollTop = el.scrollHeight;
        }
        // Also scroll the content area to bottom
        const contentEl = document.querySelector("#live-preview-panel .lp-content");
        if (contentEl) contentEl.scrollTop = contentEl.scrollHeight;
      });

      if (this.mode === "detached") this._syncPopup();
    },

    endStream() {
      this.isStreaming = false;
      if (this.mode === "detached") this._syncPopup();
    },

    // ===================== Copy / Download / Upload =====================
    _copyToClipboard(text) {
      // Use textarea fallback — works on all origins (HTTP, HTTPS, LAN IPs)
      const ta = document.createElement("textarea");
      ta.value = text;
      ta.style.cssText = "position:fixed;left:-9999px;top:-9999px;opacity:0;";
      document.body.appendChild(ta);
      ta.focus();
      ta.select();
      let ok = false;
      try { ok = document.execCommand("copy"); } catch (_) { ok = false; }
      document.body.removeChild(ta);
      if (ok) return true;
      // Last resort: async clipboard API (only works on HTTPS / localhost)
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).catch(() => {});
        return true;
      }
      return false;
    },

    copyContent() {
      try {
        let text = "";
        if (this.activeTab === "code" || this.activeTab === "diff") {
          text = this.codeBlocks.map(b => {
            const header = b.filename ? `// ${b.filename}` : "";
            return header ? `${header}\n${b.code}` : b.code;
          }).join("\n\n");
        } else if (this.activeTab === "html") {
          text = this.htmlContent || "";
        } else {
          text = this.codeBlocks.map(b => b.code).join("\n\n");
        }
        if (!text.trim()) {
          text = this.markdownHtml ? this.markdownHtml.replace(/<[^>]+>/g, "") : "";
        }
        if (!text.trim()) {
          this._toast("warn", "Nothing to copy");
          return;
        }
        if (this._copyToClipboard(text)) {
          this._toast("ok", "Copied to clipboard");
        } else {
          this._toast("err", "Copy failed — check browser permissions");
        }
      } catch (e) {
        console.error("[LivePreview] copyContent error:", e);
        this._toast("err", "Copy failed: " + (e.message || e));
      }
    },

    downloadContent() {
      try {
        let fname, content;
        if (this.codeBlocks.length > 0) {
          const block = this.codeBlocks.length === 1 ? this.codeBlocks[0] : null;
          fname = block ? (block.filename || "download.txt") : "live-preview-export.txt";
          content = block
            ? block.code
            : this.codeBlocks.map(b => `// === ${b.filename || "untitled"} ===\n${b.code}`).join("\n\n");
        } else if (this.activeTab === "html" && this.htmlContent && this.htmlContent.trim()) {
          fname = "live-preview.html";
          content = this.htmlContent;
        } else if (this.markdownHtml) {
          fname = "live-preview.md";
          content = this.markdownHtml.replace(/<[^>]+>/g, "");
        } else {
          this._toast("warn", "Nothing to download");
          return;
        }
        const blob = new Blob([content], { type: "text/plain;charset=utf-8" });
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = fname;
        a.style.display = "none";
        document.body.appendChild(a);
        a.click();
        // Delay cleanup so browser has time to initiate the download
        setTimeout(() => {
          document.body.removeChild(a);
          URL.revokeObjectURL(url);
        }, 100);
        this._toast("ok", "Downloaded: " + fname);
      } catch (e) {
        console.error("[LivePreview] downloadContent error:", e);
        this._toast("err", "Download failed: " + (e.message || e));
      }
    },

    triggerUpload() {
      const input = document.getElementById("lp-file-upload-input");
      if (input) {
        input.click();
      } else {
        this._toast("err", "Upload input not found");
      }
    },

    uploadFile(input) {
      const file = input.files?.[0];
      if (!file) return;
      const self = this;
      const reader = new FileReader();
      reader.onload = (e) => {
        const text = e.target.result;
        const lang = self._guessLangFromFilename(file.name) || self._guessLang(text);
        self.codeBlocks.push({ lang, code: text, filename: file.name, _source: "upload" });
        self._updateCodeStats();
        self._ensureTab("code");
        self.activeTab = "code";
        if (!self.isOpen) self.open();
        self.totalUpdates++;
        if (self.mode === "detached") self._syncPopup();
        self._toast("ok", "Loaded: " + file.name);
      };
      reader.onerror = () => {
        self._toast("err", "Failed to read file");
      };
      reader.readAsText(file);
    },

    clear() {
      this.markdownHtml = "";
      this.codeBlocks = [];
      this.codeContent = "";
      this.codeFilename = "";
      this.codeLang = "";
      this.codeLines = 0;
      this._lastContentHash = "";
      this._processedFiles = [];
      this.mediaItems = [];
      this.htmlContent = "";
      this.diffHunks = [];
      this.diffFilename = "";
      this.tabs = [];
      this.isStreaming = false;
      this.totalUpdates = 0;
      if (this.mode === "detached") this._syncPopup();
    },

    _toast(level, msg) {
      const title = "Live Preview";
      if (level === "ok" && window.toastFrontendSuccess) window.toastFrontendSuccess(msg, title);
      else if (level === "warn" && window.toastFrontendWarning) window.toastFrontendWarning(msg, title);
      else if (level === "err" && window.toastFrontendError) window.toastFrontendError(msg, title);
      else console.log(`[LivePreview] ${level}: ${msg}`);
    },

    _quickHash(str) {
      let h = 0;
      for (let i = 0; i < str.length; i++) {
        h = ((h << 5) - h + str.charCodeAt(i)) | 0;
      }
      return String(h);
    },

    _updateCodeStats() {
      if (this.codeBlocks.length > 0) {
        this.codeLang = this.codeBlocks[this.codeBlocks.length - 1].lang;
        this.codeLines = this.codeBlocks.reduce((sum, b) => sum + b.code.split("\n").length, 0);
        this.codeContent = this.codeBlocks.map(b => b.code).join("\n\n");
      }
    },

    // ===================== Split Content =====================
    // Separates fenced code blocks from surrounding markdown text
    _splitContent(str) {
      const blocks = [];
      const mdParts = [];
      const regex = /```(\w*)\n([\s\S]*?)```/g;
      let lastIndex = 0;
      let match;

      while ((match = regex.exec(str)) !== null) {
        // Text before this code block = markdown
        if (match.index > lastIndex) {
          mdParts.push(str.substring(lastIndex, match.index));
        }
        blocks.push({ lang: match[1], code: match[2].trimEnd() });
        lastIndex = match.index + match[0].length;
      }

      // Remaining text after last code block
      if (lastIndex < str.length) {
        mdParts.push(str.substring(lastIndex));
      }

      const markdown = mdParts.join("\n").trim();
      return { markdown, blocks };
    },

    // ===================== Neon Syntax Highlighting =====================
    // Delegates to shared neon-highlight.js module
    _highlightCode(code, lang) {
      return _neonHighlight(code, lang);
    },

    // ===================== Resize Handle =====================
    _showResizeHandle(show) {
      const handle = document.getElementById("lp-resize-handle");
      if (handle) handle.style.display = show ? "block" : "none";
    },

    _saveWidth() {
      const panel = document.getElementById("live-preview-panel");
      if (!panel) return;
      const isNarrow = window.innerWidth <= 900;
      if (isNarrow) {
        localStorage.setItem("lp-height", panel.style.height || "");
      } else {
        localStorage.setItem("lp-width", panel.style.width || "");
      }
    },

    _restoreWidth() {
      const panel = document.getElementById("live-preview-panel");
      if (!panel) return;
      const isNarrow = window.innerWidth <= 900;
      if (isNarrow) {
        const h = localStorage.getItem("lp-height");
        if (h) {
          panel.style.height = h;
          panel.style.flex = "none";
        }
      } else {
        const w = localStorage.getItem("lp-width");
        if (w) {
          panel.style.width = w;
          panel.style.flex = "none";
        }
      }
    },

    initResize() {
      const handle = document.getElementById("lp-resize-handle");
      if (!handle) return;
      const panel = document.getElementById("live-preview-panel");
      if (!panel) return;
      const self = this;

      let startX = 0, startWidth = 0, isNarrow = false;

      const onMove = (e) => {
        if (isNarrow) {
          const dy = e.clientY - startX;
          panel.style.height = Math.max(150, startWidth + dy) + "px";
          panel.style.flex = "none";
        } else {
          const dx = e.clientX - startX;
          const newW = Math.max(280, Math.min(startWidth + dx, window.innerWidth * 0.75));
          panel.style.width = newW + "px";
          panel.style.flex = "none";
        }
      };

      const onUp = () => {
        document.body.classList.remove("lp-resizing");
        handle.classList.remove("active");
        document.removeEventListener("pointermove", onMove);
        document.removeEventListener("pointerup", onUp);
        // Persist the width to localStorage
        self._saveWidth();
      };

      handle.addEventListener("pointerdown", (e) => {
        e.preventDefault();
        isNarrow = window.innerWidth <= 900;
        startX = isNarrow ? e.clientY : e.clientX;
        startWidth = isNarrow ? panel.offsetHeight : panel.offsetWidth;
        document.body.classList.add("lp-resizing");
        handle.classList.add("active");
        document.addEventListener("pointermove", onMove);
        document.addEventListener("pointerup", onUp);
      });
    },

    // ===================== Popup Helpers =====================
    _writePopupContent() {
      const win = this._popupWindow;
      if (!win) return;

      const doc = win.document;
      doc.open();
      doc.write(`<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Fusion Live Preview</title>
<link rel="stylesheet" href="${window.location.origin}/index.css">
<link rel="stylesheet" href="${window.location.origin}/css/live-preview.css">
<link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:opsz,wght,FILL,GRAD@20..48,100..700,0..1,-50..200" rel="stylesheet">
<style>
  html, body { margin: 0; padding: 0; height: 100%; background: var(--color-background, #131313); color: var(--color-text, #fff); overflow: hidden; }
  body { display: flex; flex-direction: column; font-family: var(--font-family-main, sans-serif); }
  body.dark-mode {
    --color-panel: #1a1a1a; --color-text: #fff; --color-text-muted: #d4d4d4e4;
    --color-border: #444444a8; --color-background: #131313;
    --font-family-code: "Roboto Mono", monospace; --font-family-main: "Rubik", sans-serif;
  }
  #popup-root { display: flex; flex-direction: column; height: 100%; }
  .lp-titlebar { cursor: default; }
  .lp-content { flex: 1; overflow: auto; }
  .popup-dock-btn { background: rgba(59,130,246,0.15); border: 1px solid rgba(59,130,246,0.3); color: #60a5fa; padding: 4px 10px; border-radius: 4px; cursor: pointer; font-size: 0.7rem; font-weight: 600; }
  .popup-dock-btn:hover { background: rgba(59,130,246,0.3); }
</style>
</head>
<body class="dark-mode">
<div id="popup-root">
  <div class="lp-titlebar">
    <div class="lp-titlebar-left">
      <span class="material-symbols-outlined" style="font-size:18px;color:#60a5fa;">preview</span>
      <span class="lp-title">Live Preview</span>
      <span id="popup-badge" class="lp-badge idle"><span class="lp-dot"></span><span id="popup-badge-text">IDLE</span></span>
      <span class="lp-mode-chip">DETACHED</span>
    </div>
    <div class="lp-titlebar-controls">
      <button class="popup-dock-btn" id="popup-dock-btn" title="Dock back into main UI">Dock</button>
    </div>
  </div>
  <div id="popup-tabs" class="lp-tabs"></div>
  <div class="lp-content" id="popup-content">
    <div class="lp-empty" id="popup-empty">
      <span class="material-symbols-outlined">monitor</span>
      <span class="lp-empty-text">Waiting for agent output...</span>
    </div>
    <div id="popup-markdown" class="lp-markdown-section" style="display:none;"><div id="popup-markdown-body" class="lp-markdown-body"></div></div>
    <div id="popup-code-blocks" style="display:none;"></div>
    <div class="lp-media-view" id="popup-media" style="display:none;"></div>
    <div id="popup-html-wrap" style="display:none;height:100%;"><iframe id="popup-html-iframe" class="lp-iframe-view" sandbox="allow-scripts" title="HTML Preview"></iframe></div>
    <div class="lp-diff-view" id="popup-diff" style="display:none;"></div>
  </div>
  <div class="lp-statusbar">
    <div class="lp-statusbar-left"><span id="popup-lines"></span><span id="popup-blocks"></span><span id="popup-media-count"></span></div>
    <div class="lp-statusbar-right"><span id="popup-updates">0 updates</span></div>
  </div>
</div>
<script>
  document.getElementById('popup-dock-btn').addEventListener('click', () => {
    if (window.opener && window.opener.Alpine) {
      window.opener.Alpine.store('livePreview').dock();
    }
    window.close();
  });
</script>
</body>
</html>`);
      doc.close();
    },

    _syncPopup() {
      const win = this._popupWindow;
      if (!win || win.closed) return;
      const doc = win.document;
      try {
        // Badge
        const badge = doc.getElementById("popup-badge");
        const badgeText = doc.getElementById("popup-badge-text");
        if (badge) badge.className = "lp-badge " + (this.isStreaming ? "live" : "idle");
        if (badgeText) badgeText.textContent = this.isStreaming ? "LIVE" : "IDLE";

        // Tabs
        const tabsEl = doc.getElementById("popup-tabs");
        if (tabsEl) {
          tabsEl.innerHTML = this.tabs.map(t =>
            `<div class="lp-tab ${t === this.activeTab ? 'active' : ''}" data-tab="${t}">` +
            `<span class="material-symbols-outlined" style="font-size:14px;vertical-align:middle;margin-right:4px;">${this.tabIcon(t)}</span>` +
            `${this.tabLabel(t)}</div>`
          ).join("");
          tabsEl.querySelectorAll(".lp-tab").forEach(el => {
            el.addEventListener("click", () => this.setTab(el.dataset.tab));
          });
        }

        // Visibility
        const empty = doc.getElementById("popup-empty");
        const mdSection = doc.getElementById("popup-markdown");
        const codeSection = doc.getElementById("popup-code-blocks");
        const media = doc.getElementById("popup-media");
        const htmlWrap = doc.getElementById("popup-html-wrap");
        const diff = doc.getElementById("popup-diff");

        const isCode = this.activeTab === "code" && this.tabs.includes("code");
        if (empty) empty.style.display = this.tabs.length === 0 ? "flex" : "none";
        if (mdSection) { mdSection.style.display = isCode && this.markdownHtml ? "block" : "none"; }
        if (codeSection) { codeSection.style.display = isCode && this.codeBlocks.length ? "block" : "none"; }
        if (media) media.style.display = (this.activeTab === "media" && this.tabs.includes("media")) ? "flex" : "none";
        if (htmlWrap) htmlWrap.style.display = (this.activeTab === "html" && this.tabs.includes("html")) ? "block" : "none";
        if (diff) diff.style.display = (this.activeTab === "diff" && this.tabs.includes("diff")) ? "block" : "none";

        // Diff content
        if (diff && this.activeTab === "diff" && this.tabs.includes("diff")) {
          let diffHtml = "";
          if (this.diffFilename) {
            diffHtml += `<div class="lp-diff-file-header"><span class="lp-diff-file-name">${this._escHtml(this.diffFilename)}</span><span class="lp-diff-badge">EDIT</span></div>`;
          }
          if (this.diffHunks.length > 0) {
            for (const hunk of this.diffHunks) {
              diffHtml += `<div class="lp-diff-hunk">`;
              for (const line of hunk.lines) {
                const cls = line.type === "add" ? "lp-line-added" : line.type === "remove" ? "lp-line-removed" : "lp-line-context";
                const gutter = line.type === "add" ? "+" : line.type === "remove" ? "-" : " ";
                diffHtml += `<div class="lp-diff-line ${cls}"><span class="lp-diff-gutter">${gutter}</span><span class="lp-diff-code">${this._escHtml(line.text)}</span></div>`;
              }
              diffHtml += `</div>`;
            }
          } else {
            diffHtml += `<div class="lp-empty"><span class="material-symbols-outlined">difference</span><span class="lp-empty-text">No diffs yet</span></div>`;
          }
          diff.innerHTML = diffHtml;
        }

        // Markdown
        const mdBody = doc.getElementById("popup-markdown-body");
        if (mdBody) mdBody.innerHTML = this.markdownHtml;

        // Code blocks
        if (codeSection && isCode) {
          codeSection.innerHTML = this.codeBlocks.map((block, i) =>
            `<div class="lp-code-block-section">
              <div class="lp-code-header">
                <span class="lp-code-filename">${this._escHtml(block.filename || this.codeFilename || 'untitled')}</span>
                <span class="lp-code-lang">${this._escHtml(block.lang || 'text')}</span>
              </div>
              <div class="lp-code-body lp-neon-code">
                <pre><code>${this._highlightCode(block.code, block.lang)}</code>${this.isStreaming && i === this.codeBlocks.length - 1 ? '<span class="lp-cursor"></span>' : ''}</pre>
              </div>
            </div>`
          ).join("");
        }

        // Status bar
        const lines = doc.getElementById("popup-lines");
        const blocksEl = doc.getElementById("popup-blocks");
        const mediaCount = doc.getElementById("popup-media-count");
        const updates = doc.getElementById("popup-updates");
        if (lines) lines.textContent = this.codeLines > 0 ? this.codeLines + " lines" : "";
        if (blocksEl) blocksEl.textContent = this.codeBlocks.length > 0 ? this.codeBlocks.length + " blocks" : "";
        if (mediaCount) mediaCount.textContent = this.mediaItems.length > 0 ? this.mediaItems.length + " media" : "";
        if (updates) updates.textContent = this.totalUpdates + " updates";
      } catch (_e) { /* cross-origin or closed */ }
    },

    _escHtml(s) {
      return _neonEsc(s);
    },

    // ===================== Edit Diff Builder =====================
    /**
     * Build diff hunks from old_string vs new_string of a file_ops:edit.
     * Uses LCS to produce line-level add/remove/ctx entries.
     */
    _buildEditDiff(filename, oldStr, newStr) {
      const oldLines = oldStr.split("\n");
      const newLines = newStr.split("\n");
      const diffLines = this._diffLines(oldLines, newLines);

      this.diffFilename = filename || "unknown";
      this.diffHunks = [{ header: filename || "Edit", lines: diffLines }];
      this._ensureTab("diff");
      this.activeTab = "diff";
    },

    /**
     * O(n*m) LCS diff producing {type, text} entries.
     * Falls back to simple all-removed + all-added when combined lines > 500.
     */
    _diffLines(oldLines, newLines) {
      const n = oldLines.length;
      const m = newLines.length;

      // Guard: too large for LCS
      if (n + m > 500) {
        const out = [];
        for (const l of oldLines) out.push({ type: "remove", text: l });
        for (const l of newLines) out.push({ type: "add", text: l });
        return out;
      }

      // Build LCS table
      const dp = Array.from({ length: n + 1 }, () => new Uint16Array(m + 1));
      for (let i = 1; i <= n; i++) {
        for (let j = 1; j <= m; j++) {
          if (oldLines[i - 1] === newLines[j - 1]) {
            dp[i][j] = dp[i - 1][j - 1] + 1;
          } else {
            dp[i][j] = Math.max(dp[i - 1][j], dp[i][j - 1]);
          }
        }
      }

      // Backtrack to produce diff
      const result = [];
      let i = n, j = m;
      while (i > 0 || j > 0) {
        if (i > 0 && j > 0 && oldLines[i - 1] === newLines[j - 1]) {
          result.push({ type: "ctx", text: oldLines[i - 1] });
          i--; j--;
        } else if (j > 0 && (i === 0 || dp[i][j - 1] >= dp[i - 1][j])) {
          result.push({ type: "add", text: newLines[j - 1] });
          j--;
        } else {
          result.push({ type: "remove", text: oldLines[i - 1] });
          i--;
        }
      }
      result.reverse();
      return result;
    },

    // ===================== Internal Helpers =====================
    _autoOpen() {
      if (!this.isOpen) this.open();
    },

    _ensureTab(name) {
      if (!this.tabs.includes(name)) {
        this.tabs.push(name);
      }
    },

    _extractImages(str) {
      const images = [];
      const mdRegex = /!\[([^\]]*)\]\(([^)]+)\)/g;
      let m;
      while ((m = mdRegex.exec(str)) !== null) {
        images.push({ type: "image", src: m[2], caption: m[1] || "" });
      }
      const imgRegex = /<img[^>]+src=["']([^"']+)["'][^>]*>/gi;
      while ((m = imgRegex.exec(str)) !== null) {
        images.push({ type: "image", src: m[1], caption: "" });
      }
      const b64Regex = /(data:image\/[^;]+;base64,[A-Za-z0-9+/=]+)/g;
      while ((m = b64Regex.exec(str)) !== null) {
        images.push({ type: "image", src: m[1], caption: "Embedded image" });
      }
      return images;
    },

    _extractFilename(heading, content, kvps) {
      if (kvps?.file || kvps?.path || kvps?.filename) {
        return kvps.file || kvps.path || kvps.filename;
      }
      const hMatch = (heading || "").match(/(?:file|path|writing|creating|editing)[:\s]+([^\s]+)/i);
      if (hMatch) return hMatch[1];
      const cMatch = content.match(/(?:filename|file)[:\s]+([^\s\n]+)/i);
      if (cMatch) return cMatch[1];
      return "";
    },

    _guessLangFromFilename(fname) {
      if (!fname) return "";
      const ext = fname.split(".").pop().toLowerCase();
      const map = {
        py: "python", rs: "rust", js: "javascript", ts: "typescript",
        jsx: "javascript", tsx: "typescript", html: "html", htm: "html",
        css: "css", scss: "scss", json: "json", yaml: "yaml", yml: "yaml",
        toml: "toml", md: "markdown", sh: "shell", bash: "shell",
        sql: "sql", go: "go", java: "java", kt: "kotlin", rb: "ruby",
        php: "php", c: "c", cpp: "cpp", h: "c", hpp: "cpp",
        cs: "csharp", swift: "swift", lua: "lua", r: "r",
        dockerfile: "dockerfile", xml: "xml", svg: "xml",
        vue: "vue", svelte: "svelte"
      };
      return map[ext] || "";
    },

    _guessLang(code) {
      if (code.match(/^import |^from |^def |^class .*:/m)) return "python";
      if (code.match(/^use |^fn |^let mut |^pub /m)) return "rust";
      if (code.match(/^import.*from|^export |^const |^function /m)) return "javascript";
      if (code.match(/^interface |^type .*= |^import.*from/m)) return "typescript";
      if (code.match(/^<!DOCTYPE|^<html/i)) return "html";
      if (code.match(/^[.#][\w-]+\s*\{/m)) return "css";
      if (code.match(/^\{|\[/)) return "json";
      if (code.match(/^---\n|^apiVersion:/m)) return "yaml";
      if (code.match(/^\[[\w.]+\]/m)) return "toml";
      if (code.match(/^FROM |^RUN |^COPY /m)) return "dockerfile";
      if (code.match(/^#!/)) return "shell";
      return "";
    },

    _isDiff(str) {
      return str.includes("@@") && (str.includes("---") || str.includes("+++"));
    },

    _parseDiff(str) {
      const hunks = [];
      const parts = str.split(/^(@@[^@]+@@.*$)/m);
      for (let i = 1; i < parts.length; i += 2) {
        const header = parts[i];
        const body = parts[i + 1] || "";
        const lines = body.split("\n").filter(l => l !== "").map(l => {
          if (l.startsWith("+")) return { type: "add", text: l.substring(1) };
          if (l.startsWith("-")) return { type: "remove", text: l.substring(1) };
          return { type: "ctx", text: l.startsWith(" ") ? l.substring(1) : l };
        });
        hunks.push({ header, lines });
      }
      return hunks;
    },

    tabLabel(name) {
      const labels = { code: "Code", media: "Media", html: "HTML Preview", diff: "Diff" };
      return labels[name] || name;
    },

    tabIcon(name) {
      const icons = { code: "code", media: "image", html: "public", diff: "difference" };
      return icons[name] || "description";
    }
  });

  // Initialize resize handle and restore saved state once DOM is ready
  requestAnimationFrame(() => {
    setTimeout(() => {
      const store = Alpine.store("livePreview");
      if (!store) return;
      store.initResize();

      // Restore open state and width from localStorage
      const wasOpen = localStorage.getItem("lp-open");
      if (wasOpen === "1") {
        store.open();
      }
    }, 1000);
  });
}

// Register store — handle both cases: Alpine already loaded, or not yet
if (globalThis.Alpine) {
  _registerStore();
} else {
  document.addEventListener("alpine:init", _registerStore);
}
