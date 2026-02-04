/**
 * Live Preview Panel Store
 * Separates markdown text from code blocks.
 * Renders markdown via marked.js, highlights code with neon colors.
 *
 * Modes:
 *   - "docked"   : inline flexbox inside .container (default)
 *   - "detached" : floating popup window (drag anywhere, dual monitors)
 */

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
      this.activeTab = "code";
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
      this.tabs = [];
      this.isStreaming = false;
      this.totalUpdates = 0;
      if (this.mode === "detached") this._syncPopup();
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
    _highlightCode(code, lang) {
      const esc = this._escHtml(code);
      const lines = esc.split("\n");
      return lines.map(line => this._highlightLine(line, lang)).join("\n");
    },

    _highlightLine(line, lang) {
      // Comments
      line = line.replace(/(\/\/.*$|#.*$)/g, '<span class="neon-comment">$1</span>');
      // Strings (double and single quoted)
      line = line.replace(/(&quot;[^&]*?&quot;|&#x27;[^&]*?&#x27;|"[^"]*?"|'[^']*?')/g, '<span class="neon-string">$1</span>');
      // Template literals
      line = line.replace(/(`[^`]*?`)/g, '<span class="neon-string">$1</span>');
      // Numbers
      line = line.replace(/\b(\d+\.?\d*)\b/g, '<span class="neon-number">$1</span>');
      // Keywords
      line = line.replace(/\b(import|from|export|default|const|let|var|function|async|await|return|if|else|for|while|do|switch|case|break|continue|try|catch|finally|throw|new|class|extends|super|this|typeof|instanceof|in|of|yield|delete|void|static|get|set|def|fn|pub|mod|use|struct|enum|impl|trait|match|loop|mut|ref|self|crate|where|type|interface|as|is|not|and|or|True|False|None|with|elif|except|raise|pass|lambda|global|nonlocal)\b/g, '<span class="neon-keyword">$1</span>');
      // Built-in types / special
      line = line.replace(/\b(String|str|int|float|bool|Vec|Option|Result|Some|None|Ok|Err|true|false|null|undefined|NaN|Infinity|console|window|document|Math|Array|Object|Promise|Map|Set|Error)\b/g, '<span class="neon-type">$1</span>');
      // Function calls
      line = line.replace(/\b([a-zA-Z_]\w*)\s*\(/g, '<span class="neon-func">$1</span>(');
      // Decorators / attributes
      line = line.replace(/(^|\s)(@\w+)/g, '$1<span class="neon-decorator">$2</span>');
      // Operators
      line = line.replace(/(=&gt;|&lt;=|&gt;=|===|!==|==|!=|&amp;&amp;|\|\||=&gt;|\+\+|--|\.\.\.|\.\.|::|-&gt;)/g, '<span class="neon-operator">$1</span>');
      return line;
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
    <div id="popup-html-wrap" style="display:none;height:100%;"><iframe id="popup-html-iframe" class="lp-iframe-view" sandbox="allow-scripts allow-same-origin" title="HTML Preview"></iframe></div>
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
      return s.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#x27;");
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
