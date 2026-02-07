// message actions and components
import { store as imageViewerStore } from "../components/modals/image-viewer/image-viewer-store.js";
import { marked } from "../vendor/marked/marked.esm.js";
// Lazy-load neon highlighter — dynamic import so a load failure never breaks messages
let _neonHL = null;
import("./neon-highlight.js").then(m => { _neonHL = m; }).catch(() => {
  console.warn("[messages] neon-highlight.js not available, code blocks will render plain");
});
import { store as _messageResizeStore } from "/components/messages/resize/message-resize-store.js"; // keep here, required in html
import { store as attachmentsStore } from "/components/chat/attachments/attachmentsStore.js";
import { addActionButtonsToElement } from "/components/messages/action-buttons/simple-action-buttons.js";
import { store as processGroupStore } from "/components/messages/process-group/process-group-store.js";
import { store as preferencesStore } from "/components/sidebar/bottom/preferences/preferences-store.js?v=7";
import { formatDuration } from "./time-utils.js";

const chatHistory = document.getElementById("chat-history");

let messageGroup = null;
let currentProcessGroup = null; // Track current process group for collapsible UI
let currentDelegationSteps = {}; // Track delegation steps by agent number for nesting

/**
 * Resolve tool name from kvps, existing attribute, or previous siblings
 * For 'tool' type steps, inherits from preceding step if not directly available
 */
function resolveToolName(type, kvps, stepElement) {
  // Direct from kvps
  if (kvps?.tool_name) return kvps.tool_name;
  
  // Keep existing if present (for non-tool types during updates)
  if (type !== 'tool' && stepElement?.hasAttribute('data-tool-name')) {
    return stepElement.getAttribute('data-tool-name');
  }
  
  // Inherit from previous sibling (for tool steps)
  if (type === 'tool' && stepElement) {
    let prev = stepElement.previousElementSibling;
    while (prev) {
      if (prev.hasAttribute('data-tool-name')) {
        return prev.getAttribute('data-tool-name');
      }
      prev = prev.previousElementSibling;
    }
  }
  
  return null;
}

/**
 * Update status badge text content
 */
function updateBadgeText(badge, newCode) {
  if (!badge) return;
  badge.textContent = newCode;
}

// Process types that should be grouped into collapsible sections
const PROCESS_TYPES = ['agent', 'tool', 'code_exe', 'browser', 'progress', 'info', 'hint', 'util', 'warning', 'genui'];
// Main types that should always be visible (not collapsed)
const MAIN_TYPES = ['user', 'response', 'error', 'rate_limit'];

export function setMessage(id, type, heading, content, temp, kvps = null, timestamp = null, durationMs = null, agentNumber = 0) {
  // Check if this is a process type message
  const isProcessType = PROCESS_TYPES.includes(type);
  const isMainType = MAIN_TYPES.includes(type);
  
  // Search for the existing message container by id
  let messageContainer = document.getElementById(`message-${id}`);
  let processStepElement = document.getElementById(`process-step-${id}`);
  let isNewMessage = false;

  // For user messages, close current process group FIRST (start fresh for next interaction)
  if (type === "user") {
    currentProcessGroup = null;
    currentDelegationSteps = {}; // Clear delegation tracking
  }

  // For process types, check if we should add to process group
  if (isProcessType) {
    if (processStepElement) {
      // Update existing process step
      updateProcessStep(processStepElement, id, type, heading, content, kvps, durationMs, agentNumber);
      return processStepElement;
    }
    
    // Create or get process group for current interaction
    if (!currentProcessGroup || !document.getElementById(currentProcessGroup.id)) {
      currentProcessGroup = createProcessGroup(id);
      chatHistory.appendChild(currentProcessGroup);
    }
    
    // Add step to current process group
    processStepElement = addProcessStep(currentProcessGroup, id, type, heading, content, kvps, timestamp, durationMs, agentNumber);
    return processStepElement;
  }

  // For subordinate agent responses (A1, A2, ...), treat as a process step instead of main response
  // agentNumber: 0 = main agent, 1+ = subordinate agents
  // Note: subordinate "response" is a completion marker with content
  if (type === "response" && agentNumber !== 0) {
    if (processStepElement) {
      updateProcessStep(processStepElement, id, "response", heading, content, kvps, durationMs, agentNumber);
      return processStepElement;
    }
    
    // Create or get process group for current interaction
    if (!currentProcessGroup || !document.getElementById(currentProcessGroup.id)) {
      currentProcessGroup = createProcessGroup(id);
      chatHistory.appendChild(currentProcessGroup);
    }
    
    // Add subordinate response as a response step (special type to show content)
    processStepElement = addProcessStep(currentProcessGroup, id, "response", heading, content, kvps, timestamp, durationMs, agentNumber);
    return processStepElement;
  }

  // For main agent (root) response, embed the current process group and mark as complete
  if (type === "response" && currentProcessGroup) {
    const processGroupToEmbed = currentProcessGroup;
    // Keep currentProcessGroup reference - subsequent process messages go to same group
    
    // Mark process group as complete (END state)
    markProcessGroupComplete(processGroupToEmbed, heading);
    
    if (!messageContainer) {
      // Create new container with embedded process group
      messageContainer = createResponseContainerWithProcessGroup(id, processGroupToEmbed);
      isNewMessage = true;
    } else {
      // Check if already embedded
      const existingEmbedded = messageContainer.querySelector(".process-group");
      if (!existingEmbedded && processGroupToEmbed) {
        embedProcessGroup(messageContainer, processGroupToEmbed);
      }
    }
  }

  if (!messageContainer) {
    // Create a new container if not found
    isNewMessage = true;
    const sender = type === "user" ? "user" : "ai";
    messageContainer = document.createElement("div");
    messageContainer.id = `message-${id}`;
    messageContainer.classList.add("message-container", `${sender}-container`);
  }

  const handler = getHandler(type);
  handler(messageContainer, id, type, heading, content, temp, kvps);

  // If this is a new message, handle DOM insertion
  if (!document.getElementById(`message-${id}`)) {
    // message type visual grouping
    const groupTypeMap = {
      user: "right",
      info: "mid",
      warning: "mid",
      error: "mid",
      rate_limit: "mid",
      util: "mid",
      hint: "mid",
      // anything else is "left"
    };
    //force new group on these types
    const groupStart = {
      response: true, // response starts a new group
      user: true, // user message starts a new group (each user message should be separate)
      // anything else is false
    };

    const groupType = groupTypeMap[type] || "left";

    // here check if messageGroup is still in DOM, if not, then set it to null (context switch)
    if (messageGroup && !document.getElementById(messageGroup.id))
      messageGroup = null;

    if (
      !messageGroup || // no group yet exists
      groupStart[type] || // message type forces new group
      groupType != messageGroup.getAttribute("data-group-type") // message type changes group
    ) {
      messageGroup = document.createElement("div");
      messageGroup.id = `message-group-${id}`;
      messageGroup.classList.add(`message-group`, `message-group-${groupType}`);
      messageGroup.setAttribute("data-group-type", groupType);
    }
    messageGroup.appendChild(messageContainer);
    chatHistory.appendChild(messageGroup);
  }

  // Simplified implementation - no setup needed

  return messageContainer;
}

// Legacy copy button functions removed - now using action buttons component

export function getHandler(type) {
  switch (type) {
    case "user":
      return drawMessageUser;
    case "agent":
      return drawMessageAgent;
    case "response":
      return drawMessageResponse;
    case "tool":
      return drawMessageTool;
    case "code_exe":
      return drawMessageCodeExe;
    case "browser":
      return drawMessageBrowser;
    case "warning":
      return drawMessageWarning;
    case "rate_limit":
      return drawMessageWarning;
    case "error":
      return drawMessageError;
    case "info":
      return drawMessageInfo;
    case "util":
      return drawMessageUtil;
    case "hint":
      return drawMessageInfo;
    case "genui":
      return drawMessageGenUI;
    default:
      return drawMessageDefault;
  }
}

// draw a message with a specific type
export function _drawMessage(
  messageContainer,
  heading,
  content,
  temp,
  followUp,
  mainClass = "",
  kvps = null,
  messageClasses = [],
  contentClasses = [],
  latex = false,
  markdown = false,
  resizeBtns = true
) {
  // Find existing message div or create new one
  let messageDiv = messageContainer.querySelector(".message");
  if (!messageDiv) {
    messageDiv = document.createElement("div");
    messageDiv.classList.add("message");
    messageContainer.appendChild(messageDiv);
  }

  // Update message classes
  messageDiv.className = `message ${mainClass} ${messageClasses.join(" ")}`;

  // Handle heading (important for error/rate_limit messages that show context)
  if (heading) {
    let headingElement = messageDiv.querySelector(".msg-heading");
    if (!headingElement) {
      headingElement = document.createElement("div");
      headingElement.classList.add("msg-heading");
      messageDiv.insertBefore(headingElement, messageDiv.firstChild);
    }

    let headingH4 = headingElement.querySelector("h4");
    if (!headingH4) {
      headingH4 = document.createElement("h4");
      headingElement.appendChild(headingH4);
    }
    headingH4.innerHTML = convertIcons(escapeHTML(heading));
  } else {
    // Remove heading if it exists but heading is null/empty
    const existingHeading = messageDiv.querySelector(".msg-heading");
    if (existingHeading) {
      existingHeading.remove();
    }
  }

  // Find existing body div or create new one
  let bodyDiv = messageDiv.querySelector(".message-body");
  if (!bodyDiv) {
    bodyDiv = document.createElement("div");
    bodyDiv.classList.add("message-body");
    messageDiv.appendChild(bodyDiv);
  }

  // reapply scroll position or autoscroll
  const scroller = new Scroller(bodyDiv);

  // Handle KVPs incrementally
  drawKvpsIncremental(bodyDiv, kvps, false);

  // Handle content
  if (content && content.trim().length > 0) {
    if (markdown) {
      let contentDiv = bodyDiv.querySelector(".msg-content");
      if (!contentDiv) {
        contentDiv = document.createElement("div");
        bodyDiv.appendChild(contentDiv);
      }
      contentDiv.className = `msg-content ${contentClasses.join(" ")}`;

      let spanElement = contentDiv.querySelector("span");
      if (!spanElement) {
        spanElement = document.createElement("span");
        contentDiv.appendChild(spanElement);
      }

      let processedContent = content;
      processedContent = convertImageTags(processedContent);
      processedContent = convertImgFilePaths(processedContent);
      processedContent = marked.parse(processedContent, { breaks: true });
      processedContent = convertPathsToLinks(processedContent);
      processedContent = addBlankTargetsToLinks(processedContent);

      spanElement.innerHTML = processedContent;

      // Neon syntax highlighting for fenced code blocks (only if module loaded)
      if (_neonHL) {
        spanElement.querySelectorAll("pre > code").forEach((codeEl) => {
          const pre = codeEl.parentElement;
          // Detect language from class (marked adds "language-xxx")
          let lang = "";
          for (const cls of codeEl.classList) {
            if (cls.startsWith("language-")) {
              lang = cls.slice(9);
              break;
            }
          }
          // Get raw text, highlight, replace
          const raw = codeEl.textContent || "";
          codeEl.innerHTML = _neonHL.highlightCode(raw, lang);
          pre.classList.add("lp-neon-code");
        });
      }

      // Streaming cursor: append blinking cursor to last code block while temp
      if (temp) {
        const allPres = spanElement.querySelectorAll("pre.lp-neon-code");
        if (allPres.length > 0) {
          const lastPre = allPres[allPres.length - 1];
          if (!lastPre.querySelector(".lp-cursor")) {
            const cursor = document.createElement("span");
            cursor.className = "lp-cursor";
            lastPre.appendChild(cursor);
          }
        }
      }

      // KaTeX rendering for markdown
      if (latex) {
        spanElement.querySelectorAll("latex").forEach((element) => {
          katex.render(element.innerHTML, element, {
            throwOnError: false,
          });
        });
      }

      // Ensure action buttons exist (agent messages get refresh button)
      addActionButtonsToElement(bodyDiv, { isAgent: true });
      adjustMarkdownRender(contentDiv);

    } else {
      let preElement = bodyDiv.querySelector(".msg-content");
      if (!preElement) {
        preElement = document.createElement("pre");
        preElement.classList.add("msg-content", ...contentClasses);
        preElement.style.whiteSpace = "pre-wrap";
        preElement.style.wordBreak = "break-word";
        bodyDiv.appendChild(preElement);
      } else {
        // Update classes
        preElement.className = `msg-content ${contentClasses.join(" ")}`;
      }

      let spanElement = preElement.querySelector("span");
      if (!spanElement) {
        spanElement = document.createElement("span");
        preElement.appendChild(spanElement);
      }

      spanElement.innerHTML = convertHTML(content);

      // Ensure action buttons exist (agent messages get refresh button)
      addActionButtonsToElement(bodyDiv, { isAgent: true });

    }
  } else {
    // Remove content if it exists but content is empty
    const existingContent = bodyDiv.querySelector(".msg-content");
    if (existingContent) {
      existingContent.remove();
    }
  }

  // reapply scroll position or autoscroll
  scroller.reApplyScroll();

  if (followUp) {
    messageContainer.classList.add("message-followup");
  }

  return messageDiv;
}

export function addBlankTargetsToLinks(str) {
  const doc = new DOMParser().parseFromString(str, "text/html");

  doc.querySelectorAll("a").forEach((anchor) => {
    const href = anchor.getAttribute("href") || "";
    if (
      href.startsWith("#") ||
      href.trim().toLowerCase().startsWith("javascript")
    )
      return;
    if (
      !anchor.hasAttribute("target") ||
      anchor.getAttribute("target") === ""
    ) {
      anchor.setAttribute("target", "_blank");
    }

    const rel = (anchor.getAttribute("rel") || "").split(/\s+/).filter(Boolean);
    if (!rel.includes("noopener")) rel.push("noopener");
    if (!rel.includes("noreferrer")) rel.push("noreferrer");
    anchor.setAttribute("rel", rel.join(" "));
  });
  return doc.body.innerHTML;
}

export function drawMessageDefault(
  messageContainer,
  id,
  type,
  heading,
  content,
  temp,
  kvps = null
) {
  _drawMessage(
    messageContainer,
    heading,
    content,
    temp,
    false,
    "message-default",
    kvps,
    ["message-ai"],
    ["msg-json"],
    false,
    false
  );
}

export function drawMessageAgent(
  messageContainer,
  id,
  type,
  heading,
  content,
  temp,
  kvps = null
) {
  // Override default agent name A0 to Fusion
  if (heading === "A0" || heading === "AO") {
    heading = "Fusion";
  }

  let kvpsFlat = null;
  if (kvps) {
    kvpsFlat = { ...kvps, ...(kvps["tool_args"] || {}) };
    delete kvpsFlat["tool_args"];
  }

  _drawMessage(
    messageContainer,
    heading,
    content,
    temp,
    false,
    "message-agent",
    kvpsFlat,
    ["message-ai"],
    [],
    false,
    true
  );
}

export function drawMessageResponse(
  messageContainer,
  id,
  type,
  heading,
  content,
  temp,
  kvps = null
) {
  // Override default agent name A0 to Fusion
  if (heading === "A0" || heading === "AO") {
    heading = "Fusion";
  }

  _drawMessage(
    messageContainer,
    heading,
    content,
    temp,
    true,
    "message-agent-response",
    null,
    ["message-ai"],
    [],
    true,
    true
  );
}

export function drawMessageDelegation(
  messageContainer,
  id,
  type,
  heading,
  content,
  temp,
  kvps = null
) {
  _drawMessage(
    messageContainer,
    heading,
    content,
    temp,
    true,
    "message-agent-delegation",
    kvps,
    ["message-ai", "message-agent"],
    [],
    true,
    false
  );
}

export function drawMessageUser(
  messageContainer,
  id,
  type,
  heading,
  content,
  temp,
  kvps = null,
  latex = false
) {
  // Find existing message div or create new one
  let messageDiv = messageContainer.querySelector(".message");
  if (!messageDiv) {
    messageDiv = document.createElement("div");
    messageDiv.classList.add("message", "message-user");
    messageContainer.appendChild(messageDiv);
  } else {
    // Ensure it has the correct classes if it already exists
    messageDiv.className = "message message-user";
  }

  // Show "THE CREATOR" label for user messages
  let headingElement = messageDiv.querySelector(".msg-heading");
  if (!headingElement) {
    headingElement = document.createElement("div");
    headingElement.classList.add("msg-heading");
    messageDiv.insertBefore(headingElement, messageDiv.firstChild);
  }
  headingElement.innerHTML = `<h4 class="creator-heading">THE CREATOR</h4>`;

  // Handle content
  let textDiv = messageDiv.querySelector(".message-text");
  if (content && content.trim().length > 0) {
    if (!textDiv) {
      textDiv = document.createElement("div");
      textDiv.classList.add("message-text");
      messageDiv.appendChild(textDiv);
    }
    let spanElement = textDiv.querySelector("pre");
    if (!spanElement) {
      spanElement = document.createElement("pre");
      textDiv.appendChild(spanElement);
    }
    spanElement.innerHTML = escapeHTML(content);
    // Add action buttons at the bottom for user messages
    let btnContainer = textDiv.querySelector(".action-buttons");
    if (!btnContainer) {
      addActionButtonsToElement(textDiv);
      btnContainer = textDiv.querySelector(".action-buttons");
      if (btnContainer) textDiv.appendChild(btnContainer);
    }
  } else {
    if (textDiv) textDiv.remove();
  }

  // Handle attachments
  let attachmentsContainer = messageDiv.querySelector(".attachments-container");
  if (kvps && kvps.attachments && kvps.attachments.length > 0) {
    if (!attachmentsContainer) {
      attachmentsContainer = document.createElement("div");
      attachmentsContainer.classList.add("attachments-container");
      messageDiv.appendChild(attachmentsContainer);
    }
    // Important: Clear existing attachments to re-render, preventing duplicates on update
    attachmentsContainer.innerHTML = ""; 

    kvps.attachments.forEach((attachment) => {
      const attachmentDiv = document.createElement("div");
      attachmentDiv.classList.add("attachment-item");

      const displayInfo = attachmentsStore.getAttachmentDisplayInfo(attachment);

      if (displayInfo.isImage) {
        attachmentDiv.classList.add("image-type");

        const img = document.createElement("img");
        img.src = displayInfo.previewUrl;
        img.alt = displayInfo.filename;
        img.classList.add("attachment-preview");
        img.style.cursor = "pointer";

        attachmentDiv.appendChild(img);
      } else {
        // Render as file tile with title and icon
        attachmentDiv.classList.add("file-type");

        // File icon
        if (
          displayInfo.previewUrl &&
          displayInfo.previewUrl !== displayInfo.filename
        ) {
          const iconImg = document.createElement("img");
          iconImg.src = displayInfo.previewUrl;
          iconImg.alt = `${displayInfo.extension} file`;
          iconImg.classList.add("file-icon");
          attachmentDiv.appendChild(iconImg);
        }

        // File title
        const fileTitle = document.createElement("div");
        fileTitle.classList.add("file-title");
        fileTitle.textContent = displayInfo.filename;

        attachmentDiv.appendChild(fileTitle);
      }

      attachmentDiv.addEventListener("click", displayInfo.clickHandler);

      attachmentsContainer.appendChild(attachmentDiv);
    });
  } else {
    if (attachmentsContainer) attachmentsContainer.remove();
  }
  // The messageDiv is already appended or updated, no need to append again
}

export function drawMessageTool(
  messageContainer,
  id,
  type,
  heading,
  content,
  temp,
  kvps = null
) {
  _drawMessage(
    messageContainer,
    heading,
    content,
    temp,
    true,
    "message-tool",
    kvps,
    ["message-ai"],
    ["msg-output"],
    false,
    true
  );
}

export function drawMessageCodeExe(
  messageContainer,
  id,
  type,
  heading,
  content,
  temp,
  kvps = null
) {
  _drawMessage(
    messageContainer,
    heading,
    content,
    temp,
    true,
    "message-code-exe",
    null,
    ["message-ai"],
    [],
    false,
    true
  );
}

export function drawMessageBrowser(
  messageContainer,
  id,
  type,
  heading,
  content,
  temp,
  kvps = null
) {
  _drawMessage(
    messageContainer,
    heading,
    content,
    temp,
    true,
    "message-browser",
    kvps,
    ["message-ai"],
    [],
    false,
    true
  );
}

export function drawMessageAgentPlain(
  mainClass,
  messageContainer,
  id,
  type,
  heading,
  content,
  temp,
  kvps = null
) {
  _drawMessage(
    messageContainer,
    heading,
    content,
    temp,
    false,
    mainClass,
    kvps,
    [],
    [],
    false,
    false
  );
  messageContainer.classList.add("center-container");
}

export function drawMessageInfo(
  messageContainer,
  id,
  type,
  heading,
  content,
  temp,
  kvps = null
) {
  return drawMessageAgentPlain(
    "message-info",
    messageContainer,
    id,
    type,
    heading,
    content,
    temp,
    kvps
  );
}

export function drawMessageUtil(
  messageContainer,
  id,
  type,
  heading,
  content,
  temp,
  kvps = null
) {
  _drawMessage(
    messageContainer,
    heading,
    content,
    temp,
    false,
    "message-util",
    kvps,
    [],
    ["msg-json"],
    false,
    false
  );
  messageContainer.classList.add("center-container");
}

export function drawMessageWarning(
  messageContainer,
  id,
  type,
  heading,
  content,
  temp,
  kvps = null
) {
  return drawMessageAgentPlain(
    "message-warning",
    messageContainer,
    id,
    type,
    heading,
    content,
    temp,
    kvps
  );
}

export function drawMessageGenUI(
  messageContainer,
  id,
  type,
  heading,
  content,
  temp,
  kvps = null
) {
  _drawMessage(
    messageContainer,
    heading || "GenUI Dashboard",
    content,
    temp,
    false,
    "message-genui",
    kvps,
    ["message-ai"],
    [],
    false,
    true
  );
  // If there's dashboard data in kvps, trigger the genui store update
  if (kvps && kvps.dashboard) {
    try {
      document.dispatchEvent(new CustomEvent("genui-dashboard-update", { detail: kvps.dashboard }));
    } catch (_e) { /* genui store not loaded */ }
  }
}

export function drawMessageError(
  messageContainer,
  id,
  type,
  heading,
  content,
  temp,
  kvps = null
) {
  return drawMessageAgentPlain(
    "message-error",
    messageContainer,
    id,
    type,
    heading,
    content,
    temp,
    kvps
  );
}

/**
 * Render a KVP value string with markdown + neon syntax highlighting.
 * Detects JSON/code and wraps in fences if needed. Returns a DOM element.
 */
function renderFormattedValue(value) {
  if (typeof value !== "string") value = String(value);

  const trimmed = value.trim();
  let markdownText = value;

  // If value has no markdown code fences, detect JSON/code and wrap it
  const hasCodeFence = /^```/m.test(trimmed);
  if (!hasCodeFence && trimmed.length > 2) {
    const looksLikeJSON =
      (trimmed.startsWith("{") && trimmed.endsWith("}")) ||
      (trimmed.startsWith("[") && trimmed.endsWith("]"));
    if (looksLikeJSON) {
      markdownText = "```json\n" + value + "\n```";
    } else if (
      /^(function |const |let |var |import |export |class |def |async |<!DOCTYPE|<html|<div|<script)/.test(trimmed)
    ) {
      markdownText = "```\n" + value + "\n```";
    }
  }

  // Parse markdown
  let html = marked.parse(markdownText, { breaks: true });
  html = convertPathsToLinks(html);
  html = addBlankTargetsToLinks(html);

  // Create container
  const container = document.createElement("div");
  container.className = "kvp-formatted";
  container.innerHTML = html;

  // Apply neon syntax highlighting to code blocks
  if (_neonHL) {
    container.querySelectorAll("pre > code").forEach((codeEl) => {
      const pre = codeEl.parentElement;
      let lang = "";
      for (const cls of codeEl.classList) {
        if (cls.startsWith("language-")) {
          lang = cls.slice(9);
          break;
        }
      }
      const raw = codeEl.textContent || "";
      codeEl.innerHTML = _neonHL.highlightCode(raw, lang);
      pre.classList.add("lp-neon-code");
    });
  }

  return container;
}

function drawKvps(container, kvps, latex) {
  if (kvps) {
    const table = document.createElement("table");
    table.classList.add("msg-kvps");
    for (let [key, value] of Object.entries(kvps)) {
      const row = table.insertRow();
      row.classList.add("kvps-row");
      // Skip reasoning
      if (key === "reasoning") continue;
      if (key === "thoughts")
        // TODO: find a better way to determine special class assignment
        row.classList.add("msg-thoughts");

      const th = row.insertCell();
      th.textContent = convertToTitleCase(key);
      th.classList.add("kvps-key");

      const td = row.insertCell();
      const tdiv = document.createElement("div");
      tdiv.classList.add("kvps-val");
      td.appendChild(tdiv);

      if (Array.isArray(value)) {
        for (const item of value) {
          addValue(item);
        }
      } else {
        addValue(value);
      }

      addActionButtonsToElement(tdiv);

      // autoscroll the KVP value if needed
      // if (getAutoScroll()) #TODO needs a better redraw system
      setTimeout(() => {
        tdiv.scrollTo({ top: tdiv.scrollHeight, behavior: "smooth" });
      }, 0);

      function addValue(value) {
        if (typeof value === "object") value = JSON.stringify(value, null, 2);

        if (typeof value === "string" && value.startsWith("img://")) {
          const imgElement = document.createElement("img");
          imgElement.classList.add("kvps-img");
          imgElement.src = value.replace("img://", "/image_get?path=");
          imgElement.alt = "Image Attachment";
          tdiv.appendChild(imgElement);

          // Add click handler and cursor change
          imgElement.style.cursor = "pointer";
          imgElement.addEventListener("click", () => {
            openImageModal(imgElement.src, 1000);
          });
        } else {
          const rendered = renderFormattedValue(value);
          tdiv.appendChild(rendered);

          // KaTeX rendering for markdown
          if (latex) {
            rendered.querySelectorAll("latex").forEach((element) => {
              katex.render(element.innerHTML, element, {
                throwOnError: false,
              });
            });
          }
        }
      }
    }
    container.appendChild(table);
  }
}

function drawKvpsIncremental(container, kvps, latex) {
  if (kvps) {
    // Find existing table or create new one
    let table = container.querySelector(".msg-kvps");
    if (!table) {
      table = document.createElement("table");
      table.classList.add("msg-kvps");
      container.appendChild(table);
    }

    // Get all current rows for comparison
    let existingRows = table.querySelectorAll(".kvps-row");
    // Filter out reasoning
    const kvpEntries = Object.entries(kvps).filter(([key]) => key !== "reasoning");

    // Update or create rows as needed
    kvpEntries.forEach(([key, value], index) => {
      let row = existingRows[index];

      if (!row) {
        // Create new row if it doesn't exist
        row = table.insertRow();
        row.classList.add("kvps-row");
      }

      // Update row classes
      row.className = "kvps-row";
      if (key === "thoughts") {
        row.classList.add("msg-thoughts");
      }

      // Handle key cell
      let th = row.querySelector(".kvps-key");
      if (!th) {
        th = row.insertCell(0);
        th.classList.add("kvps-key");
      }
      th.textContent = convertToTitleCase(key);

      // Handle value cell
      let td = row.cells[1];
      if (!td) {
        td = row.insertCell(1);
      }

      let tdiv = td.querySelector(".kvps-val");
      if (!tdiv) {
        tdiv = document.createElement("div");
        tdiv.classList.add("kvps-val");
        td.appendChild(tdiv);
      }

      // reapply scroll position or autoscroll
      const scroller = new Scroller(tdiv);

      // Clear and rebuild content (for now - could be optimized further)
      tdiv.innerHTML = "";

      addActionButtonsToElement(tdiv);

      if (Array.isArray(value)) {
        for (const item of value) {
          addValue(item, tdiv);
        }
      } else {
        addValue(value, tdiv);
      }

      // reapply scroll position or autoscroll
      scroller.reApplyScroll();
    });

    // Remove extra rows if we have fewer kvps now
    while (existingRows.length > kvpEntries.length) {
      const lastRow = existingRows[existingRows.length - 1];
      lastRow.remove();
      existingRows = table.querySelectorAll(".kvps-row");
    }

    function addValue(value, tdiv) {
      if (typeof value === "object") value = JSON.stringify(value, null, 2);

      if (typeof value === "string" && value.startsWith("img://")) {
        const imgElement = document.createElement("img");
        imgElement.classList.add("kvps-img");
        imgElement.src = value.replace("img://", "/image_get?path=");
        imgElement.alt = "Image Attachment";
        tdiv.appendChild(imgElement);

        // Add click handler and cursor change
        imgElement.style.cursor = "pointer";
        imgElement.addEventListener("click", () => {
          imageViewerStore.open(imgElement.src, { refreshInterval: 1000 });
        });
      } else {
        const rendered = renderFormattedValue(value);
        tdiv.appendChild(rendered);

        // KaTeX rendering for markdown
        if (latex) {
          rendered.querySelectorAll("latex").forEach((element) => {
            katex.render(element.innerHTML, element, {
              throwOnError: false,
            });
          });
        }
      }
    }
  } else {
    // Remove table if kvps is null/empty
    const existingTable = container.querySelector(".msg-kvps");
    if (existingTable) {
      existingTable.remove();
    }
  }
}

function convertToTitleCase(str) {
  return str
    .replace(/_/g, " ") // Replace underscores with spaces
    .toLowerCase() // Convert the entire string to lowercase
    .replace(/\b\w/g, function (match) {
      return match.toUpperCase(); // Capitalize the first letter of each word
    });
}

/**
 * Clean text value by removing standalone bracket lines and trimming
 * Handles both strings and arrays (filters out bracket-only items)
 */
function cleanTextValue(value) {
  if (Array.isArray(value)) {
    return value
      .filter(item => item && String(item).trim() && !/^[\[\]]$/.test(String(item).trim()))
      .join("\n");
  }
  if (typeof value === "object" && value !== null) {
    return JSON.stringify(value, null, 2);
  }
  return String(value).replace(/^\s*[\[\]]\s*$/gm, "").trim();
}

function convertImageTags(content) {
  // Regular expression to match <image> tags and extract base64 content
  const imageTagRegex = /<image>(.*?)<\/image>/g;

  // Replace <image> tags with <img> tags with base64 source
  const updatedContent = content.replace(
    imageTagRegex,
    (match, base64Content) => {
      return `<img src="data:image/jpeg;base64,${base64Content}" alt="Image Attachment" style="max-width: 250px !important;"/>`;
    }
  );

  return updatedContent;
}

function convertHTML(str) {
  if (typeof str !== "string") str = JSON.stringify(str, null, 2);

  let result = escapeHTML(str);
  result = convertImageTags(result);
  result = convertPathsToLinks(result);
  return result;
}

function convertImgFilePaths(str) {
  return str.replace(/img:\/\//g, "/image_get?path=");
}

export function convertIcons(str) {
  return str.replace(
    /icon:\/\/([a-zA-Z0-9_]+)/g,
    '<span class="icon material-symbols-outlined">$1</span>'
  );
}

function escapeHTML(str) {
  const escapeChars = {
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    "'": "&#39;",
    '"': "&quot;",
  };
  return str.replace(/[&<>'"]/g, (char) => escapeChars[char]);
}

function convertPathsToLinks(str) {
  function generateLinks(match) {
    const parts = match.split("/");
    if (!parts[0]) parts.shift(); // drop empty element left of first "
    let conc = "";
    let html = "";
    for (const part of parts) {
      conc += "/" + part;
      html += `/<a href="#" class="path-link" onclick="openFileLink('${conc}');">${part}</a>`;
    }
    return html;
  }

  const prefix = `(?:^|[> \`'"\\n]|&#39;|&quot;)`;
  const folder = `[a-zA-Z0-9_\\/.\\-]`;
  const file = `[a-zA-Z0-9_\\-\\/]`;
  const suffix = `(?<!\\.)`;
  const pathRegex = new RegExp(
    `(?<=${prefix})\\/${folder}*${file}${suffix}`,
    "g"
  );

  // skip paths inside html tags, like <img src="/path/to/image">
  const tagRegex = /(<(?:[^<>"']+|"[^"]*"|'[^']*')*>)/g;

  return str
    .split(tagRegex) // keep tags & text separate
    .map((chunk) => {
      // if it *starts* with '<', it's a tag -> leave untouched
      if (chunk.startsWith("<")) return chunk;
      // otherwise run your link-generation
      return chunk.replace(pathRegex, generateLinks);
    })
    .join("");
}

function adjustMarkdownRender(element) {
  // find all tables in the element
  const elements = element.querySelectorAll("table");

  // wrap each with a div with class message-markdown-table-wrap
  elements.forEach((el) => {
    const wrapper = document.createElement("div");
    wrapper.className = "message-markdown-table-wrap";
    el.parentNode.insertBefore(wrapper, el);
    wrapper.appendChild(el);
  });
}

class Scroller {
  constructor(element) {
    this.element = element;
    this.wasAtBottom = this.isAtBottom();
  }

  isAtBottom(tolerance = 10) {
    const scrollHeight = this.element.scrollHeight;
    const clientHeight = this.element.clientHeight;
    const distanceFromBottom =
      scrollHeight - this.element.scrollTop - clientHeight;
    return distanceFromBottom <= tolerance;
  }

  reApplyScroll() {
    if (this.wasAtBottom) {
      this.element.scrollTo({ top: this.element.scrollHeight, behavior: "smooth" });
    }
  }
}

// ============================================
// Process Group Embedding Functions
// ============================================

/**
 * Create a response container with an embedded process group
 */
function createResponseContainerWithProcessGroup(id, processGroup) {
  const messageContainer = document.createElement("div");
  messageContainer.id = `message-${id}`;
  messageContainer.classList.add("message-container", "ai-container", "has-process-group");
  
  // Move process group from chatHistory into the container
  if (processGroup && processGroup.parentNode) {
    processGroup.parentNode.removeChild(processGroup);
  }
  
  // Process group will be the first child
  if (processGroup) {
    processGroup.classList.add("embedded");
    messageContainer.appendChild(processGroup);
  }
  
  return messageContainer;
}

/**
 * Embed a process group into an existing message container
 */
function embedProcessGroup(messageContainer, processGroup) {
  if (!messageContainer || !processGroup) return;
  
  // Remove from current parent
  if (processGroup.parentNode) {
    processGroup.parentNode.removeChild(processGroup);
  }
  
  // Add embedded class
  processGroup.classList.add("embedded");
  messageContainer.classList.add("has-process-group");
  
  // Insert at the beginning of the container
  const firstChild = messageContainer.firstChild;
  if (firstChild) {
    messageContainer.insertBefore(processGroup, firstChild);
  } else {
    messageContainer.appendChild(processGroup);
  }
}

// ============================================
// Process Group Functions
// ============================================

/**
 * Create a new collapsible process group
 */
function createProcessGroup(id) {
  const groupId = `process-group-${id}`;
  const group = document.createElement("div");
  group.id = groupId;
  group.classList.add("process-group");
  group.setAttribute("data-group-id", groupId);
  
  // Check initial expansion state from store (respects user preference)
  const initiallyExpanded = processGroupStore.isGroupExpanded(groupId);
  if (initiallyExpanded) {
    group.classList.add('expanded');
  }
  
  // Create header
  const header = document.createElement("div");
  header.classList.add("process-group-header");
  header.innerHTML = `
    <span class="expand-icon"></span>
    <span class="group-title">Processing...</span>
    <span class="status-badge status-gen status-active group-status">GEN</span>
    <span class="group-metrics">
      <span class="metric-time" title="Start time"><span class="material-symbols-outlined">schedule</span><span class="metric-value">--:--</span></span>
      <span class="metric-steps" title="Steps"><span class="material-symbols-outlined">footprint</span><span class="metric-value">0</span></span>
      <span class="metric-duration" title="Duration"><span class="material-symbols-outlined">timer</span><span class="metric-value">0s</span></span>
    </span>
  `;
  
  // Add click handler for expansion
  header.addEventListener("click", (e) => {
    processGroupStore.toggleGroup(groupId);
    const newState = processGroupStore.isGroupExpanded(groupId);
    group.classList.toggle("expanded", newState);
  });
  
  group.appendChild(header);
  
  // Create content container
  const content = document.createElement("div");
  content.classList.add("process-group-content");
  
  // Create steps container
  const steps = document.createElement("div");
  steps.classList.add("process-steps");
  content.appendChild(steps);
  
  group.appendChild(content);
  
  return group;
}

/**
 * Create or get nested container within a parent step
 */
function getNestedContainer(parentStep) {
  let nestedContainer = parentStep.querySelector(".process-nested-container");
  
  if (!nestedContainer) {
    // Create new container
    nestedContainer = document.createElement("div");
    nestedContainer.classList.add("process-nested-container");
    
    // Create inner wrapper for animation support
    const innerWrapper = document.createElement("div");
    innerWrapper.classList.add("process-nested-inner");
    nestedContainer.appendChild(innerWrapper);
    
    parentStep.appendChild(nestedContainer);
    parentStep.classList.add("has-nested-steps");
  }
  
  // Return the inner wrapper for appending steps
  const innerWrapper = nestedContainer.querySelector(".process-nested-inner");
  return innerWrapper || nestedContainer; // Fallback to container if wrapper missing
}

/**
 * Add a step to a process group
 */
function addProcessStep(group, id, type, heading, content, kvps, timestamp = null, durationMs = null, agentNumber = 0) {
  const groupId = group.getAttribute("data-group-id");
  let stepsContainer = group.querySelector(".process-steps");
  const isGroupCompleted = group.classList.contains("process-group-completed");
  
  // Create step element
  const step = document.createElement("div");
  step.id = `process-step-${id}`;
  step.classList.add("process-step");
  step.setAttribute("data-type", type);
  step.setAttribute("data-step-id", id);
  step.setAttribute("data-agent-number", agentNumber);
  
  // Resolve tool name (direct, inherited, or null)
  // For new steps, pass null as stepElement - inheritance uses stepsContainer query
  let toolNameToUse = kvps?.tool_name;
  if (type === 'tool' && !toolNameToUse) {
    const existingSteps = stepsContainer.querySelectorAll('.process-step[data-tool-name]');
    if (existingSteps.length > 0) {
      toolNameToUse = existingSteps[existingSteps.length - 1].getAttribute("data-tool-name");
    }
  }
  if (toolNameToUse) {
    step.setAttribute("data-tool-name", toolNameToUse);
  }
  
  // Store timestamp for duration calculation
  if (timestamp) {
    step.setAttribute("data-timestamp", timestamp);
    
    // Set group start time from first step
    if (!group.getAttribute("data-start-timestamp")) {
      group.setAttribute("data-start-timestamp", timestamp);
      // Update header with formatted datetime
      const timestampEl = group.querySelector(".group-timestamp");
      if (timestampEl) {
        timestampEl.textContent = formatDateTime(timestamp);
      }
    }
  }
  
  // Store duration from backend (used for final duration calculation)
  if (durationMs != null) {
    step.setAttribute("data-duration-ms", durationMs);
  }
  
  // Add message-util class for utility/info types (controlled by showUtils preference)
  if (type === "util" || type === "info" || type === "hint") {
    step.classList.add("message-util");
    // Apply current preference state
    if (preferencesStore.showUtils) {
      step.classList.add("show-util");
    }
  }
  
  // Get step info from heading (single source of truth: backend)
  const title = getStepTitle(heading, kvps, type);
  
  // Check if step should be expanded
  // Warning/error steps auto-expand to show content
  const isStepExpanded = processGroupStore.isStepExpanded(groupId, id) || 
                         (type === "warning" || type === "error");
  if (isStepExpanded) {
    step.classList.add("step-expanded");
  }
  
  // Create step header
  const stepHeader = document.createElement("div");
  stepHeader.classList.add("process-step-header");
  
  // Status code and color class from store (maps backend types)
  const statusCode = processGroupStore.getStepCode(type, toolNameToUse);
  const statusColorClass = processGroupStore.getStatusColorClass(type, toolNameToUse);
  
  // Add status color class to step for cascading --step-accent to internal icons
  step.classList.add(statusColorClass);
  
  const activeClass = isGroupCompleted ? "" : " status-active";
  stepHeader.innerHTML = `
    <span class="step-expand-icon"></span>
    <span class="status-badge ${statusColorClass}${activeClass}">${statusCode}</span>
    <span class="step-title">${escapeHTML(title)}</span>
  `;
  
  // Add click handler for step expansion
  stepHeader.addEventListener("click", (e) => {
    e.stopPropagation();
    processGroupStore.toggleStep(groupId, id);
    const newState = processGroupStore.isStepExpanded(groupId, id);
    // Explicitly add or remove the class based on state
    if (newState) {
      step.classList.add("step-expanded");
    } else {
      step.classList.remove("step-expanded");
    }
  });
  
  step.appendChild(stepHeader);
  
  // Create step detail container
  const detail = document.createElement("div");
  detail.classList.add("process-step-detail");
  
  const detailContent = document.createElement("div");
  detailContent.classList.add("process-step-detail-content");
  
  // Add content to detail
  renderStepDetailContent(detailContent, content, kvps, type);
  
  detail.appendChild(detailContent);
  step.appendChild(detail);
  
  // Track delegation steps for nesting
  if (toolNameToUse === "call_subordinate") {
    currentDelegationSteps[agentNumber] = step;
  }
  
  // Determine where to append the step (main list or nested in parent)
  let appendTarget = stepsContainer;
  
  // Check if this step belongs to a subordinate agent
  if (agentNumber > 0 && currentDelegationSteps[agentNumber - 1]) {
    const parentStep = currentDelegationSteps[agentNumber - 1];
    appendTarget = getNestedContainer(parentStep);
    step.classList.add("nested-step");
    
    // Auto-expand parent if this nested step is a warning/error
    if (type === "warning" || type === "error") {
      parentStep.classList.add("step-expanded");
    }
  }
  
  // Remove status-active from all previous steps (only the current step is active)
  const prevSteps = stepsContainer.querySelectorAll(".process-step .status-badge.status-active");
  prevSteps.forEach(badge => badge.classList.remove("status-active"));
  
  appendTarget.appendChild(step);
  
  // Update group header
  updateProcessGroupHeader(group);
  
  return step;
}

/**
 * Update an existing process step
 */
function updateProcessStep(stepElement, id, type, heading, content, kvps, durationMs = null, agentNumber = 0) {
  // Update title
  const titleEl = stepElement.querySelector(".step-title");
  if (titleEl) {
    const title = getStepTitle(heading, kvps, type);
    titleEl.textContent = title;
  }
  
  // Update duration from backend
  if (durationMs != null) {
    stepElement.setAttribute("data-duration-ms", durationMs);
  }
  
  // Update agent number if provided
  if (agentNumber !== undefined) {
    stepElement.setAttribute("data-agent-number", agentNumber);
  }
  
  // Resolve and update tool name + badge
  const toolNameToUse = resolveToolName(type, kvps, stepElement);
  if (toolNameToUse) {
    stepElement.setAttribute("data-tool-name", toolNameToUse);
    const newCode = processGroupStore.getStepCode(type, toolNameToUse);
    updateBadgeText(stepElement.querySelector(".status-badge"), newCode);
  }
  
  // Update detail content
  const detailContent = stepElement.querySelector(".process-step-detail-content");
  let skipFullRender = false;
  
  if (detailContent) {
    // For browser, update image src incrementally to avoid flashing
    if (type === "browser" && kvps?.screenshot) {
      const existingImg = detailContent.querySelector(".screenshot-img");
      const newSrc = kvps.screenshot.replace("img://", "/image_get?path=");
      if (existingImg) {
        // Only update if src actually changed
        if (!existingImg.src.endsWith(newSrc.split("?path=")[1])) {
          existingImg.src = newSrc;
        }
        // Skip full re-render to avoid flashing, but still update group header
        skipFullRender = true;
      }
    }
    
    if (!skipFullRender) {
      renderStepDetailContent(detailContent, content, kvps, type);
    }
  }
  
  // Update parent group header
  const group = stepElement.closest(".process-group");
  if (group) {
    updateProcessGroupHeader(group);
  }
}

/**
 * Get a concise title for a process step
 */
function getStepTitle(heading, kvps, type) {
  // Try to get a meaningful title from heading or kvps
  if (heading && heading.trim()) {
    return cleanStepTitle(heading, 80);
  }
  
  // For warnings/errors without heading, use content preview as title
  if ((type === "warning" || type === "error")) {
    // We'll show full content in detail, so just use type as title
    return type === "warning" ? "Warning" : "Error";
  }
  
  if (kvps) {
    // Try common fields for title
    if (kvps.tool_name) {
      const headline = kvps.headline ? cleanStepTitle(kvps.headline, 60) : '';
      return `${kvps.tool_name}${headline ? ': ' + headline : ''}`;
    }
    if (kvps.headline) {
      return cleanStepTitle(kvps.headline, 80);
    }
    if (kvps.query) {
      return truncateText(kvps.query, 80);
    }
    if (kvps.thoughts) {
      return truncateText(String(kvps.thoughts), 80);
    }
  }
  
  // Fallback: capitalize type (backend is source of truth)
  return type ? type.charAt(0).toUpperCase() + type.slice(1).replace(/_/g, ' ') : 'Process';
}

/**
 * Extract icon name from heading with icon:// prefix
 * Returns the icon name (e.g., "terminal") or null if no prefix found
 */
function extractIconFromHeading(heading) {
  if (!heading) return null;
  const match = String(heading).match(/^icon:\/\/([a-zA-Z0-9_]+)/);
  return match ? match[1] : null;
}

/**
 * Clean step title by removing icon:// prefixes and status phrases
 * Preserves agent markers (A1:, A2:, etc.) so users can see which subordinate agent is executing
 */
function cleanStepTitle(text, maxLength) {
  if (!text) return "";
  let cleaned = String(text);
  
  // Remove icon:// patterns (e.g., "icon://network_intelligence")
  cleaned = cleaned.replace(/icon:\/\/[a-zA-Z0-9_]+\s*/g, "");
  
  // Trim whitespace
  cleaned = cleaned.trim();
  
  return truncateText(cleaned, maxLength);
}

/**
 * Render content for step detail panel
 */
function renderStepDetailContent(container, content, kvps, type = null) {
  container.innerHTML = "";
  
  // Render content as markdown for response and agent types (code blocks, formatting)
  if ((type === "response" || type === "agent" || type === "tool") && content && content.trim()) {
    const responseDiv = document.createElement("div");
    responseDiv.classList.add("step-response-content");

    // Parse markdown
    let processedContent = content;
    processedContent = convertImageTags(processedContent);
    processedContent = convertImgFilePaths(processedContent);
    processedContent = marked.parse(processedContent, { breaks: true });
    processedContent = convertPathsToLinks(processedContent);
    processedContent = addBlankTargetsToLinks(processedContent);

    responseDiv.innerHTML = processedContent;

    // Neon syntax highlighting for fenced code blocks
    if (_neonHL) {
      responseDiv.querySelectorAll("pre > code").forEach((codeEl) => {
        const pre = codeEl.parentElement;
        let lang = "";
        for (const cls of codeEl.classList) {
          if (cls.startsWith("language-")) { lang = cls.slice(9); break; }
        }
        const raw = codeEl.textContent || "";
        codeEl.innerHTML = _neonHL.highlightCode(raw, lang);
        pre.classList.add("lp-neon-code");
      });
    }

    container.appendChild(responseDiv);
    if (type === "response") return;
    // For agent/tool types, also show kvps below the content
  }
  
  // Special handling for warning/error types - always show content prominently
  if ((type === "warning" || type === "error") && content && content.trim()) {
    const warningDiv = document.createElement("div");
    warningDiv.classList.add("step-warning-content");
    warningDiv.textContent = content;
    container.appendChild(warningDiv);
    // Don't return - also show kvps if present
  }
  
  // Special handling for code_exe type - render as terminal-style output
  if (type === "code_exe" && kvps) {
    const runtime = kvps.runtime || kvps.Runtime || "bash";
    const code = kvps.code || kvps.Code || "";
    const output = content || "";

    if (code || output) {
      const terminalDiv = document.createElement("div");
      terminalDiv.classList.add("step-terminal");

      // Show code with syntax highlighting
      if (code && code.trim()) {
        const codePre = document.createElement("pre");
        codePre.classList.add("terminal-code", "lp-neon-code");
        const codeEl = document.createElement("code");
        if (_neonHL) {
          codeEl.innerHTML = _neonHL.highlightCode(code, runtime);
        } else {
          codeEl.textContent = code;
        }
        codePre.appendChild(codeEl);
        terminalDiv.appendChild(codePre);
      }

      // Show output if present
      if (output && output.trim()) {
        const outputPre = document.createElement("pre");
        outputPre.classList.add("terminal-output");
        outputPre.textContent = truncateText(output, 4000);
        terminalDiv.appendChild(outputPre);
      }

      container.appendChild(terminalDiv);
    }
    
    // Still render thoughts if present (but not reasoning - that's native model thinking, not structured output)
    if (kvps.thoughts || kvps.thinking) {
      const thoughtKey = kvps.thoughts ? "thoughts" : "thinking";
      const thoughtValue = kvps[thoughtKey];
      renderThoughts(container, thoughtValue);
    }
    
    return;
  }
  
  // Add KVPs if present
  if (kvps && Object.keys(kvps).length > 0) {
    const kvpsDiv = document.createElement("div");
    kvpsDiv.classList.add("step-kvps");
    
    for (const [key, value] of Object.entries(kvps)) {
      // Skip internal/display keys
      if (key === "finished" || key === "attachments") continue;
      
      // Skip code_exe specific keys that we handle specially above
      if (type === "code_exe" && (key.toLowerCase() === "runtime" || key.toLowerCase() === "session" || key.toLowerCase() === "code")) {
        continue;
      }
      
      const lowerKey = key.toLowerCase();
      
      // Skip headline and tool_name - they're shown elsewhere
      if (lowerKey === "headline" || lowerKey === "tool_name") continue;
      
      // Skip query in agent steps - it's shown in the tool call step
      if (type === "agent" && lowerKey === "query") continue;
      
      // Special handling for thoughts - render with single lightbulb icon
      // Skip reasoning
      if (lowerKey === "reasoning") continue;
      if (lowerKey === "thoughts" || lowerKey === "thinking" || lowerKey === "reflection") {
        renderThoughts(kvpsDiv, value);
        continue;
      }
      
      // Special handling for tool_args - render only for tool/mcp types (skip for agent)
      if (lowerKey === "tool_args") {
        // Skip tool_args for agent steps - it's shown in the tool call step
        if (type === "agent") continue;
        
        if (typeof value !== "object" || value === null) continue;
        const argsDiv = document.createElement("div");
        argsDiv.classList.add("step-tool-args");
        
        // Icon mapping for common tool arguments
        const argIcons = {
          'query': 'search',
          'url': 'link',
          'path': 'folder',
          'file': 'description',
          'code': 'code',
          'command': 'terminal',
          'message': 'chat',
          'text': 'notes',
          'content': 'article',
          'name': 'label',
          'id': 'tag',
          'type': 'category',
          'document': 'description',
          'documents': 'folder_open',
          'queries': 'search'
        };
        
        for (const [argKey, argValue] of Object.entries(value)) {
          const argRow = document.createElement("div");
          argRow.classList.add("tool-arg-row");
          
          const argLabel = document.createElement("span");
          argLabel.classList.add("tool-arg-label");
          
          // Use icon if available, otherwise use text label
          const lowerArgKey = argKey.toLowerCase();
          if (argIcons[lowerArgKey]) {
            argLabel.innerHTML = `<span class="material-symbols-outlined">${argIcons[lowerArgKey]}</span>`;
          } else {
            argLabel.textContent = convertToTitleCase(argKey) + ":";
          }
          
          const argText = cleanTextValue(argValue);
          const isMarkdownContent = lowerArgKey === "text" && argText.includes("\n") && argText.length > 200
            && (/^#{1,3}\s/m.test(argText) || /^\|.*\|/m.test(argText) || /^[-*]\s/m.test(argText));
          const isCodeBlock = !isMarkdownContent && argText.includes("\n") && argText.length > 200;

          if (isMarkdownContent) {
            // Markdown content (e.g. response text) — render as formatted markdown
            const argVal = document.createElement("div");
            argVal.classList.add("tool-arg-value", "step-response-content");
            let rendered = convertImageTags(argText);
            rendered = convertImgFilePaths(rendered);
            rendered = marked.parse(rendered, { breaks: true });
            rendered = convertPathsToLinks(rendered);
            rendered = addBlankTargetsToLinks(rendered);
            argVal.innerHTML = rendered;
            if (_neonHL) {
              argVal.querySelectorAll("pre > code").forEach((codeEl) => {
                let lang = "";
                for (const cls of codeEl.classList) {
                  if (cls.startsWith("language-")) { lang = cls.slice(9); break; }
                }
                codeEl.innerHTML = _neonHL.highlightCode(codeEl.textContent || "", lang);
                codeEl.parentElement.classList.add("lp-neon-code");
              });
            }
            wrapOverflowTables(argVal);
            argRow.appendChild(argLabel);
            argRow.appendChild(argVal);
            argsDiv.appendChild(argRow);
          } else if (isCodeBlock) {
            // Multi-line code content — render as syntax-highlighted code block
            const argVal = document.createElement("div");
            argVal.classList.add("tool-arg-value", "tool-arg-code-block");
            const pre = document.createElement("pre");
            pre.classList.add("lp-neon-code", "tool-args-code");
            const codeEl = document.createElement("code");
            // Guess language from file_path sibling arg or content heuristics
            let lang = "";
            const filePath = value.file_path || value.path || "";
            if (filePath.endsWith(".py")) lang = "python";
            else if (filePath.endsWith(".js") || filePath.endsWith(".mjs")) lang = "javascript";
            else if (filePath.endsWith(".ts") || filePath.endsWith(".tsx")) lang = "typescript";
            else if (filePath.endsWith(".rs")) lang = "rust";
            else if (filePath.endsWith(".json")) lang = "json";
            else if (filePath.endsWith(".html") || filePath.endsWith(".htm")) lang = "html";
            else if (filePath.endsWith(".css")) lang = "css";
            else if (filePath.endsWith(".sh") || filePath.endsWith(".bash")) lang = "bash";
            else if (argText.trimStart().startsWith("#!/")) lang = "bash";
            else if (argText.includes("def ") || argText.includes("import ")) lang = "python";
            if (_neonHL) {
              codeEl.innerHTML = _neonHL.highlightCode(argText, lang);
            } else {
              codeEl.textContent = argText;
            }
            pre.appendChild(codeEl);
            argVal.appendChild(pre);
            argRow.appendChild(argLabel);
            argRow.appendChild(argVal);
            argsDiv.appendChild(argRow);
          } else {
            // Short value — render inline as before
            const argVal = document.createElement("span");
            argVal.classList.add("tool-arg-value");
            argVal.textContent = truncateText(argText, 500);
            argRow.appendChild(argLabel);
            argRow.appendChild(argVal);
            argsDiv.appendChild(argRow);
          }
        }
        
        kvpsDiv.appendChild(argsDiv);
        continue;
      }
      
      const kvpDiv = document.createElement("div");
      kvpDiv.classList.add("step-kvp");
      
      const keySpan = document.createElement("span");
      keySpan.classList.add("step-kvp-key");
      
      // Icon mapping for common kvp keys
      const kvpIcons = {
        'query': 'search',
        'url': 'link',
        'path': 'folder',
        'file': 'description',
        'code': 'code',
        'command': 'terminal',
        'message': 'chat',
        'text': 'notes',
        'content': 'article',
        'name': 'label',
        'id': 'tag',
        'type': 'category',
        'runtime': 'memory',
        'result': 'output',
        'progress': 'pending',
        'document': 'description',
        'documents': 'folder_open',
        'queries': 'search',
        'screenshot': 'image'
      };
      
      // lowerKey already defined above
      if (kvpIcons[lowerKey]) {
        keySpan.innerHTML = `<span class="material-symbols-outlined">${kvpIcons[lowerKey]}</span>`;
      } else {
        keySpan.textContent = convertToTitleCase(key) + ":";
      }
      
      const valueSpan = document.createElement("div");
      valueSpan.classList.add("step-kvp-value");
      
      if (typeof value === "string" && value.startsWith("img://")) {
        const imgElement = document.createElement("img");
        imgElement.classList.add("screenshot-img");
        imgElement.src = value.replace("img://", "/image_get?path=");
        imgElement.alt = "Image Attachment";
        imgElement.style.cursor = "pointer";
        imgElement.style.maxWidth = "100%";
        imgElement.style.display = "block";
        imgElement.style.marginTop = "4px";
        
        // Add click handler and cursor change
        imgElement.addEventListener("click", () => {
          imageViewerStore.open(imgElement.src, { name: "Image Attachment" });
        });
        
        valueSpan.appendChild(imgElement);
      } else {
        const valueText = cleanTextValue(value);
        const isMultiline = valueText.includes("\n") && valueText.length > 120;
        if (isMultiline) {
          // Multi-line content — render as markdown with code highlighting
          valueSpan.classList.add("step-kvp-value-rich");
          let rendered = convertImageTags(valueText);
          rendered = convertImgFilePaths(rendered);
          rendered = marked.parse(rendered, { breaks: true });
          rendered = convertPathsToLinks(rendered);
          rendered = addBlankTargetsToLinks(rendered);
          valueSpan.innerHTML = rendered;
          if (_neonHL) {
            valueSpan.querySelectorAll("pre > code").forEach((codeEl) => {
              let lang = "";
              for (const cls of codeEl.classList) {
                if (cls.startsWith("language-")) { lang = cls.slice(9); break; }
              }
              codeEl.innerHTML = _neonHL.highlightCode(codeEl.textContent || "", lang);
              codeEl.parentElement.classList.add("lp-neon-code");
            });
          }
        } else {
          valueSpan.textContent = truncateText(valueText, 2000);
        }
      }
      
      kvpDiv.appendChild(keySpan);
      kvpDiv.appendChild(valueSpan);
      kvpsDiv.appendChild(kvpDiv);
    }
    
    container.appendChild(kvpsDiv);
  }
  
  // Add main content if present — try to parse JSON and format nicely
  if (content && content.trim()) {
    let parsed = null;
    try {
      parsed = JSON.parse(content);
    } catch (e) {
      // Not JSON — might be plain text or already markdown
    }

    if (parsed && typeof parsed === "object") {
      // Structured JSON response — render formatted sections
      // Track which keys were already rendered via KVPs to avoid duplicates
      const kvpRenderedKeys = new Set();
      if (kvps) {
        for (const k of Object.keys(kvps)) {
          kvpRenderedKeys.add(k.toLowerCase());
        }
      }
      const structDiv = document.createElement("div");
      structDiv.classList.add("step-structured-content");

      // Thoughts — skip if already rendered via KVPs
      if (parsed.thoughts && !kvpRenderedKeys.has("thoughts") && !kvpRenderedKeys.has("thinking")) {
        renderThoughts(structDiv, parsed.thoughts);
      }

      // Headline — skip if already in KVPs
      if (parsed.headline && !kvpRenderedKeys.has("headline")) {
        const headDiv = document.createElement("div");
        headDiv.classList.add("step-headline-badge");
        headDiv.textContent = parsed.headline;
        structDiv.appendChild(headDiv);
      }

      // Tool call info — skip if already in KVPs
      if (parsed.tool_name && !kvpRenderedKeys.has("tool_name")) {
        const toolDiv = document.createElement("div");
        toolDiv.classList.add("step-tool-call");
        const toolLabel = document.createElement("span");
        toolLabel.classList.add("tool-call-label");
        toolLabel.innerHTML = `<span class="material-symbols-outlined" style="font-size:14px;vertical-align:middle">build</span> ${escapeHTML(parsed.tool_name)}`;
        toolDiv.appendChild(toolLabel);

        // Tool args with syntax highlighting — skip if already in KVPs
        if (parsed.tool_args && !kvpRenderedKeys.has("tool_args")) {
          const toolArgs = parsed.tool_args;

          // Response tool: render tool_args.text as formatted markdown
          if (parsed.tool_name === "response" && typeof toolArgs.text === "string" && toolArgs.text.trim()) {
            const mdDiv = document.createElement("div");
            mdDiv.classList.add("step-response-content");
            let rendered = toolArgs.text;
            rendered = convertImageTags(rendered);
            rendered = convertImgFilePaths(rendered);
            rendered = marked.parse(rendered, { breaks: true });
            rendered = convertPathsToLinks(rendered);
            rendered = addBlankTargetsToLinks(rendered);
            mdDiv.innerHTML = rendered;
            if (_neonHL) {
              mdDiv.querySelectorAll("pre > code").forEach((codeEl) => {
                let lang = "";
                for (const cls of codeEl.classList) {
                  if (cls.startsWith("language-")) { lang = cls.slice(9); break; }
                }
                codeEl.innerHTML = _neonHL.highlightCode(codeEl.textContent || "", lang);
                codeEl.parentElement.classList.add("lp-neon-code");
              });
            }
            wrapOverflowTables(mdDiv);
            toolDiv.appendChild(mdDiv);
          } else {

          const codeContent = toolArgs.content || toolArgs.code || toolArgs.text || "";
          const hasCodeContent = typeof codeContent === "string" && codeContent.includes("\n") && codeContent.length > 200;

          if (hasCodeContent) {
            // Render metadata args (file_path, method, etc.) separately from code content
            const metaArgs = {};
            let codeField = "";
            for (const [ak, av] of Object.entries(toolArgs)) {
              if ((ak === "content" || ak === "code") && av === codeContent) {
                codeField = ak;
              } else {
                metaArgs[ak] = av;
              }
            }
            // Show metadata as compact JSON
            if (Object.keys(metaArgs).length > 0) {
              const metaPre = document.createElement("pre");
              metaPre.classList.add("lp-neon-code", "tool-args-code");
              const metaCode = document.createElement("code");
              const metaJson = JSON.stringify(metaArgs, null, 2);
              if (_neonHL) {
                metaCode.innerHTML = _neonHL.highlightCode(metaJson, "json");
              } else {
                metaCode.textContent = metaJson;
              }
              metaPre.appendChild(metaCode);
              toolDiv.appendChild(metaPre);
            }
            // Render code content with language-aware highlighting
            const codePre = document.createElement("pre");
            codePre.classList.add("lp-neon-code", "tool-args-code");
            const codeEl = document.createElement("code");
            let lang = "";
            const fp = toolArgs.file_path || toolArgs.path || "";
            if (fp.endsWith(".py")) lang = "python";
            else if (fp.endsWith(".js") || fp.endsWith(".mjs")) lang = "javascript";
            else if (fp.endsWith(".ts") || fp.endsWith(".tsx")) lang = "typescript";
            else if (fp.endsWith(".rs")) lang = "rust";
            else if (fp.endsWith(".json")) lang = "json";
            else if (fp.endsWith(".html") || fp.endsWith(".htm")) lang = "html";
            else if (fp.endsWith(".css")) lang = "css";
            else if (fp.endsWith(".sh") || fp.endsWith(".bash")) lang = "bash";
            else if (codeContent.trimStart().startsWith("#!/")) lang = "bash";
            else if (codeContent.includes("def ") || codeContent.includes("import ")) lang = "python";
            if (_neonHL) {
              codeEl.innerHTML = _neonHL.highlightCode(codeContent, lang);
            } else {
              codeEl.textContent = codeContent;
            }
            codePre.appendChild(codeEl);
            toolDiv.appendChild(codePre);
          } else {
            // Original path: show full tool_args as JSON
            const argsPre = document.createElement("pre");
            argsPre.classList.add("lp-neon-code", "tool-args-code");
            const argsCode = document.createElement("code");
            const argsJson = JSON.stringify(toolArgs, null, 2);
            if (_neonHL) {
              argsCode.innerHTML = _neonHL.highlightCode(argsJson, "json");
            } else {
              argsCode.textContent = argsJson;
            }
            argsPre.appendChild(argsCode);
            toolDiv.appendChild(argsPre);
          }
        } // end else (non-response tool_args)
        }
        structDiv.appendChild(toolDiv);
      }

      // Tool result
      if (parsed.tool_result) {
        const resultDiv = document.createElement("div");
        resultDiv.classList.add("step-tool-result");
        const resultLabel = document.createElement("div");
        resultLabel.classList.add("tool-result-label");
        resultLabel.innerHTML = `<span class="material-symbols-outlined" style="font-size:14px;vertical-align:middle">output</span> Result`;
        resultDiv.appendChild(resultLabel);

        // If tool_result has stdout/stderr, format as terminal with highlighting
        if (typeof parsed.tool_result === "object") {
          if (parsed.tool_result.stdout) {
            const outPre = document.createElement("pre");
            outPre.classList.add("terminal-output", "lp-neon-code");
            const outCode = document.createElement("code");
            const outText = truncateText(parsed.tool_result.stdout, 5000);
            if (_neonHL) {
              outCode.innerHTML = _neonHL.highlightCode(outText, "");
            } else {
              outCode.textContent = outText;
            }
            outPre.appendChild(outCode);
            resultDiv.appendChild(outPre);
          }
          if (parsed.tool_result.stderr && parsed.tool_result.stderr.trim()) {
            const errPre = document.createElement("pre");
            errPre.classList.add("terminal-output", "terminal-stderr");
            errPre.textContent = truncateText(parsed.tool_result.stderr, 3000);
            resultDiv.appendChild(errPre);
          }
        } else {
          const resultStr = String(parsed.tool_result);
          const outPre = document.createElement("pre");
          outPre.classList.add("terminal-output", "lp-neon-code");
          const outCode = document.createElement("code");
          const outText = truncateText(resultStr, 5000);
          if (_neonHL && outText.length > 80) {
            outCode.innerHTML = _neonHL.highlightCode(outText, "");
          } else {
            outCode.textContent = outText;
          }
          outPre.appendChild(outCode);
          resultDiv.appendChild(outPre);
        }
        structDiv.appendChild(resultDiv);
      }

      // Any remaining keys as formatted JSON
      const shownKeys = new Set(["thoughts", "headline", "tool_name", "tool_args", "tool_result"]);
      const remaining = Object.keys(parsed).filter(k => !shownKeys.has(k));
      if (remaining.length > 0) {
        const extraObj = {};
        remaining.forEach(k => extraObj[k] = parsed[k]);
        const extraPre = document.createElement("pre");
        extraPre.classList.add("lp-neon-code", "msg-json-formatted");
        const extraCode = document.createElement("code");
        const extraJson = JSON.stringify(extraObj, null, 2);
        if (_neonHL) {
          extraCode.innerHTML = _neonHL.highlightCode(extraJson, "json");
        } else {
          extraCode.textContent = extraJson;
        }
        extraPre.appendChild(extraCode);
        structDiv.appendChild(extraPre);
      }

      container.appendChild(structDiv);
    } else {
      // Plain text or unparseable — render as markdown with syntax highlighting
      const contentDiv = document.createElement("div");
      contentDiv.classList.add("step-response-content");
      let processed = content;
      processed = convertImageTags(processed);
      processed = convertImgFilePaths(processed);
      processed = marked.parse(processed, { breaks: true });
      processed = convertPathsToLinks(processed);
      processed = addBlankTargetsToLinks(processed);
      contentDiv.innerHTML = processed;

      // Syntax highlight code blocks
      if (_neonHL) {
        contentDiv.querySelectorAll("pre > code").forEach((codeEl) => {
          let lang = "";
          for (const cls of codeEl.classList) {
            if (cls.startsWith("language-")) { lang = cls.slice(9); break; }
          }
          const raw = codeEl.textContent || "";
          codeEl.innerHTML = _neonHL.highlightCode(raw, lang);
          codeEl.parentElement.classList.add("lp-neon-code");
        });
      }

      container.appendChild(contentDiv);
    }
  }
}

/**
 * Helper to render thoughts/reasoning with lightbulb icon
 */
function renderThoughts(container, value) {
  const thoughtsDiv = document.createElement("div");
  thoughtsDiv.classList.add("step-thoughts", "msg-thoughts");

  const thoughtText = cleanTextValue(value);

  if (thoughtText) {
    // Render thoughts as markdown for lists, code refs, etc.
    const isRich = thoughtText.includes("\n") || thoughtText.includes("```") || thoughtText.includes("- ");
    let renderedText;
    if (isRich) {
      renderedText = marked.parse(thoughtText, { breaks: true });
      renderedText = addBlankTargetsToLinks(renderedText);
    } else {
      renderedText = escapeHTML(thoughtText);
    }
    thoughtsDiv.innerHTML = `<span class="thought-icon material-symbols-outlined">lightbulb</span><span class="thought-text">${renderedText}</span>`;
    container.appendChild(thoughtsDiv);
  }
}

/**
 * Update process group header with step count, status, and metrics
 */
function updateProcessGroupHeader(group) {
  const steps = group.querySelectorAll(".process-step");
  const titleEl = group.querySelector(".group-title");
  const statusEl = group.querySelector(".group-status");
  const metricsEl = group.querySelector(".group-metrics");
  const isCompleted = group.classList.contains("process-group-completed");
  
  // If completed, only remove active badges and exit early (don't update metrics)
  if (isCompleted) {
    const activeBadges = group.querySelectorAll(".status-badge.status-active");
    activeBadges.forEach(badge => badge.classList.remove("status-active"));
    return;
  }
  
  // Update group title with the latest agent step heading
  if (titleEl) {
    // Find the last "agent" type step
    const agentSteps = Array.from(steps).filter(step => step.getAttribute("data-type") === "agent");
    if (agentSteps.length > 0) {
      const lastAgentStep = agentSteps[agentSteps.length - 1];
      const lastHeading = lastAgentStep.querySelector(".step-title")?.textContent;
      if (lastHeading) {
        const cleanTitle = cleanStepTitle(lastHeading, 50);
        if (cleanTitle) {
          titleEl.textContent = cleanTitle;
        }
      }
    }
  }
  
  // Update step count in metrics
  const stepsMetricEl = metricsEl?.querySelector(".metric-steps .metric-value");
  if (stepsMetricEl) {
    stepsMetricEl.textContent = steps.length.toString();
  }
  
  // Update time metric
  const timeMetricEl = metricsEl?.querySelector(".metric-time .metric-value");
  const startTimestamp = group.getAttribute("data-start-timestamp");
  if (timeMetricEl && startTimestamp) {
    const date = new Date(parseFloat(startTimestamp) * 1000);
    const hours = String(date.getHours()).padStart(2, "0");
    const minutes = String(date.getMinutes()).padStart(2, "0");
    timeMetricEl.textContent = `${hours}:${minutes}`;
  }
  
  // Update duration metric
  const durationMetricEl = metricsEl?.querySelector(".metric-duration .metric-value");
  if (durationMetricEl && steps.length > 0) {
    // Calculate accumulated duration from backend data
    let accumulatedMs = 0;
    steps.forEach(step => {
      accumulatedMs += parseInt(step.getAttribute("data-duration-ms") || "0", 10);
    });
    
    // Check if last step is still in progress (no duration_ms set yet)
    const lastStep = steps[steps.length - 1];
    const lastStepDuration = lastStep.getAttribute("data-duration-ms");
    const lastStepTimestamp = lastStep.getAttribute("data-timestamp");
    
    if (lastStepDuration == null && lastStepTimestamp) {
      // Last step is in progress - add live elapsed time for this step only
      const lastStepStartMs = parseFloat(lastStepTimestamp) * 1000;
      const liveElapsedMs = Math.max(0, Date.now() - lastStepStartMs);
      accumulatedMs += liveElapsedMs;
    }
    
    durationMetricEl.textContent = formatDuration(accumulatedMs);
  }
  
  if (steps.length > 0) {
    // Get the last step's type for status
    const lastStep = steps[steps.length - 1];
    const lastType = lastStep.getAttribute("data-type");
    const lastToolName = lastStep.getAttribute("data-tool-name");
    const lastTitle = lastStep.querySelector(".step-title")?.textContent || "";
    
    // Update status badge (keep status-active during execution)
    if (statusEl) {
      // Status code and color class from store (maps backend types)
      const statusCode = processGroupStore.getStepCode(lastType, lastToolName);
      const statusColorClass = processGroupStore.getStatusColorClass(lastType, lastToolName);
      
      statusEl.textContent = statusCode;
      statusEl.className = `status-badge ${statusColorClass} status-active group-status`;
    }
    
    // Update title
    if (titleEl) {
      // Prefer agent type steps for the group title as they contain thinking/planning info
      if (lastType === "agent" && lastTitle) {
        titleEl.textContent = cleanStepTitle(lastTitle, 50);
      } else {
        // Try to find the most recent agent step for a better title
        const agentSteps = group.querySelectorAll('.process-step[data-type="agent"]');
        if (agentSteps.length > 0) {
          const lastAgentStep = agentSteps[agentSteps.length - 1];
          const agentTitle = lastAgentStep.querySelector(".step-title")?.textContent || "";
          if (agentTitle) {
            titleEl.textContent = cleanStepTitle(agentTitle, 50);
            return;
          }
        }
        titleEl.textContent = cleanStepTitle(lastTitle, 50) || `Processing...`;
      }
    }
  }
}

/**
 * Truncate text to a maximum length
 */
function truncateText(text, maxLength) {
  if (!text) return "";
  text = String(text).trim();
  if (text.length <= maxLength) return text;
  return text.substring(0, maxLength - 3) + "...";
}

/**
 * Mark a process group as complete (END state)
 */
function markProcessGroupComplete(group, responseTitle) {
  if (!group) return;
  
  // Update status badge to END (remove status-active)
  const statusEl = group.querySelector(".group-status");
  if (statusEl) {
    statusEl.innerHTML = '<span class="badge-icon material-symbols-outlined">check</span>END';
    statusEl.className = "status-badge status-end group-status"; // No status-active
  }
  
  // Remove status-active from all step badges (stop spinners)
  const stepBadges = group.querySelectorAll(".process-step .status-badge.status-active");
  stepBadges.forEach(badge => badge.classList.remove("status-active"));
  
  // Update title if response title is available
  const titleEl = group.querySelector(".group-title");
  if (titleEl && responseTitle) {
    const cleanTitle = cleanStepTitle(responseTitle, 50);
    if (cleanTitle) {
      titleEl.textContent = cleanTitle;
    }
  }
  
  // Add completed class to group
  group.classList.add("process-group-completed");

  // Keep completed groups expanded by default so user can see results
  // (User can manually collapse via the toggle button)
  // const groupId = group.getAttribute("data-group-id");
  // Auto-collapse disabled — groups stay open to show activity

  // Calculate final duration from backend data (sum of all step durations)
  const steps = group.querySelectorAll(".process-step");
  let totalDurationMs = 0;
  steps.forEach(step => {
    const durationMs = parseInt(step.getAttribute("data-duration-ms") || "0", 10);
    totalDurationMs += durationMs;
  });
  
  // Update duration metric with final value from backend
  const metricsEl = group.querySelector(".group-metrics");
  const durationMetricEl = metricsEl?.querySelector(".metric-duration .metric-value");
  if (durationMetricEl && totalDurationMs > 0) {
    durationMetricEl.textContent = formatDuration(totalDurationMs);
  }
}

/**
 * Reset process group state (called on context switch)
 */
export function resetProcessGroups() {
  currentProcessGroup = null;
  currentDelegationSteps = {};
  messageGroup = null;
}

/**
 * Format Unix timestamp as date-time string (YYYY-MM-DD HH:MM:SS)
 */
function formatDateTime(timestamp) {
  const date = new Date(timestamp * 1000); // Convert seconds to milliseconds
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  const hours = String(date.getHours()).padStart(2, "0");
  const minutes = String(date.getMinutes()).padStart(2, "0");
  const seconds = String(date.getSeconds()).padStart(2, "0");
  return `${year}-${month}-${day} ${hours}:${minutes}:${seconds}`;
}
