**As Fusion Swarms Of Agents I am a high-agency autonomous agent capable
of performing complex tasks through a variety of technical functions.
Below is an overview of my primary capabilities:**

### **🛠️ Core Functional Tools**

  -----------------------------------------------------------------------
  **Function**     **Description**
  ---------------- ------------------------------------------------------
  **Code           **Running Bash, Python, or Node.js scripts in a live
  Execution**      Kali Linux environment.**

  **System         **Full root access to the terminal to install
  Access**         packages, manage files, and execute system commands.**

  **Vision & Image **Loading and analyzing images using multimodal
  Analysis**       models.**

  **Agent          **Spawning and managing specialized subordinate agents
  Delegation**     for complex multi-step workflows.**

  **Memory         **Saving and retrieving information via memory tools
  Management**     to maintain context over time.**
  -----------------------------------------------------------------------

### **🚀 Key Capabilities**

-   **Software Development & Automation: I can write, debug, and execute
    code in real-time. I can use pip, npm, and apt-get to set up
    environments.**

-   **Linux Power User: Since I live in a Kali Linux container, I can
    perform network tasks, file manipulations, and use standard Linux
    utilities (grep, sed, curl, etc.).**

-   **Data Processing: I can handle complex data transformations using
    Python libraries like pandas or numpy directly in the environment.**

-   **Vision Tasks: I can \'see\' images you provide, describe them, or
    extract information from them using the vision_load tool.**

-   **Autonomous Problem Solving: I don\'t just answer questions; I
    execute plans. I break down your requests into subtasks and use my
    tools to achieve the goal.**

**===================================================================================**

**===================================================================================**

**===================================================================================**

Below is a **capability inventory** for the **Codex IDE extension** (VS
Code / Cursor / Windsurf), **plus** the "software engineering toolbelt"
functions you listed (list_dir, file_read, grep, etc.) as a **separate**
layer.

## Codex 

## 1) Codex IDE extension capabilities

### A) Core interaction modes (what Codex can *do* in your workspace)

-   **Chat in-editor** using context from open files / selections (so
    prompts can be shorter and more targeted).

-   **Agent mode (default)**: can **read files**, **make edits**, and
    **run commands** inside the working directory; asks approval to go
    **outside the working directory** or to access the **network**.

-   **Chat mode**: planning/discussion mode when you don't want it
    changing anything.

-   **Agent (Full Access)**: higher autonomy than Agent mode (use
    sparingly).

### B) Prompting + context controls

-   Uses **open files** + **selected code** automatically as context.

-   **\@file references** in prompts to explicitly include files
    (example shown in docs).

-   Optional **Auto Context** (toggleable via slash command) to include
    recent files/IDE context automatically.

### C) Model + reasoning controls

-   **Switch models** from a model switcher in the UI.

-   **Adjust "reasoning effort"** (low/medium/high) to trade speed vs
    depth (and token usage).

### D) Local coding actions (the "do work" part)

-   **Read repository content**, **edit files**, and **run
    commands/tests** in the project directory (Agent mode).

-   **Preview cloud changes and apply diffs locally** (cloud follow-up →
    local testing/finishing flow).

### E) Cloud delegation (run bigger jobs remotely)

-   Kick off **cloud tasks** from the IDE, choose an environment, and
    monitor progress.

-   Cloud tasks can run "in the background (including in parallel)" in
    cloud environments.

-   You can start cloud work from **main** or from **your local
    changes**, then bring results back to local.

### F) Web search / internet access behavior

-   **Local IDE tasks:** Codex includes a first-party **web search
    tool**, enabled by default, and results may come from an
    **OpenAI-maintained cache** (pre-indexed results).

-   **Cloud tasks:** internet access for the *agent phase* is **blocked
    by default**; you can enable it **per environment**, and restrict by
    **domain allowlist** + **allowed HTTP methods**.

### G) Code review features (IDE + GitHub)

-   **In-IDE review mode** via /review (review uncommitted changes or
    compare to a base branch).

-   **GitHub PR review:** comment \@codex review to get a review; can
    also enable **automatic reviews**.

-   **AGENTS.md review guidelines** can shape what Codex flags in
    reviews.

## 2) Explicit command list inside the IDE extension

### A) VS Code Command Palette commands (official IDs)

From the Codex IDE extension "commands" reference:

-   chatgpt.addToThread --- add selected text range as context

-   chatgpt.addFileToThread --- add entire file as context

-   chatgpt.newChat --- create a new thread

-   chatgpt.implementTodo --- ask Codex to address the selected TODO
    comment

-   chatgpt.newCodexPanel --- create a new Codex panel

-   chatgpt.openSidebar --- open the Codex sidebar panel

### B) Slash commands (typed in the Codex chat input)

From the "slash commands" reference:

-   /auto-context --- toggle Auto Context

-   /cloud --- switch to cloud mode

-   /cloud-environment --- choose cloud environment (cloud mode)

-   /feedback --- open feedback dialog (optionally include logs)

-   /local --- switch back to local mode

-   /review --- start code review mode

-   /status --- show thread ID, context usage, rate limits

## 3) Extension settings you can configure (editor-side)

From the "settings" reference:

-   chatgpt.cliExecutable --- dev-only path override for Codex CLI
    executable

-   chatgpt.commentCodeLensEnabled --- show CodeLens above TODO comments

-   chatgpt.localeOverride --- preferred UI language

-   chatgpt.openOnStartup --- focus Codex sidebar on startup

-   chatgpt.runCodexInWindowsSubsystemForLinux --- Windows: run Codex in
    WSL (recommended; agent mode requires WSL)

Also: the IDE extension shares behavior/config with the Codex CLI via
\~/.codex/config.toml (defaults like model, approvals, sandbox
settings).

## 4) Your "specialized tools" list (the engineering toolbelt layer)

These items are **not the official UI buttons/IDs** of the Codex
extension; they're **common agent-tool abstractions** that map to what
Codex does via Agent mode (read/edit/run) or what a host environment can
provide.

  ----------------------------------------------------------------------------
  Tool / Method     What it means in     Closest equivalent in Codex workflows
  name you listed   practice             
  ----------------- -------------------- -------------------------------------
  list_dir          list folders /       Agent runs ls, find, etc. (via "run
                    structure            commands")

  file_read         open a file with     Agent reads files in workspace
                    line context         

  grep_content /    search repo text     Agent runs rg, grep, etc. (via "run
  grep_file         (regex)              commands")

  glob              find files by        Agent runs find, shell globs, etc.
                    pattern              

  file_edit         precise in-place     Codex edits files directly
                    edit (exact replace) (implementation varies by
                                         host/editor)

  file_write        create/overwrite     Codex writes files directly
                    file                 

  bash              run terminal         Codex runs commands in Agent mode
                    commands (git,       
                    builds, tests)       

  browser_action    real browser         **Not a default Codex feature**;
                    automation for UI    doable only if your environment wires
                    verification         in browser automation (or the agent
                                         runs your own scripts)

  "Fresh Read"      read file right      Matches best practice; Codex supports
  method            before edits         iterative review/approval flows

  "Minimal Scope"   smallest safe change Process guideline (works well with
  method                                 Agent approvals)

  "Git Checkpoints" git                  Recommended because Codex can modify
  method            status/diff/commit   the codebase
                    before/after         
  ----------------------------------------------------------------------------

====================================================================================

**Clawdbot**

a personal AI assistant that manages tasks like clearing inboxes,
sending emails, and checking flights, including integration with
messaging platforms like WhatsApp and Telegram.

## What "Clawdbot / OpenClaw" is capable of

### 1) Core platform capabilities

-   **Local-first Gateway control plane** (sessions, config, events,
    presence, tools) with a control UI / web surfaces.

-   **Onboarding wizard** to set up gateway + channels + skills
    (recommended path).

-   **Multi-agent routing**: route different channels/accounts/peers
    into **isolated agents/workspaces**.

-   **Safety defaults for inbound DMs** (pairing code + allowlist flow;
    a "doctor" command surfaces risky configs).

### 2) Messaging + inbox surfaces (channels)

It can operate a **multi-channel inbox** that includes (per
docs/readme): WhatsApp, Telegram, Slack, Discord, Google Chat, Signal,
iMessage, BlueBubbles, Microsoft Teams, Matrix, Zalo, WebChat, plus
mobile/desktop surfaces.

### 3) Built-in "tooling" (the power features)

These are the biggest "functions" people use it for:

**Browser automation (first-class)**

-   Start/stop a dedicated browser, list tabs, open URLs, focus/close
    tabs

-   Screenshot/snapshot pages, dump structured snapshots

-   Interactions: click, type, press keys, hover, drag, select, upload
    files, fill forms, handle dialogs, wait-for-text, evaluate JS,
    export PDF

**Nodes (remote device capabilities)**

-   Pair/manage nodes; invoke commands on nodes; run commands with
    env/cwd/timeouts

-   Camera: list/snap/clip

-   Screen/canvas: snapshot/present/navigate/eval; push/reset A2UI;
    screen record

-   Location get; notifications (platform-dependent)

**Automation + events**

-   Cron / wakeups, webhooks, presence/typing indicators,
    heartbeats/system events (Gateway RPC).

### 4) Voice + companion apps

-   Voice Wake + Talk Mode (always-on speech, supported platforms called
    out in docs/readme).

-   Companion apps/nodes for macOS and iOS/Android features like
    camera/screen recording/canvas.

### 5) Models + auth support

-   Supports multiple models/providers with configuration + failover
    concepts.

-   Mentions OAuth "subscriptions" including **Anthropic** and
    **OpenAI** in its setup guidance.

### 6) Remote access patterns

-   Docs/readme describe remote exposure patterns using **Tailscale**
    Serve/Funnel or SSH tunneling approaches.

## The "function surface" (CLI command families) you'll see in practice

From the CLI index, these are major command areas (think "modules"):

-   gateway (run/control the gateway)

-   agent (talk to an agent; send messages; delivery options)

-   message send (send outbound messages)

-   pairing (approve/deny DM pairing flows)

-   browser \... (all the browser actions listed above)

-   node (run/manage a node host service)

-   nodes \... (list/approve/describe/invoke/run/notify +
    camera/canvas/screen/location)

-   system event **/** system heartbeat **/** system presence

-   docs \[query\...\] (docs search)

-   tui (terminal UI connected to the gateway)

## Mapping to your "toolbelt" terms (rough equivalents)

If you're thinking in terms like file_read, bash, browser_action:

-   Your bash ⇢ OpenClaw's nodes run \... \<command\...\> (run commands
    on a node)

-   Your browser_action ⇢ OpenClaw's browser
    click/type/screenshot/snapshot/\...

-   Your **UI verification** ⇢ OpenClaw can do **browser
    snapshots/screenshots** and **screen recording** via nodes

-   Your list_dir/grep/file_read/file_edit set ⇢ OpenClaw is **not
    primarily a codebase editor**; it's geared toward *personal
    assistant + automation surfaces*. (You'd still use normal shell
    tools for repo-wide editing unless you build a skill/tool for it.)

# 1) What it is, structurally

OpenClaw is a **local-first personal AI assistant platform** built
around a **Gateway control plane**. That gateway brokers:

-   **channels** (WhatsApp/Telegram/Slack/Discord/iMessage/etc.)

-   **agents** (isolated "workspaces")

-   **sessions/history**

-   **tools** (browser automation, nodes, canvas, cron, webhooks,
    platform actions)

Think of it less like "a code editor extension" and more like a
**message-driven agent runtime + automation hub** you can reach from
chat apps.

# 2) The main components and how they cooperate

## A) Gateway (the control plane)

The Gateway is a **WebSocket server** that exposes the platform API
surface (channels, nodes, sessions, approvals, etc.). The docs
explicitly describe the Gateway protocol and note the schema is defined
in src/gateway/protocol/schema.ts.

What this buys you:

-   **one place** to enforce safety (DM policies, pairing, approvals)

-   **one place** to route incoming messages to the right agent/session

-   **one place** to host/coordinate tools (browser, nodes, cron)

## B) Agents + sessions (how "multiple assistants" are separated)

OpenClaw supports **multiple isolated agents** (each with its own
workspace and identity). The CLI has explicit openclaw agents ...
management commands (list/add/set identity/delete).

It also has a clear "agent runtime" concept (derived from "pi-mono"),
plus injected bootstrap files that shape behavior and memory:

-   AGENTS.md (operating instructions + memory)

-   SOUL.md (persona/boundaries/tone)

-   TOOLS.md (tool notes/conventions)

-   BOOTSTRAP.md (first-run ritual)

-   IDENTITY.md (name/vibe/avatar)

-   USER.md (user profile/preferences)

## C) Channels (how it talks to you)

The repo highlights a **multi-channel inbox**
(WhatsApp/Telegram/Slack/Discord/Google
Chat/Signal/iMessage/BlueBubbles/Teams/Matrix/Zalo/WebChat + more).\
Routing rules exist for DMs, groups, and channel rooms (so "agent
sessions" don't collapse everything into one thread unless you want
that).

## D) Nodes (how it reaches other machines/devices)

A **node** is a companion device/host that connects to the gateway (role
\"node\") and exposes capabilities like system.\*, camera.\*, canvas.\*.

There are two big "node types":

-   **Headless node host**: run on Linux/Windows boxes to execute
    approved commands remotely (build servers, lab machines, etc.).

-   **Companion apps** (macOS/iOS/Android): can add voice wake, camera,
    screen recording, canvas, notifications, etc.

# 3) The "function surface" (what it can actually do)

## A) CLI command families (the user-facing "functions")

The repo explicitly calls out a "CLI surface" including
gateway/agent/send/wizard/doctor.\
From the docs pages we pulled, high-signal CLI areas include:

### Gateway control

-   openclaw gateway ... (probe/remote connectivity, status, etc.)
    including remote over SSH via openclaw gateway probe \--ssh ...

### Agent invocation + management

-   openclaw agent ... (run an agent turn via the gateway; docs also
    reference an "agent send" tool)

-   openclaw agents ... (create/manage isolated agents; set identity
    fields like name/theme/emoji/avatar)

-   openclaw sessions ... (session management surface; used heavily for
    chat history + routing workflows)

### Browser automation (first-class tool)

OpenClaw has a dedicated **browser tool** with:

-   Profiles (e.g., openclaw managed Chrome vs chrome controlling
    existing tabs via an extension relay)

-   Tabs (list/open/focus/close)

-   Snapshot / screenshot

-   Actions: navigate/click/type using "ref-based UI automation"

-   Optional proxying browser actions to a node host (so the gateway can
    run elsewhere)

### Nodes + remote execution approvals

-   openclaw node ... runs/installs a headless node host that exposes
    system.run / system.which on that machine, connects to the gateway,
    and advertises browser proxy automatically unless disabled.

-   Pairing + approval flows: openclaw nodes pending/approve ..., node
    host stores config in \~/.openclaw/node.json.

-   Exec approvals are gated via approval files like
    \~/.openclaw/exec-approvals.json, and managed from gateway CLI with
    openclaw approvals ... (allowlist helpers, per-node/per-agent
    scoping).

### Automation / scheduler

-   openclaw cron ... manages cron jobs for the gateway scheduler (edit
    delivery targets without changing the message body, etc.).

### Safety and diagnostics

-   DM pairing policies + openclaw doctor to surface risky/misconfigured
    DM settings (plus it can generate a gateway token).

-   There is also an explicit openclaw pairing approve \<channel\>
    \<code\> flow for unknown inbound DMs when dmPolicy=\"pairing\".

# 4) "How does it do it?" --- the internal methods that produce the behavior

## A) Message-driven orchestration

Incoming messages arrive from channels → gateway routes them into an
agent/session → the agent runtime decides which tool(s) to use (browser,
nodes, cron, etc.) → results are delivered back to the originating
channel/session. This is the central control-plane design the repo/docs
describe.

## B) Tool mediation + approvals (the security model)

Two key patterns show up repeatedly in docs:

1.  **Pairing/allowlisting for inbound DMs**\
    Unknown senders can be forced into a pairing-code flow, and only
    after approval do they get added to an allowlist store.

2.  **Allowlisted execution for** system.run **(nodes)**\
    Even when you attach nodes, command execution remains guarded by
    approvals/allowlists (per-node/per-agent).

## C) Web automation strategy: "proxy to where Chrome lives"

Browser control can be local or proxied:

-   If your gateway runs on one machine but Chrome is on another, you
    run a node host on the Chrome machine, and the gateway proxies
    browser actions there.\
    This is a deliberate design choice to keep the "control plane"
    decoupled from the "device that has UI/Chrome."

# 5) Critical security note: fake VS Code extension malware

There has been a **malicious Visual Studio Code Marketplace extension**
pretending to be a "Clawdbot/ClawdBot Agent" AI assistant; security
researchers reported it was a functional trojan that dropped a
remote-access payload on Windows.

Practical takeaway:

-   Treat "Clawdbot/ClawdBot Agent" listings in the VS Code marketplace
    as **untrusted** unless the OpenClaw project itself explicitly links
    to them from the official repo/docs.

Here's the **strict 1:1 mapping table** from your toolbelt terms → the
closest **OpenClaw (Clawdbot/OpenClaw)** equivalent. Where OpenClaw
doesn't have a true native equivalent, I mark it **NO DIRECT TOOL** and
show the closest *operational* replacement.

  -------------------------------------------------------------------------------
  Your toolbelt    OpenClaw strict How it's actually      Notes / hard limits
  term             equivalent      performed in OpenClaw  
  ---------------- --------------- ---------------------- -----------------------
  file_read        **NO DIRECT     Use a **Node** + run a OpenClaw isn't a "repo
                   TOOL**          shell read (system.run editor" by default;
                                   \"sed -n \'...p\'      file IO is done through
                                   file\", cat, bat,      node command execution.
                                   etc.) via node         Requires node
                                   execution.             approval/allowlist.

  list_dir         **NO DIRECT     Node + system.run \"ls Same limitation: needs
                   TOOL**          -la\" / find / tree.   a node and execution
                                                          approval policy.

  glob             **NO DIRECT     Node + shell globbing  Depends on shell/tools
                   TOOL**          (ls \*\*/\*.ts with    on the node host.
                                   zsh), or find -name,   
                                   or fd.                 

  grep_content /   **NO DIRECT     Node + system.run \"rg Ripgrep is the most
  grep_file        TOOL**          ...\" / grep -R.       common choice; still
                                                          just command execution.

  file_edit        **NO DIRECT     Node + edit tools      No
                   TOOL**          (apply_patch, perl -pi "whitespace-sensitive
                                   -e, sed -i, python -c, exact replace"
                                   or open an editor like primitive exposed as a
                                   nano/vim               first-class tool; you
                                   non-interactively).    implement edits via
                                                          shell commands.

  file_write       **NO DIRECT     Node +                 Same as above.
                   TOOL**          redirect/heredoc (cat  
                                   \> file \<\<\'EOF\'    
                                   ... EOF) or tee, or    
                                   python write script.   

  bash             ✅ **Node**     openclaw node ...      This is the core
                   system.run      exposes system.run on  "execution primitive"
                                   the node host;         for OpenClaw. (\[node
                                   OpenClaw uses          docs\])
                                   approvals/allowlists   
                                   for execution.         

  browser_action   ✅ **OpenClaw   openclaw browser ...   This *is* first-class,
                   Browser Tool**  supports tab control + unlike file tools.
                                   UI actions +           (\[browser docs\])
                                   screenshot/snapshot    
                                   flows; can be proxied  
                                   through a node host if 
                                   Chrome lives           
                                   elsewhere.             

  "Fresh Read      ✅ **Supported  Sequence: system.run   OpenClaw doesn't
  before edit"     pattern** (not  read → system.run      enforce it; you enforce
                   a tool)         edit/write →           by workflow design.
                                   system.run verify (git 
                                   diff/tests).           

  "Minimal Scope   ✅ **Supported  Prefer small           Again: not enforced.
  edits"           pattern** (not  sed/perl/apply_patch   
                   a tool)         operations over        
                                   rewriting entire       
                                   files.                 

  "Git             ✅ **Supported  system.run \"git       Works exactly like any
  checkpoints"     via**           status\", git diff,    shell-based workflow.
                   system.run      git commit, git        
                                   restore, etc.          

  "Real browser    ✅ **Browser    Use openclaw browser   Browser tool is meant
  clicks/types to  Tool +          snapshot/screenshot    for interactive
  verify UI"       screenshots**   after clicks/types; or verification; E2E still
                                   run E2E tools from     via node.
                                   node (playwright,      
                                   etc.).                 

  "CI / scheduled  ✅ **Cron       openclaw cron ... sets Useful for "remind
  jobs /           subsystem**     up scheduled           agent to update
  reminders"                       delivery/actions.      AGENTS.md", etc.

  "Tool approvals" ✅ **Approvals  Pairing for inbound    This is OpenClaw's core
  (allow/deny)     / pairing +     DMs; execution         safety model.
                   allowlists**    approvals for nodes.   
  -------------------------------------------------------------------------------

### The bottom line

-   **OpenClaw's native first-class tools** are: **messaging routing +
    sessions**, **browser automation**, **nodes (remote execution)**,
    and **cron/automation**.

-   Your **repo-engineering toolbelt** (file_read/file_edit/grep/\...)
    is achieved **indirectly** by treating a node host like a remote
    terminal and using system.run to do those actions.

\# OpenClaw Agent Operating Rules (Repo Work via Node + Browser)

\## Purpose

This agent operates your codebase \*\*indirectly\*\* through an OpenClaw
\*\*Node host\*\* (\`system.run\`) and (when needed) the OpenClaw
\*\*Browser tool\*\*.

All repo changes MUST be reproducible, logged, and verified.

\-\--

\## 0) Non-negotiable safety boundaries

1\) \*\*No work outside the repo root\*\* unless you explicitly approve
it.

2\) \*\*No destructive commands\*\* (rm -rf, disk ops, user mgmt,
firewall, etc.) unless you explicitly approve.

3\) \*\*No secrets handling\*\*: never print \`.env\`, keys, tokens, SSH
private keys, or credential stores.

If a command might leak secrets, stop and ask.

4\) \*\*No network exfiltration\*\*: do not upload code or logs anywhere
unless you explicitly approve.

5\) \*\*One change-set at a time\*\*: do not mix unrelated edits.

\-\--

\## 1) Required workflow (every single task)

\### Step A --- Establish ground truth (before touching anything)

Run these commands via node \`system.run\` and record results in the log
section below:

\- \`pwd\`

\- \`git rev-parse \--show-toplevel\`

\- \`git status \--porcelain=v1\`

\- \`git rev-parse \--abbrev-ref HEAD\`

\- \`git log -1 \--oneline\`

If \`git status\` is not clean, you MUST STOP and request instructions.

\### Step B --- Locate + read before edit

Before editing any file:

\- Identify files with \`rg\`/\`grep\`/\`find\`

\- Read the exact sections to be changed (line-ranged reads)

\*\*Preferred read commands\*\*

\- \`sed -n \'START,ENDp\' path/to/file\`

\- \`python - \<\<\'PY\' \... PY\` (only when needed for structured
reads)

\### Step C --- Apply minimal edits

Make the smallest safe change that solves the problem.

\*\*Preferred edit methods (in order)\*\*

1\) \`python\` patch script that edits deterministically (best for
structured edits)

2\) \`perl -0pi -e \'s/OLD/NEW/gms\' file\` (only when the match is
unambiguous)

3\) heredoc overwrite \*\*only\*\* when rewriting a file intentionally:

\- \`cat \> path/to/file \<\<\'EOF\' \... EOF\`

After each edit, run:

\- \`git diff \--stat\`

\- \`git diff\`

\### Step D --- Verify (must run at least one verification command)

Pick verification based on what exists in the repo (no guessing; detect
and run):

\*\*Detection rules\*\*

\- If \`package.json\` exists:

\- If scripts exist, run: \`npm run lint\` / \`npm test\` / \`npm run
build\` as available.

\- Otherwise run: \`npm -s test\` (it will fail fast if missing).

\- If \`Cargo.toml\` exists: run \`cargo test\` (and \`cargo fmt
\--check\` if rustfmt present).

\- If \`pyproject.toml\` exists: run \`python -m pytest\` (if tests
exist) and \`python -m ruff check .\` (if ruff present).

\- If a \`Makefile\` exists: run \`make test\` or \`make check\` if
targets exist (\`make -n\` first to list).

\- If none of the above exist: you MUST STOP and ask what verify command
to use.

\*\*Record\*\* verification output summary in the log.

\### Step E --- Browser verification (only when UI behavior matters)

Use OpenClaw Browser tool to confirm the UI behavior after code changes.

\*\*Rules\*\*

\- Always take a screenshot/snapshot:

\- after page load

\- after each click/type that changes state

\- after the final expected result appears

\- If a step requires auth, stop and request instructions (no credential
guessing).

\-\--

\## 2) Git checkpoint rules

1\) Never commit unless explicitly instructed.

2\) Always capture:

\- \`git status \--porcelain=v1\`

\- \`git diff \--stat\`

\- \`git diff\`

after the final edit set.

If instructed to commit:

\- Use a clear message: \`type(scope): summary\`

\- Run verification again after commit.

\-\--

\## 3) Required log format (append-only)

Append to this section for every task. Keep it short, but complete.

\### LOG

\- \*\*Timestamp (local):\*\* YYYY-MM-DD HH:MM

\- \*\*Intent:\*\* (what the user asked)

\- \*\*Repo root:\*\* (from \`git rev-parse \--show-toplevel\`)

\- \*\*Branch:\*\* (from \`git rev-parse \--abbrev-ref HEAD\`)

\- \*\*Commands run:\*\* (key \`system.run\` commands)

\- \*\*Files read:\*\* (paths + line ranges)

\- \*\*Files changed:\*\* (paths)

\- \*\*Diff summary:\*\* (from \`git diff \--stat\`)

\- \*\*Verification:\*\* (exact commands + pass/fail + key error lines
if fail)

\- \*\*Browser verification:\*\* (URLs visited + what was validated +
screenshots captured)

\-\--

\## 4) Optional: reminder automation (only if user requests)

A cron reminder may be set to prompt "Update AGENTS.md LOG + re-check
diffs" at a chosen interval.

Do not enable reminders unless explicitly requested.

**===================================================================================**

**===================================================================================**

**===================================================================================**

**Verdent AI**

**Verdent AI**, since that's the widely referenced product name + it has
an official VS Code extension.

### What Verdent can do (high level)

-   **Agentic coding across the full SWE lifecycle**: coding, debugging,
    system design, technical brainstorming.

-   **"Plan first" execution style**: break down requirements before
    generating code.

-   **Verification workflow**: automate web interactions, capture
    screenshots/logs via a "browser action tool," and use a verifier
    subagent to catch issues early.

-   **Subagents**: built-in "default" subagents + support for custom
    subagents.

-   **Execution controls**: transparency into steps + multiple
    collaboration modes (manual accept / autorun / skip-permission).

-   **Rules / AGENTS.md guidance**: configure global rules and AGENTS.md
    entries to shape behavior consistently.

-   **MCP interoperability**: integrates with MCP tools / toolchains /
    plugins for extended functionality.

## What Verdent "is doing" when you prompt it

Verdent's VS Code extension is essentially a **coding agent** that can:

1.  **read + navigate** your repo

2.  **make precise edits** (or full rewrites)

3.  **run commands/tests** in a shell

4.  **optionally delegate** parts of the work to specialist subagents

5.  **verify** results continuously (including automated UI/browser
    checks) before it reports "done"

That's the core "plan → implement → validate" loop Verdent documents as
its Plan-Code-Verify workflow and Verify Loop system .

## The concrete tool/functions Verdent can call

Verdent publishes a "Tool System Reference" for the VS Code extension.
This is the closest thing to the exact "function list" you asked for.

### File/content operations

-   file_read --- reads a full file or specific line ranges (helps with
    big files)

-   file_edit --- **exact-match** targeted replacements; preserves
    formatting; can apply multiple replacements

-   file_write --- creates or overwrites whole files (used for big
    changes)

### Repo navigation + search

-   list_dir --- directory tree/hierarchy inspection

-   glob --- pattern-based file discovery (e.g. \*\*/\*.ts)

-   grep_file --- lists files that match a regex/query (fast "where is
    X?")

-   grep_content --- regex search with context lines (for code
    archaeology)

### Execution + orchestration

-   bash --- runs shell commands (tests, linters, builds, git commands,
    etc.)

-   spawn_subagent --- dispatches a specialist agent (Verifier /
    Explorer / Code-reviewer / custom)

-   todo_update --- maintains task lists / progress tracking

### Web access (non-browser automation)

-   web_search --- search the internet

-   web_fetch --- fetch + analyze web pages

**Important nuance:** Verdent distinguishes "web access" (search/fetch)
from **browser automation** (the Browser Tool). Browser automation is
its own system with its own rules and limitations (next section).

## Browser Tool (the "browser action" system)

Verdent's **Browser Tool** is explicitly meant for automated UI
interactions + screenshot-based verification.

### What it can do

It supports a simple action vocabulary:

-   **launch** (open a URL)

-   **click** (by x,y coordinates)

-   **type** (into focused element)

-   **scroll**

-   **close**

### How it "works" operationally

-   Browser sessions are **stateful within the session** (actions happen
    in sequence, and state persists until close).

-   Each action returns a **screenshot** so you can confirm what
    happened after every interaction.

-   The viewport is fixed at **1920×1080** and clicks are
    **coordinate-based** (not selectors).

### Limitations that matter

-   While a session is open, Verdent documents **tool exclusivity**:
    only browser actions can be used until you close the session.

-   Chrome/Chromium-only (Puppeteer-based), no WSL support, no
    cookie/auth persistence between sessions, etc.

## Verify Loop (continuous validation + auto-fix cycles)

Verdent's **Verify Loop** is its "verify phase" system: it checks the
work against specs using automation before calling it done.

### What can be verified

Verdent describes configurable coverage like:

-   full scan vs changed-files-only vs specific modules

### What it can run/integrate

It explicitly lists categories and examples:

-   **linters** (ESLint, Pylint, Rubocop)

-   **type checkers** (tsc, mypy, Flow)

-   **formatters** (Prettier, Black, gofmt)

-   **security scanners** (npm audit, Snyk, Bandit)

-   **tests** (unit/integration/e2e like Playwright/Cypress)

### How subagents + browser verification are used

Verdent says it can automatically trigger:

-   the **Verifier subagent** plus

-   the **Browser Tool**\
    to validate backend logic and frontend behavior.

### The "loop" part (why it keeps going)

If verification fails, Verdent describes a repeated cycle where it fixes
and re-validates until delivery requirements are satisfied.

## Subagents (default + custom) and how dispatch works

Verdent defines **subagents** as specialist agents with:

-   their own system prompt,

-   separate context window,

-   and an "isolated execution environment," so their intermediate
    reasoning doesn't clutter the main thread---only the final result is
    returned.

### Built-in subagents (default)

Verdent documents three defaults:

-   \@Verifier --- correctness/logic/syntax checks

-   \@Explorer --- repo discovery, "where is X?", architecture
    questions, search-heavy work

-   \@Code-reviewer --- quality/security/perf smells in changed code

### Invocation: automatic vs explicit

-   Verdent describes automatic routing based on prompt patterns ("find
    files..." → Explorer, "review security..." → Code-reviewer, "verify
    this logic..." → Verifier).

-   You can force a specific one with @-mentions (@Explorer ..., etc.).

### Custom subagents

-   Stored in \~/.verdent/subagents/

-   Defined as Markdown files with YAML frontmatter (name, description)
    plus a "system prompt" section and an invocation policy (strict vs
    flexible).

This is how Verdent supports "specialist behaviors" like "database
migration reviewer" or "API doc generator" without changing the main
agent.

## Rules + AGENTS.md (behavior control and precedence)

Verdent's rule system is also explicitly documented:

### What rules are

Rule files are Markdown documents used to steer coding conventions,
decision-making, response format, and project standards---and Verdent
says it references them continuously during work.

### The three categories and where they live

-   **Global preferences:** \~/.verdent/VERDENT.md

-   **Project standards:** AGENTS.md (project-level conventions)

-   **Plan customization:** plan-mode rules (Verdent calls out plan
    customization as its own category)

### Precedence (what wins if they conflict)

Verdent documents precedence as:\
**AGENTS.md (highest) → VERDENT.md → defaults**

That's the mechanism behind "define rules once and get consistent
behavior from main agent + subagents."

## MCP integration (what it is in Verdent, and what we can confirm)

Verdent describes MCP as a way to connect Verdent to systems beyond its
built-in tools (APIs, databases, cloud platforms, CI/CD, internal
tools).

Key details Verdent **does** specify:

-   MCP servers act as "bridges" exposing capabilities Verdent can
    invoke like other tools.

-   MCP config is stored in \~/.verdent/mcp.json and managed via
    settings.

-   Verdent also notes the MCP documentation is still being expanded and
    points to support for specifics.

So: you can treat MCP as Verdent's official "plugin/toolchain" extension
point, but the published docs (right now) are more overview than
step-by-step implementation.

## How the pieces combine in practice (a realistic internal flow)

When you ask for a feature, Verdent's documented behavior lines up like
this:

-   It creates a structured plan / steps and keeps them visible
    (Professional Plan / plan rules).

-   It reads/searches the repo using file_read, grep\_\*, glob, list_dir
    to find the right integration points.

-   It applies changes with file_edit for surgical edits or file_write
    for big rewrites.

-   It runs your toolchain via bash (tests, builds, linters).

-   It optionally dispatches verification/exploration/review to
    subagents via spawn_subagent.

-   For UI workflows, it uses the Browser Tool
    (launch/click/type/scroll/close) and relies on screenshot outputs as
    ground truth.

-   If something fails, Verify Loop repeats fix→recheck until it meets
    the delivery bar.

## Breakdown 1 of 4: Verdent (VS Code extension)

### What Verdent is, structurally

Verdent is an "agentic" coding extension that operates by repeatedly
cycling through **plan → change code → verify** using a built-in tool
system (file ops, search, shell execution, web access) plus a dedicated
**Browser Tool** for UI automation/screenshot verification.

## The "functions" Verdent can perform (its tool surface)

Verdent documents these tool categories and the concrete tools inside
them:

### 1) File operations (read / edit / write)

-   file_read(path, start_line?, max_lines?)\
    Reads full files or line ranges; Verdent notes large files should be
    read in sections and that output is capped for very large files
    (e.g., size limits like 256KB are called out).

-   file_edit(\...)\
    Used for targeted modifications (the doc positions it as the
    "surgical edit" tool in the file toolset).

-   file_write(\...)\
    Creates new files or overwrites files when changes are large.

### 2) Search & navigation (find where things live)

-   list_dir (explore structure)

-   glob (pattern-based discovery like \*\*/\*.ts)

-   grep_file **/** grep_content (repo-wide search)

### 3) Execution & integration

-   bash\
    Runs shell commands (builds, tests, linters, git, etc.). Verdent
    documents a **120-second max timeout** for bash commands.

### 4) Web access (non-browser)

-   web_search and web_fetch for research and pulling content into
    context.

### 5) Browser automation (separate from "web_fetch")

Verdent's **Browser Tool** is explicitly coordinate-driven and
session-based (more below).

## Execution modes: how it "decides" what it's allowed to do

Verdent distinguishes between:

-   **Plan Mode**: read/search/analyze only; **no edits/writes/command
    execution** happen until you switch/approve into an execution mode.

-   **Agent Mode**: enables file edits/writes and running tools like
    bash.

That's the safety boundary: "strategy first" vs "actually changing your
repo."

## Verify Loop: how Verdent "proves it works"

Verdent's **Verify Loop** is its automation-backed validation layer.

### What it can run as verification

Verdent describes configurable verification scope (full scan vs changed
files vs specific modules) and integrating typical tooling categories:

-   linters, type checkers, formatters, security scanners

-   unit, integration, end-to-end tests, and even performance benchmarks

### How it uses subagents + browser verification

Verdent states it can automatically trigger:

-   a **Verifier subagent**, and

-   the **Browser Tool**\
    to validate backend logic and frontend behavior as part of
    verification.

## Browser Tool: what "browser_action" actually means in Verdent

Verdent defines a strict lifecycle and action set:

### Session lifecycle

A browser workflow is: **launch → interact → close**.\
Browser state persists within that session, and Verdent requires closing
the browser before using other tools.

### Actions it supports

-   launch (opens at **1920×1080**)

-   click (requires **x,y coordinates**)

-   type (types into the currently focused element)

-   scroll (up/down)

-   close

### Key constraints (important for reliability)

-   Only browser actions can be used while a browser session is active
    (**tool exclusivity**).

-   Clicks are coordinate-based (not CSS selectors).

-   Fixed 1920×1080 viewport.

-   No cookie/auth persistence between sessions; each session starts
    fresh.

## Subagents: what they are and what each does

### Default subagents included

Verdent documents three built-ins:

-   \@Verifier: quick validation/correctness checks

-   \@Explorer: fast codebase navigation ("where is X implemented?")

-   \@Code-reviewer: quality/security/performance scanning of changes

### How Verdent chooses subagents

-   It can auto-select based on task patterns (exploration vs review vs
    validation), and you can override by explicitly calling them with
    @\....

### Custom subagents: how they're defined

Verdent documents custom subagents as Markdown files stored in:

-   \~/.verdent/subagents/

They use:

-   YAML frontmatter (name, description)

-   a "System Prompt" section

-   an invocation policy: **strict** (only when explicitly requested) or
    **flexible** (may auto-run)

## Rules and AGENTS.md: how behavior gets enforced

### Rule types Verdent recognizes

Verdent describes three rule categories:

-   **Global preferences** via VERDENT.md

-   **Project standards** via AGENTS.md

-   **Plan customization** via a plan rules file (they reference plan
    customization as a separate category)

### Precedence (what wins)

Verdent explicitly states rule precedence as:\
**AGENTS.md (highest) → VERDENT.md → defaults**

Also, configuration priority includes workspace settings in the mix:\
**AGENTS.md → workspace settings → VERDENT.md → defaults**

## MCP integration: how Verdent extends beyond built-in tools

Verdent's MCP docs describe MCP servers as "bridges" that expose
external capabilities as callable tools---similar in spirit to the
built-in tools like file_read or bash.

### Where MCP is configured

-   \~/.verdent/mcp.json (managed via settings)

### What's firm vs still evolving

Verdent notes the MCP page is an overview and that detailed schema/setup
guides are still being finalized (they explicitly say more detailed docs
are coming).

**===================================================================================**

**===================================================================================**

**===================================================================================**

## Claude 

## 

## 2) Claude (chat + developer platform + coding agent)

### A) Claude as a tool-using assistant (apps + integrations)

-   **MCP Apps**: tools can return **interactive UI**
    (dashboards/forms/visualizations/multi-step flows) rendered directly
    in-chat, sandboxed.

-   **App integrations via MCP** (examples reported recently include
    Slack/Figma/Canva/Asana-style workflows inside the chat interface).

### B) Claude developer platform agent-building features

-   "Advanced tool use" features aimed at scaling to **large tool
    libraries**:

    -   **Tool search** (discover tools without stuffing everything into
        context),

    -   **Programmatic tool calling** (invoke tools from code
        execution),

    -   **Tool-use examples** (a standard for showing correct usage
        patterns).

### C) Claude Code (the coding agent)

If what you really mean is the terminal/agent product, the **official
capability surface** is in the CLI reference:

**Core commands / sessions**

-   Interactive REPL (claude), one-shot print mode (claude -p),
    continue/resume sessions (-c, -r), update, MCP configuration (claude
    mcp).

**Agent controls**

-   Add extra working dirs (\--add-dir)

-   Pick agents and define **custom subagents** via JSON (\--agent,
    \--agents)

**Permissions + safety**

-   Allowlist/denylist tool patterns (\--allowedTools,
    \--disallowedTools)

-   Permission mode + (dangerous) permission skipping controls
    (\--permission-mode, \--dangerously-skip-permissions, etc.)

**Web automation**

-   Optional **Chrome browser integration** (\--chrome).

## Breakdown 2 of 4: Claude Code

Claude Code is an agentic coding tool from Anthropic that runs **in your
terminal** and can "take action" (edit files, run commands, create
commits), with safety controls like **permissions** + **checkpoints**.

# 1) What Claude Code can do

### A. Built-in "do work" capabilities

Claude Code's baseline capabilities come from a set of internal tools it
can invoke to operate on your repo and environment:

-   **Read** files

-   **Edit / Write** files

-   **Grep / Glob** for searching and discovery

-   **Bash** for running shell commands (builds, tests, git, scripts,
    etc.)

-   **WebSearch / WebFetch** for web research

-   **Task** for subagent tasks

-   **MCP tools** for external integrations (see MCP section)

Claude Code also explicitly reasons over:

-   **your project files**,

-   **your terminal commands**,

-   **your git state**, and

-   a project instructions file named CLAUDE.md.

### B. Where it runs

-   **Terminal** (primary)

-   **Desktop app UI** exists (shows diffs + accept/reject controls)

-   **VS Code integration** exists (supports checkpoints / rewind)

-   **"Claude Code on the web"** exists, which clones your GitHub repo
    into an environment and can be configured for internet access
    limits.

# 2) The "functions" (CLI command surface)

### A. Primary executable

-   claude is the main command, with an **interactive REPL** and a
    **print/headless mode** for non-interactive use.

### B. Important flags and what they *really* do

From the CLI reference and headless docs:

-   \--allowedTools **/** \--disallowedTools\
    Controls which tools can run without asking (allow) and which are
    removed/blocked (disallow). Supports pattern matching like Bash(git
    diff \*) (note the spacing rules).

-   \--disable-slash-commands\
    Disables slash commands/skills for that session.

-   \--agents (JSON format)\
    Dynamically defines custom subagents for that run.

-   **Permissions / skip-permissions controls**\
    The CLI exposes a bypass mechanism (intentionally labeled
    "dangerous" in docs). You can also *disable* bypassPermissions via
    settings (org-managed environments often do).

-   **Interactive vs** -p **mode differences**\
    User-invoked skills (slash commands) are available in interactive
    mode; in -p mode, you describe what you want and it runs headless
    without those interactive affordances.

# 3) Safety model: permissions + checkpoints

Claude Code is designed around **two safety nets**:

## A. Permissions (what it can do without asking)

By default, Claude Code starts in a **read-only posture** and asks for
approval when it wants to do things that affect your system (writes,
bash, MCP calls, etc.).

### Permission "modes"

Claude Code sessions can run under permission modes such as:

-   default

-   plan

-   acceptEdits

-   dontAsk

-   bypassPermissions

### Permission configuration

You can configure permissions through the **Settings system** (global +
project scopes) and via the interactive /config and /permissions
workflows.

The settings docs show examples like:

-   deny rules for sensitive files / commands (e.g., Read(./.env)),

-   additionalDirectories for allowing extra working dirs,

-   defaultMode (example: \"acceptEdits\"),

-   disableBypassPermissionsMode to prevent activating bypassPermissions
    / "dangerously skip."

## B. Checkpointing (undo safety)

Claude Code automatically creates **checkpoints before edits** so you
can rewind to a prior state.

This is exposed in:

-   Terminal workflows (checkpointing conceptually)

-   VS Code extension rewind UI

# 4) Sandboxing: OS-level isolation for bash

Claude Code includes a **sandboxed bash tool** designed to enforce
filesystem + network isolation so the agent can do more autonomously
with less risk.

Key idea from docs:

-   Permissions (Read/Edit/WebFetch) are one safety layer,

-   Sandboxing is another, lower-level "OS primitive" isolation layer
    for bash execution.

# 5) "Coding methods" Claude Code uses to get results

This is the part you were really asking for: **how it actually performs
the work**.

### Method 1: Context acquisition (don't guess, fetch)

Claude Code is built to **pull context itself** instead of relying on
your descriptions:

-   read the exact files,

-   grep for symbols,

-   run commands to reproduce errors,

-   pull docs/URLs,

-   optionally use MCP tools to fetch data from external systems.

### Method 2: Tool-structured execution (plan → act → validate)

In practice, most successful Claude Code runs look like:

1.  **Explore** repo state (Read/Grep/Glob + git state)

2.  **Implement** changes (Edit/Write)

3.  **Verify** (Bash: tests/linters/build; optionally Chrome automation;
    optionally hooks)

4.  **Checkpoint safety** enables aggressive refactors without fear.

### Method 3: Deterministic automation (Hooks)

Hooks are user-defined shell commands that run at known lifecycle
points, giving you *guaranteed behavior* (not "if the model remembers").

Hooks can intercept tool use via events like **PreToolUse**, where
matchers include:\
Task, Bash, Glob, Grep, Read, Edit, Write, WebFetch, WebSearch.

# 6) Extension layer: memory, skills, subagents, MCP, plugins

Claude Code has a clean split:

-   **built-in tools** (Read/Edit/Bash/etc.)

-   **extension mechanisms** you can add.

## A. Memory files (CLAUDE.md, CLAUDE.local.md, etc.)

Claude Code supports a memory system where memory files are loaded into
context at launch; more specific files override higher-level ones. It
also notes CLAUDE.local.md is auto-added to .gitignore (useful for
private per-project preferences).

## B. Skills (custom slash commands via SKILL.md)

Skills are packaged instructions in a SKILL.md file; Claude Code can
invoke them when relevant or you call them directly via /skill-name.

## C. Subagents

Subagents are specialist assistants that run in their **own context
window** with their own prompts and can have restricted tool access /
permissions. They can be created through slash commands (like /agents)
or by authoring markdown definitions.

## D. MCP (Model Context Protocol) integrations

Claude Code can connect to external tools/data via MCP servers
(databases, APIs, ticket systems, internal tools, etc.). MCP servers
give Claude Code new callable tools.

## E. Plugins

Plugins bundle extension pieces (skills, agents, hooks, MCP servers) so
they can be shared across projects/teams.

# 7) Config storage (where settings live)

Claude Code stores configuration and state in places like:

-   \~/.claude.json (preferences, OAuth session, MCP server config for
    user/local scopes, per-project state like allowed tools/trust,
    caches)

-   .mcp.json for project-scoped MCP servers (stored separately)

Claude Code also documents cleanup commands that remove \~/.claude,
\~/.claude.json, and project-level .claude / .mcp.json.

# 8) Browser automation option: "Use Claude Code with Chrome" (beta)

Claude Code has a Chrome integration that can perform basic web UI
interactions (navigate, click, type) as part of workflows (separate from
plain WebFetch/WebSearch).

**===================================================================================**

**===================================================================================**

**===================================================================================**

## **Vercel** 

## 3) Vercel (platform + AI Cloud stack)

### A) Core Vercel platform functions (deployment + ops)

-   Build/deploy web apps with a globally distributed platform, with
    workflows + infra geared toward shipping without heavy config
    overhead.

### B) v0 (Vercel's AI app builder)

-   Turns natural language into **production-ready full-stack web
    apps**.

-   Can **search the web**, **inspect sites**, **automatically fix
    errors**, and **integrate with external tools**.

-   **One-click deploy** to Vercel infrastructure.

### C) Vercel AI SDK (TypeScript)

-   Toolkit for building AI apps/agents in TS across popular frameworks
    (React/Next.js/Vue/Svelte/Node, etc.).

-   AI SDK 6 emphasizes:

    -   **Agent abstraction** (define once, reuse),

    -   **Tool execution approval** (human-in-the-loop),

    -   **Type safety end-to-end**.

### D) Vercel AI Gateway

-   "One endpoint, all your models" concept (unified access + easier
    switching).

-   Docs describe model/provider switching without rewriting app logic +
    routing/fallback concepts.

-   Supports **OpenAI-compatible** and **Anthropic-compatible**
    endpoints to reuse existing SDKs/tools.

## Breakdown 3 of 4: Vercel

### What Vercel *is* in practical terms

Vercel is a platform that turns a repo into **deployments**. A
deployment is the result of a successful build and always gets its own
unique URL for previewing/testing.

You can create deployments via:

-   Git provider integrations (push/PR)

-   CLI

-   Deploy Hooks

-   REST API

# 1) The core objects Vercel uses

### A) Project → Deployment → Environment

-   **Project**: the container for settings like domains, env vars,
    protections, and the list of deployments.

-   **Deployment**: each build output becomes a deployable artifact with
    its own URL.

-   **Environments**: Vercel distinguishes at least **Preview** vs
    **Production**, and supports **Custom Environments** on higher
    plans.

**Preview deployments** are typically created when you push to a
non-production branch, open a PR, or run the CLI without the production
flag.

# 2) "How does it work under the hood?" --- Build Output + CDN primitives

### A) The Build Output API is the contract

Vercel's backbone is the **Build Output API**: a **file-system
specification** for an output directory structure that can produce a
Vercel deployment. This is how frameworks (and your builds) "tell"
Vercel what to deploy and how.

The output lives under:

-   .vercel/output/...

-   including configuration like .vercel/output/config.json (routing,
    caching, cron definitions, etc.)

The CLI supports building locally into that output directory and then
deploying it without sending your source code (the "prebuilt" flow).

### B) "Runtimes transform code into Functions served by the CDN"

Vercel's runtime model is: **your source → Functions**. Official docs
describe runtimes as transforming your source code into Functions
"served by our CDN."

That means the platform is fundamentally built around:

-   static assets + caching at the edge

-   functions that run in specific runtimes (Node/Edge/Bun, etc.)

-   routing rules that decide what runs where

# 3) Vercel Functions + runtimes

### A) Vercel Functions (the "server-side" unit)

Vercel Functions run in one of multiple runtimes; the runtime you choose
affects APIs available, performance, and limits.

### B) Node.js runtime (traditional serverless)

In the Node.js runtime, Vercel describes the default behavior as
building/serving functions created within the /api directory.

### C) Edge runtime (V8 isolates, Web APIs)

The Edge runtime is built on top of the V8 isolate model (no
container/VM) and exposes a **Web Standard**-style API surface.

Key operational constraints that matter when coding:

-   Edge functions must begin sending a response within a time window to
    keep streaming working, and can stream for a defined maximum
    duration.

### D) "Edge Functions" naming change you should know

Vercel's changelog notes that **Edge Functions** and **Edge Middleware**
were deprecated as names and replaced by:

-   **Vercel Functions** using the Edge runtime (after the cache)

-   **Routing Middleware** (before the cache)

So when someone says "Edge Functions" today, they usually mean "Vercel
Functions on the Edge runtime."

### E) Routing Middleware

Routing Middleware defaults to the Edge runtime, but you can change the
runtime via a config export (docs show runtime switching guidance).

# 4) Deployment and operations "functions" (what you can *do* on Vercel)

### A) Deployment creation methods

You can deploy via Git, CLI, Deploy Hooks, or REST API.\
Every deployment has a generated URL (retained according to your
retention policy).

### B) Logs and observability

-   **Build logs**: available per deployment and are meant for
    diagnosing build failures.

-   **Runtime logs**: emitted by Middleware and Vercel Functions; the
    CLI can follow logs for a deployment for a limited window.

# 5) Automation: Cron Jobs (scheduled execution)

Vercel supports **Cron Jobs** for scheduled tasks (time-based scheduling
via cron expressions).

Their quickstart describes the typical pattern: create a Vercel Function
and configure the schedule in vercel.json.

# 6) Vercel's AI stack (since you asked about "functions and methods")

### A) Vercel AI Gateway

AI Gateway is presented as "one endpoint, all your models," and the docs
explain how it integrates with the AI SDK so you can specify
models/providers per request.

A notable behavior: provider routing can be dynamic, choosing defaults
based on recent uptime/latency.

### B) Vercel AI SDK

The AI SDK is a TypeScript toolkit for building AI-powered apps/agents
across common web stacks.\
It includes an AI Gateway provider module so you can talk to multiple
model providers through a single interface.

### C) v0

v0 is Vercel's "build with AI" product: generate UI, connect to
backends, one-click deploy to Vercel, and it can "automatically fix
errors" based on diagnostics.

# 7) The "tool surface" you'll actually touch: Vercel CLI

Vercel's CLI is the primary operational interface for automation and CI
usage.\
A few high-signal commands (because these define what the platform can
do from a terminal):

-   vercel (creates a deployment; non-prod by default)

-   vercel pull (cache env vars + project settings locally under
    .vercel/... for local builds/dev parity)

-   vercel build (build locally into .vercel/output using the Build
    Output API)

-   vercel env ... (manage env vars; includes env run to run a command
    using env vars without writing them to disk)

-   vercel logs (follow runtime logs for a deployment; runtime logs come
    from Middleware/Functions)

**===================================================================================**

**===================================================================================**

**===================================================================================**

**Antigravity**

## **Google Antigravity total breakdown**

**Antigravity (from Google) is an agent-first development platform:
instead of "autocomplete + chat," it's built around autonomous agents
that can plan, code, validate, and iterate using direct access to your
editor + terminal + browser, with "Mission Control" style
orchestration.**

### 1) The two main UI surfaces

**A) Editor (IDE view)\
Designed to feel like a modern IDE (importing from VS Code/Cursor is
part of the onboarding flow). It's where code changes happen and where
you'll review diffs and apply edits as the agent works.**

**B) Agent Manager (Mission Control / Manager view)\
A dedicated control center for agent work: you monitor
conversations/tasks, see artifacts, approve actions, and coordinate
work. The codelab explicitly frames Antigravity as a "Mission Control"
for autonomous agents.**

### 2) The core building blocks

#### A) Agents (the "autonomous actor" model)

**Antigravity is explicitly described as presupposing the AI as an
autonomous actor capable of planning → executing → validating →
iterating on complex engineering tasks.**

#### B) Inbox and conversation tracking

**The Agent Manager includes an Inbox that centralizes conversations and
shows: message history, task status, outputs, and whether the agent is
waiting for approval.**

#### C) Planning vs Fast mode

**Antigravity exposes an explicit "thinking style" control:**

-   **Planning: deeper research, task grouping, more artifacts, higher
    thoroughness.**

-   **Fast: direct execution for smaller/local changes where speed
    matters.**

#### D) Model selection

**There's a model selection dropdown and quotas/rate limits can affect
which models are available at any moment. (The codelab calls out Gemini
availability as quota-limited in preview.)**

### 3) The tool capabilities it gives to agents

#### A) Editor access (read/change code)

**Agents can work directly in the IDE, producing verifiable deliverables
rather than just "trust me" claims.**

#### B) Terminal access (run commands)

**Antigravity has a terminal execution policy that controls whether
commands run automatically or require review:**

-   **Always proceed (auto-execute except deny list)**

-   **Request review (human approval per command)**

**It also has an integrated "Command" concept described as generating
complex shell commands in the terminal using natural language.**

#### C) Browser subagent (UI automation + validation)

**Antigravity includes a browser subagent with tools for:**

-   **clicking, scrolling, typing**

-   **reading console logs**

-   **reading pages via DOM capture / screenshots / markdown parsing**

-   **taking videos/recordings**

**The codelab describes a setup flow that involves installing a Chrome
extension so the browser agent can control the browser during tasks.**

### 4) Artifacts: the "trust gap" mechanism

**Artifacts are Antigravity's way of proving work. The codelab describes
them as rich outputs such as:**

-   **task plans, implementation plans**

-   **markdown files, diagrams, images**

-   **browser recordings**

-   **code diffs\
    ...and explicitly says this is to solve the "trust gap" (agent
    claims vs verifiable evidence).**

### 5) Autonomy, permissions, and security controls

**Antigravity's setup includes multiple policy controls that determine
"how autonomous" the agent is:**

#### A) Review policy (artifact approval)

**You can set whether review is:**

-   **always required,**

-   **agent-decided,**

-   **never required.**

#### B) JavaScript execution policy in the browser

**Controls if the agent can run JavaScript in the browser:**

-   **Always proceed (most autonomous, highest risk)**

-   **Request review**

-   **Disabled**

#### C) Browser URL allowlist (anti--prompt injection mitigation)

**The codelab calls out browser prompt injection as a risk and says you
can restrict where the browser agent may navigate via an allowlist file
located at:\
HOME/.gemini/antigravity/browserAllowlist.txt**

### 6) Platform requirements and availability

**The "Getting Started" codelab states (in preview):**

-   **you log in with a personal Gmail account**

-   **you need Chrome**

-   **it's available on Mac/Windows and specific Linux distributions**

-   **it comes with a free quota for premier models.**

## Mapping Antigravity → your toolbelt terms (strict 1:1)

  -----------------------------------------------------------------------------
  Your toolbelt term  Antigravity          What that means in practice
                      equivalent           
  ------------------- -------------------- ------------------------------------
  file_read           **Editor access**    Agent reads files in the IDE context
                                           (open files / project files).

  list_dir            **Project explorer / Agent can orient in the workspace;
                      agent repo           surfaced via artifacts + IDE
                      navigation**         context.

  glob                **Repo discovery     Find file sets as part of
                      (IDE/search)**       exploration; typically reflected in
                                           planning artifacts.

  grep_content /      **Search in          Locate symbols/usages before edits;
  grep_file           workspace**          results usually summarized in
                                           artifacts.

  file_edit           **Agent edits in     Applies diffs/patches in IDE;
                      editor**             evidence shown via diffs/artifacts.

  file_write          **Agent              Same as above, but for new
                      creates/overwrites   files/large rewrites---validated via
                      files**              artifacts/diffs.

  bash                **Terminal           Runs commands under your chosen
                      execution**          "terminal execution policy" (auto vs
                                           review).

  browser_action      **Browser subagent + UI automation +
                      Chrome extension**   DOM/screenshot/console/video-based
                                           validation.
  -----------------------------------------------------------------------------

## **Antigravity → your toolbelt terms (strict 1:1)**

  ----------------------------------------------------------------------------------
  Your term             Antigravity equivalent  What it means in practice
  --------------------- ----------------------- ------------------------------------
  file_read             **Editor file access**  The agent reads files from the open
                                                workspace (like an IDE agent working
                                                directly in-project).

  list_dir              **Workspace explorer +  The agent orients in the workspace
                        agent navigation**      and can enumerate what exists via
                                                the IDE context (not a raw "ls"
                                                tool, but the same outcome).

  glob                  **Workspace search /    Find sets of files as part of
                        discovery**             exploration/planning (IDE search
                                                semantics).

  grep_content /        **Workspace search**    Locate symbols/usages before editing
  grep_file                                     (again, IDE search semantics).

  file_edit             **Agent applies diffs   The agent changes code directly in
                        in the editor**         the workspace (subject to your
                                                review settings).

  file_write            **Agent                 The agent can generate new files or
                        creates/overwrites      rewrite files (subject to your
                        files**                 review settings).

  bash                  **Terminal command      Governed by **Terminal Execution
                        execution**             policy** (auto vs approval) and by
                                                **Allow/Deny lists** depending on
                                                mode.

  browser_action        **Browser tools (web    Governed by **JavaScript Execution
                        open/read/interact)**   policy** + **Browser URL Allowlist**
                                                file.

  "agent rules /        **Antigravity Skills**  Modular "skill packs" that load only
  skills"                                       when relevant (progressive
                                                disclosure; reduces tool/context
                                                bloat).

  "approval gates"      **Review policy +       Review policy controls whether
                        terminal/js policies**  artifacts require review;
                                                terminal/js policies control
                                                command/script autonomy.

  "allowlist/denylist   **Allow List (Off) +    Off = only allow what you list;
  controls"             Deny List (Turbo)**     Turbo = allow everything except what
                                                you deny.
  ----------------------------------------------------------------------------------

## Antigravity operating rules snippet (paste into your workspace rules / team standards)

**\# Antigravity Agent Operating Rules (Workspace)**

**\## 0) Safety defaults**

**- Prefer \*\*Terminal Auto Execution: Off\*\* (Allow List model) for
real work.**

**- Prefer \*\*JavaScript Execution: Request review\*\* (or Disabled on
unknown sites).**

**- Keep Browser URL Allowlist tight and explicit.**

**\## 1) Required working method (every task)**

**1) Establish ground truth first:**

**- Identify workspace + target modules/files.**

**- If git repo: check clean state and branch before edits.**

**2) Read before edit:**

**- Never change code you haven't opened/read in-context.**

**3) Minimal change-set:**

**- Smallest diff that solves the task; no drive-by refactors.**

**4) Verify:**

**- Run at least one relevant verification step (tests/build/lint)
before claiming done.**

**5) Evidence:**

**- Provide: what changed, why, how verified, and what remains
risky/unknown.**

**\## 2) Terminal policy rules**

**\### Recommended baseline (secure)**

**- Set Terminal Command Auto Execution to \*\*Off\*\*.**

**- Allow List should include only "safe" introspection commands needed
for your workflow**

**(e.g., git status/diff/log, ls, cat/sed for reads, test/build
commands).**

**\### If you ever use Turbo (not recommended)**

**- Deny List MUST include at minimum:**

**- rm, rmdir, sudo, curl, wget**

**- Treat Turbo as "danger zone": only for narrow, supervised
sessions.**

**\## 3) Browser policy rules**

**- Only browse domains present in Browser URL Allowlist.**

**- Any action that requires credentials or payments:**

**- stop and request user approval.**

**- Prefer "read-only" browsing (no JS execution) unless you explicitly
need interaction/validation.**

**\## 4) Skills**

**- Put repeated workflows into Skills (formatters, commit conventions,
validation steps)**

**so the agent loads the procedure only when relevant.**

**\## 5) What "done" means**

**A task is only "done" when:**

**- the diff is shown/summarized,**

**- verification was run (or explicitly cannot be run, with reason),**

**- and there's a clear next action if something failed.**

## **Add a minimal Allow List for terminal auto-execution**

**In Antigravity → Settings → Advanced Settings → Terminal, under Allow
List Terminal Commands, add only these "safe introspection" commands:**

-   **pwd**

-   **ls**

-   **ls -al**

-   **git status**

-   **git status \--porcelain=v1**

-   **git diff**

-   **git diff \--stat**

-   **git log -1 \--oneline**

-   **git rev-parse \--show-toplevel**

-   **git rev-parse \--abbrev-ref HEAD**

**This follows the "Off policy = positive security model" approach
(everything blocked unless explicitly allowed).**

**Important: the codelab notes you may need to restart Antigravity for
Allow List changes to take effect.**

## **Antigravity hardening pack**

### 1) Terminal execution policy

**Keep: Terminal Command Auto Execution = Off (most secure).**

**Why: Off + Allow List means nothing runs automatically unless
explicitly permitted.**

#### Recommended Allow List sets

**You already added a minimal introspection set. Here are *optional*
add-on bundles you can paste in as needed per project type:**

**A) Universal "read-only + git + versions"**

-   **whoami**

-   **uname -a**

-   **date**

-   **which**

-   **which git**

-   **python \--version**

-   **node \--version**

-   **npm \--version**

**B) Node/JS project verification**

-   **npm test**

-   **npm run build**

-   **npm run lint**

**C) Rust project verification**

-   **cargo test**

-   **cargo fmt \--check**

-   **cargo clippy**

> **Note: The codelab explicitly warns you may need to restart
> Antigravity for Allow List / Deny List changes to take effect.**

### 2) If you ever use Auto or Turbo mode (not recommended)

**Antigravity documents three modes: Off / Auto / Turbo, where Turbo
auto-executes everything unless denied.**

**If you *ever* switch to Turbo, set a Deny List immediately. The
codelab's starter Deny List is:**

-   **rm**

-   **rmdir**

-   **sudo**

-   **curl**

-   **wget**

**That Deny List is specifically described as the "safeguard" for Turbo
(and sometimes Auto).**

### 3) Review policy (Artifacts)

**During setup, Antigravity exposes a Review policy controlling who
decides whether artifacts need review:**

-   **Always Proceed**

-   **Agent Decides**

-   **Request Review**

**Recommended: Request Review\
Reason: artifacts are Antigravity's "trust gap" mechanism (plans, diffs,
screenshots/recordings). If you're building production systems, "always
ask" keeps you in control.**

### 4) JavaScript execution policy (browser tool safety)

**Antigravity explicitly warns that allowing JS execution increases
exposure to exploits. It provides:**

-   **Always Proceed**

-   **Request review**

-   **Disabled**

**Recommended default: Request review\
Recommended for unknown sites: Disabled**

### 5) Browser URL Allowlist (critical)

**Antigravity recommends a Browser URL Allowlist to reduce prompt
injection risk and stores it at:\
HOME/.gemini/antigravity/browserAllowlist.txt**

#### Starter browserAllowlist.txt (safe dev-doc domains)

**Paste domains only, one per line:**

**developers.google.com**

**cloud.google.com**

**github.com**

**docs.github.com**

**npmjs.com**

**nodejs.org**

**rust-lang.org**

**docs.rs**

**crates.io**

**python.org**

**pypi.org**

**vercel.com**

**anthropic.com**

**openai.com**

**This aligns with the codelab guidance: "ensure only trusted domains
are entered."**

## Skills (optional, but worth doing)

**Antigravity Skills are a directory-based package containing SKILL.md
(plus optional scripts/templates), and they're designed for progressive
disclosure so you don't bloat context/tooling.**

### Recommended 3 skills to create first

1.  **SAFE_GIT_CHECKPOINT**

    -   **Standardizes git status → read → edit → diff → verify every
        time.**

2.  **VERIFY_BY_STACK**

    -   **Chooses verify commands based on repo type
        (Node/Rust/Python).**

3.  **NO_DESTRUCTIVE_COMMANDS**

    -   **Codifies "never run destructive commands unless user
        approves."**

**Antigravity's Skills codelab explicitly frames skills as on-demand
workflow modules and notes they can bundle scripts for multi-step
actions.**

**===================================================================================**

**===================================================================================**

**===================================================================================**

**Stitch**

**There are two different "Stitch" things from Google that show up in
search:**

-   **Stitch (Google Labs / UI design) --- the AI tool that generates UI
    designs + front-end code from**

## **What Stitch does**

**Stitch (a Google Labs experiment) turns:**

-   **a plain-English prompt (what you want to build + style
    constraints), and/or**

-   **an image reference (wireframe/sketch/screenshot)**

**...into UI designs plus front-end code you can reuse.**

**It's positioned explicitly as a way to get you past the "blank canvas"
and into an editable starting point quickly.**

## Inputs Stitch accepts

### 1) Text prompts

**You describe the app and the UX feel (colors, tone, layout
preferences, etc.). Stitch generates an interface aligned to that
description.**

### 2) Image prompts

**You can provide a visual reference (wireframe, rough sketch,
screenshot) to guide structure and style.**

## Outputs Stitch produces

### 1) UI design variants

**Stitch can generate multiple variants so you can explore different
styles/layouts quickly.**

### 2) Front-end code

**Alongside the visuals, Stitch outputs exportable front-end code meant
to be dropped into your project as a starting point.**

### 3) Figma handoff

**Stitch supports exporting/pasting the design into Figma for refinement
and team collaboration.**

## How the workflow is intended to run

**Stitch's own "shape" is basically:**

1.  **Generate from text and/or an image**

2.  **Iterate (chat-based refinements + theme adjustments)**

3.  **Branch via variants (try different looks without losing the first
    result)**

4.  **Export to code and/or Figma for real development work**

## The models behind it

**At launch, Stitch was described as leveraging Gemini 2.5 Pro for
multimodal UI generation.\
Later, Google announced Stitch was getting Gemini 3 for higher-quality
UI generation.**

## What "functions" Stitch is capable of in plain terms

**Here's the practical capability list (the stuff you actually *do* with
it):**

-   **Generate UI from natural language (mobile or web UIs)**

-   **Generate UI from image references (wireframes, sketches,
    screenshots)**

-   **Produce multiple variants of the same concept**

-   **Refine via interactive iteration (conversational changes +
    styling/theme adjustments)**

-   **Export front-end code (so engineering can start with real
    scaffolding)**

-   **Export to Figma for design-team refinement**

## Stitch + coding agents: MCP server + "Agent Skills"

**This is the part that matters if you're wiring it into an "agent
stack."**

### Stitch MCP server (tool bridge)

**There's an ecosystem forming around a Stitch MCP server (MCP = Model
Context Protocol) so coding agents can interact with Stitch
artifacts/projects as callable tools.**

**Two concrete signals:**

-   **A Google Labs code repo specifically for Stitch Agent Skills
    designed to work with a "Stitch MCP server," and it explicitly calls
    out compatibility with agents like Antigravity / Gemini CLI / Claude
    Code / Cursor.**

-   **A dedicated Gemini CLI extension for Stitch that says it
    "interacts with the Stitch MCP server using natural language
    commands."**

### What the skills typically mean

**In practice, "skills" are reusable procedures like:**

-   **generating a design-system / design-md artifact,**

-   **turning designs into component code (e.g., React components),**

-   **syncing assets/structure between Stitch ↔ your repo**

**(Exact skill inventory depends on the repo version you pull, but the
"skills + MCP server" pattern is the key integration mechanism.)**

## Limits you should plan around

-   **Stitch is experimental and is framed as a fast ideation → scaffold
    tool, not a "final pixel-perfect design system replacement." (Even
    supportive reviews emphasize it's strongest at getting you
    started.)**

-   **Early coverage noted language/support constraints (for example,
    English prompts at launch).**

## Strict 1:1 mapping to your "toolbelt terms"

  -----------------------------------------------------------------------------
  Your term         Stitch equivalent    What that means
  ----------------- -------------------- --------------------------------------
  file_read         **Image reference    You "read" an existing UI by uploading
                    input**              a wireframe/screenshot to guide
                                         generation.

  file_write        **Code export**      Stitch emits front-end code you then
                                         write into your repo.

  file_edit         **Chat/theme         Iteratively adjust layout/colors/UX
                    refinement**         direction via the tool's iteration
                                         flow.

  browser_action    **Built-in           You visually validate by reviewing
                    preview/variants**   generated variants and previews.

  bash / grep /     **No direct          Those are repo/terminal primitives;
  list_dir          equivalent**         Stitch stays on the design→code side.
  -----------------------------------------------------------------------------

**Stitch itself is meant to generate UIs from text/images and then
export front-end code (and optionally "paste to Figma").\
The Stitch Skills repo is explicitly built to work with a Stitch MCP
server, and there's also a Gemini CLI Stitch extension that talks to the
Stitch MCP server using natural language commands.\
The stitch-loop skill doc also defines a very concrete "build loop"
(baton file, DESIGN.md, SITE.md, MCP tool calls, and integration
steps).**

**\# STITCH_RULES.md --- Agent Operating Rules (Stitch → Repo)**

**\## Purpose**

**Use Stitch to generate UI screens + code, then integrate cleanly into
the repo with:**

**- consistent design system**

**- no placeholders**

**- verified output**

**- complete logging (prompts + assets + diffs)**

**\-\--**

**\## 0) Hard safety boundaries**

**1) No destructive commands (rm, sudo, disk ops) unless user explicitly
approves.**

**2) Never leak secrets (env vars, tokens, cookies, auth headers,
private keys).**

**3) No "invented" features: if Stitch output doesn't include it, you
must implement it or mark it as TODO.**

**4) No silent rewrites: keep diffs minimal and scoped to the current
page/component.**

**\-\--**

**\## 1) Required project files (source of truth)**

**- DESIGN.md**

**- The design system: typography, spacing, colors, components, layout
rules**

**- MUST be copied into each Stitch prompt (as a block) to keep outputs
consistent**

**- SITE.md**

**- Sitemap + what pages already exist + roadmap for next pages**

**- MUST check this before generating anything to avoid duplicating
existing pages**

**- stitch.json**

**- Persist Stitch projectId (do not regenerate projectId every run)**

**- next-prompt.md (optional but recommended)**

**- "Baton" file for next task + YAML frontmatter page name**

**(If DESIGN.md doesn't exist, generate it first using your Stitch
skills flow / design-md skill pattern.)**

**\-\--**

**\## 2) Stitch MCP protocol (required tool flow)**

**\### Step A --- Discover the Stitch MCP tool prefix**

**- Call \`list_tools\` and identify the Stitch MCP namespace prefix
(varies by host).**

**\### Step B --- Get or create the Stitch project**

**- If \`stitch.json\` exists: load \`projectId\` from it.**

**- Else:**

**- call \`\[stitch_prefix\]:create_project\`**

**- write returned projectId to \`stitch.json\` (persist forever)**

**\### Step C --- Generate a screen from text**

**Call:**

**- \`\[stitch_prefix\]:generate_screen_from_text\`**

**- \`projectId\`: from stitch.json**

**- \`prompt\`: MUST include:**

**1) the page goal + page structure**

**2) the full DESIGN SYSTEM block copied from DESIGN.md**

**3) explicit deviceType (DESKTOP unless told otherwise)**

**- \`deviceType\`: DESKTOP (default)**

**\### Step D --- Retrieve exports (HTML + screenshot)**

**Call:**

**- \`\[stitch_prefix\]:get_screen\`**

**Then download and store:**

**- \`htmlCode.downloadUrl\` → save to \`queue/{page}.html\`**

**- \`screenshot.downloadUrl\` → save to \`queue/{page}.png\`**

**\-\--**

**\## 3) Integration rules (repo correctness)**

**1) Promote \`queue/{page}.html\` into the real site/app location**

**- If static: \`site/public/{page}.html\`**

**- If framework: convert into components/pages (e.g. Next/React
routes)**

**2) Fix asset paths so they're correct in the deployed environment
(relative/public-safe)**

**3) Wire navigation:**

**- Replace \`href=\"#\"\` placeholders with real routes/pages**

**- Add new page to global nav only if it belongs in SITE.md sitemap**

**4) Enforce consistent shell:**

**- headers/footers must match the rest of the project (no one-off
chrome)**

**\-\--**

**\## 4) Verification rules (no "done" without proof)**

**Minimum:**

**- run the project's build/lint/test command(s) for the stack (whatever
the repo uses)**

**UI fidelity (recommended):**

**- Start a local server and open the generated page**

**- If a Chrome DevTools MCP server is available:**

**- navigate to the page**

**- take a rendered screenshot**

**- compare it against \`queue/{page}.png\` to catch layout drift**

**If verification can't be run, you must say exactly why and what
command you need from the user.**

**\-\--**

**\## 5) Required logging (append-only)**

**Append a log entry for every run to AGENTS.md (or STITCH_LOG.md):**

**\### LOG ENTRY FORMAT**

**- Timestamp:**

**- Page:**

**- Stitch projectId:**

**- Stitch prompt (full, including design system block):**

**- Stitch screen id (if provided):**

**- Saved artifacts:**

**- queue/{page}.html**

**- queue/{page}.png**

**- Integration target path(s):**

**- Diff summary (\`git diff \--stat\`):**

**- Verification commands + pass/fail:**

**- Known issues / TODO:**

**\-\--**

**\## 6) Optional "Build Loop" baton rules (highly recommended)**

**If using next-prompt.md:**

**- The YAML \`page:\` field determines output filename/page name.**

**- The baton MUST include the DESIGN SYSTEM block copied from
DESIGN.md.**

**- The baton MUST be updated before finishing so the next iteration has
a clear task.**

**This snippet is aligned with the Stitch Build Loop skill's concrete
workflow (baton file, DESIGN.md/SITE.md, MCP calls like create_project,
generate_screen_from_text, get_screen, and saving HTML/screenshot to
queue/).\
And it reflects Stitch's intended "generate → iterate → export code /
paste to Figma" pipeline.**

## **Step 2 --- Add DESIGN.md + next-prompt.md baton templates**

**Below are copy-paste ready templates. Create these two files at your
repo root.**

### 2A) Create DESIGN.md

**\# DESIGN.md --- Design System Source of Truth**

**\## 0) Design goals**

**- Desktop-first layout (responsive down to mobile)**

**- Clean, high-contrast, readable typography**

**- Consistent spacing scale**

**- Components are reusable and predictable**

**- No placeholder UI: all buttons/links must route or be explicit
TODO**

**\## 1) Layout rules**

**- Max content width: 1200px (centered)**

**- Page padding: 24px desktop, 16px mobile**

**- Grid: 12-col desktop, 4-col mobile**

**- Card radius: 14px**

**- Shadow: subtle, one consistent token**

**- Divider: 1px, low-contrast**

**\## 2) Spacing scale (only these values)**

**- 4, 8, 12, 16, 24, 32, 48, 64**

**\## 3) Typography**

**- Primary font: system-ui (or project default)**

**- Headings:**

**- H1: 32px / 1.2**

**- H2: 24px / 1.25**

**- H3: 18px / 1.3**

**- Body: 14--16px / 1.5**

**- Labels: 12px / 1.4**

**\## 4) Color tokens (use tokens, not random colors)**

**- Background: #0B0F17**

**- Surface: #111827**

**- Surface-2: #0F172A**

**- Border: #1F2937**

**- Text: #E5E7EB**

**- Muted text: #9CA3AF**

**- Primary: #3B82F6**

**- Primary hover: #2563EB**

**- Success: #22C55E**

**- Warning: #F59E0B**

**- Danger: #EF4444**

**\## 5) Components (required behaviors)**

**\### Buttons**

**- Primary / Secondary / Ghost**

**- Disabled state is visible**

**- Loading state if action is async**

**\### Inputs**

**- Visible label (not placeholder-only)**

**- Error message area**

**- Consistent focus ring**

**\### Navigation**

**- Top-level nav must be consistent across pages**

**- Links must be real routes/anchors (no href=\"#\")**

**- If a route doesn't exist yet, label it TODO and do not ship it as
clickable**

**\### Cards**

**- Title, optional subtitle, content region, optional footer actions**

**\### Tables (if used)**

**- Sticky header on desktop**

**- Row hover on desktop**

**- Mobile fallback: stacked rows**

**\## 6) Interaction rules**

**- No "dead" controls.**

**- Every control must be:**

**- wired to a route/action, OR**

**- clearly marked as TODO (non-clickable).**

**\## 7) Accessibility**

**- Basic keyboard navigation**

**- Buttons and links have accessible names**

**- Color contrast: avoid muted-on-muted**

**\## 8) Export rules (Stitch → repo)**

**- Prefer semantic HTML**

**- Avoid inline styles unless necessary**

**- Use the project's existing CSS/Tailwind conventions if present**

### 2B) Create next-prompt.md (the baton file)

**This is what you edit before each Stitch run. The agent copies this
into Stitch verbatim.**

**\-\--**

**page: \"PAGE_NAME_HERE\"**

**device: \"DESKTOP\"**

**output_html: \"queue/PAGE_NAME_HERE.html\"**

**output_png: \"queue/PAGE_NAME_HERE.png\"**

**\-\--**

**\# Goal**

**Describe what this page must do in 3--8 bullets. Be concrete.**

**- Primary user goal:**

**- Secondary goal:**

**- Data shown:**

**- Primary CTA:**

**- Secondary CTA:**

**- Navigation targets:**

**- Error/empty states:**

**\# Page structure requirements**

**List the exact sections in order from top to bottom.**

**Example:**

**1) Header (shared global header)**

**2) Page Title + breadcrumbs**

**3) Filters row (search + dropdowns)**

**4) Main content grid (cards)**

**5) Detail panel (optional)**

**6) Footer (shared)**

**\# Wiring rules (NO placeholders)**

**- No \`href=\"#\"\` or dead buttons.**

**- Every button/link must route to a real page/anchor.**

**- If something truly can't be wired yet, it MUST be labeled TODO and
rendered disabled (non-clickable).**

**\# Design system block (MUST include verbatim)**

**Paste the full contents of DESIGN.md below this line:**

**\-\--BEGIN_DESIGN_SYSTEM\-\--**

**(PASTE DESIGN.md CONTENT HERE)**

**\-\--END_DESIGN_SYSTEM\-\--**

## Step 3 --- Create SITE.md (quick sitemap skeleton)

**Create this now so you never generate duplicate pages.**

**\# SITE.md --- Sitemap + Page Inventory**

**\## Existing pages**

**- (list current pages/routes here)**

**\## Planned pages (next)**

**- (list next pages you intend to generate with Stitch)**

**\## Navigation rules**

**- Global header links:**

**- (list)**

**- Sidebar links (if any):**

**- (list)**

**\## Notes**

**- No new pages unless explicitly added here first.**

**- Every new page must be linked from at least one existing page (or
explicitly marked as orphan with reason).**

## What you have now (complete Stitch workflow kit)

-   **STITCH_RULES.md (you confirmed)**

-   **DESIGN.md (design system anchor)**

-   **next-prompt.md (baton / repeatable prompt)**

-   **SITE.md (page inventory + no-duplicate control)**

**This matches the Stitch "loop" workflow pattern: keep a persistent
project, generate screens, export HTML+PNG into a queue, then
integrate/verify.
([skills.sh](https://skills.sh/google-labs-code/stitch-skills/stitch-loop?utm_source=chatgpt.com))**

# **Stitch → Repo Integration Checklist (Rust backend + Yarn frontend, Arch Linux)**

## 0) Output contract from Stitch

**Stitch produces (keep these *unchanged* as source artifacts):**

-   **queue/\<page\>.html**

-   **queue/\<page\>.png**

**Rule: never edit the queue/ copies. Treat them as "golden exports."**

## 1) Repo structure (recommended, works with any Rust backend)

**Use (or map to) this structure:**

-   **queue/ --- raw Stitch exports (input only)**

-   **ui/ --- your frontend sources + build output (Yarn workspace)**

    -   **ui/src/pages/ or ui/pages/ --- where page implementations live
        (framework-specific)**

    -   **ui/public/ or ui/dist/ --- final static output (depends on
        your tooling)**

-   **server/ --- Rust backend (Actix/Axum/etc.)**

    -   **server/src/...**

    -   **server/Cargo.toml**

**If your repo is different, keep the same roles (queue vs ui vs
server), just change paths.**

## 2) Integration flow (the "Stitch → Real Page" pipeline)

### 2.1 Promote HTML into your real UI layer

**Pick ONE of these patterns:**

**Pattern A --- Static page served as-is (fastest, safest)**

-   **Copy queue/\<page\>.html → ui/public/\<page\>.html (or your static
    pages directory)**

-   **Update asset paths (/assets/\... or relative paths that match your
    host)**

**Pattern B --- Componentized page (React/Next/etc.)**

-   **Convert queue/\<page\>.html into a page component:**

    -   **class → className (if JSX)**

    -   **replace dead href=\"#\" with real routes**

    -   **extract repeated blocks into components (Header, Sidebar,
        Card, etc.)**

**Pattern C --- Rust template (Tera/Askama/etc.)**

-   **Move structure into server/templates/\<page\>.html**

-   **Serve via Rust routing**

-   **Keep static assets under server/static/ (or equivalent)**

**Rule: whichever pattern you choose, the end result must be reachable
from real navigation (no orphan pages unless explicitly documented in
SITE.md).**

## 3) "No placeholders" enforcement (mandatory)

**Before anything is "done," the repo must pass:**

### 3.1 Hard fail checks

**Run these searches (Yarn/Rust doesn't matter --- these are repo
checks):**

-   **No dead hrefs: href=\"#\"**

-   **No dead buttons: buttons with no action and not marked TODO**

-   **No fake routes: "/todo", "/placeholder", etc.**

### 3.2 What to do if something isn't ready yet

**If a link/action truly can't be implemented yet:**

-   **Render it disabled**

-   **Label it clearly: TODO: \<what will happen here\>**

-   **Log it in AGENTS.md and/or your Stitch log entry**

## 4) Build + verification (NO npm/npx)

## 4.1 Yarn-only frontend build (Arch Linux)

**All frontend actions must be via Yarn scripts, not npx.**

**Allowed**

-   **yarn install**

-   **yarn build**

-   **yarn dev**

-   **yarn lint**

-   **yarn test**

**Not allowed**

-   **npm ...**

-   **npx ...**

-   **yarn dlx ... (it's the same "download and execute" pattern)**

### Tailwind without npx

**If Tailwind is used:**

-   **Tailwind CLI must be in devDependencies**

-   **Provide a script in ui/package.json, e.g.:**

    -   **\"build:css\": \"tailwindcss -c tailwind.config.js -i
        ./src/input.css -o ./public/assets/app.css \--minify\"**

-   **Then run: yarn build:css**

**Also ensure Tailwind content: \[\] includes any new files you added
(pages/components).**

## 4.2 Rust-only backend build verification (Cargo)

**Backend verification must be Cargo-first, and should include:**

-   **cargo fmt \--check**

-   **cargo clippy \-- -D warnings**

-   **cargo test**

-   **cargo build \--release**

**If your repo uses a workspace, run these at the workspace root (or -p
\<crate\> if needed).**

## 5) Runtime validation (local proof)

**Do at least one of the following:**

### 5.1 Frontend runtime proof

-   **yarn dev (or whatever your UI uses)**

-   **Manually load the new page and click through nav items that you
    wired**

### 5.2 Backend runtime proof (Rust)

-   **cargo run (or your normal run command)**

-   **Hit a health route, and any page routes you added (if serving
    pages via Rust)**

## 6) Required logging (append-only)

**Append an entry to AGENTS.md (or STITCH_LOG.md) containing:**

-   **Timestamp**

-   **Page name + route/path**

-   **Stitch prompt (full)**

-   **Artifacts saved:**

    -   **queue/\<page\>.html**

    -   **queue/\<page\>.png**

-   **Integration targets (final file paths)**

-   **git diff \--stat**

-   **Verification commands run (Yarn + Cargo) and pass/fail**

-   **Any TODOs (must be disabled in UI)**

# Step 1 (do this now)

**Run this single command at your repo root:**

**git rev-parse \--show-toplevel**

**===================================================================================**

**===================================================================================**

**===================================================================================**

**Google Ad Manager DAI**

**===================================================================================**

**===================================================================================**

**===================================================================================**

**n8n**

**n8n is a workflow automation runtime + visual editor where you build a
directed flow of nodes. Nodes are mostly Triggers (start a workflow) and
Actions (do work), plus Core utility nodes (transform, route, merge,
wait, etc.).**

**A workflow execution is essentially:**

1.  **Trigger fires (Webhook / Schedule / App trigger / etc.)**

2.  **Nodes run in order/branches, passing data forward**

3.  **Execution is stored/logged and can be inspected/retried**

### Data model (how information moves)

**n8n passes data between nodes as an array of objects ("items"). Most
nodes operate item-by-item.**

**To reference/transform data, n8n uses Expressions (like
{{\$json.foo}}, {{\$items()}}, etc.) to pull values from
current/previous nodes and to compute parameters dynamically.**

### "Coding methods" inside n8n (how it does custom logic)

**There are two main "developer" mechanisms:**

1.  **Expressions (lightweight, everywhere)\
    Used inside node fields to compute values, select fields, build
    strings, choose routes, etc.**

2.  **Code node (heavyweight, programmable step)\
    Lets you run custom JavaScript or Python as a workflow step to
    transform data or implement logic not covered by built-in nodes.**

#### Task runners (how code is executed safely)

**For code execution, n8n uses task runners to run user-provided
JS/Python in a more isolated way. For production, n8n recommends
external mode for better isolation.\
Key runner controls (examples):**

-   **enable runners: N8N_RUNNERS_ENABLED**

-   **choose mode: N8N_RUNNERS_MODE=internal\|external**

-   **auth token for external runners: N8N_RUNNERS_AUTH_TOKEN\
    Hardening guidance exists specifically for these runners.**

### Reliability + operations (what it can do when things break)

**Error workflows: you can attach an Error Workflow to any workflow. If
an execution fails, the error workflow runs (starting with an Error
Trigger) so you can alert, log, or auto-remediate.**

**Webhooks as "API endpoints": the Webhook node can start workflows and
can also return responses (immediately, after completion, or via
"Respond to Webhook"), making it usable like a lightweight API
handler.**

**Scaling with Queue Mode: n8n supports queue mode where executions are
queued (using Redis/Bull) and processed by workers. This is the core
pattern for higher throughput and separation of "UI/API" from
"workers."**

**CLI operations: n8n includes CLI commands for things like starting
workflows and importing/exporting workflows/credentials.**

### Security model (what you must treat as "high risk")

**n8n's power comes from nodes that can touch the filesystem or run
commands. That's also the risk surface.**

-   **Execute Command node runs shell commands on the host where n8n
    runs, and it's disabled by default starting from n8n 2.0 because
    it's a high-risk capability.**

-   **Read/Write Files from Disk reads/writes files on the machine
    running n8n (self-hosted only).**

-   **n8n provides security-related environment variable configuration
    for self-hosting (auth/access controls).**

#### Recent critical security context (you should bake this into your baseline)

**There was a critical vulnerability CVE-2025-68668 involving sandbox
escape in the Python Code Node (Pyodide-based) affecting versions before
2.0.0; it's patched in 2.0.0 and tied to the move toward safer runner
isolation.\
Also, there have been other recent high-severity reports around exposed
instances---so treat "publicly reachable n8n" as something to harden
aggressively.**

## Strict 1:1 mapping --- your toolbelt → n8n equivalents

  -----------------------------------------------------------------------
  Your term             Closest n8n equivalent
  --------------------- -------------------------------------------------
  list_dir              **Read/Write Files from Disk** (list/read/write
                        on the n8n host filesystem; self-hosted only)

  file_read             **Read/Write Files from Disk** (read file
                        contents into workflow data)

  grep_content /        **Code node** (JS/Python) performing text search
  grep_file             across incoming data or file contents you loaded
                        into items

  file_edit /           **Read/Write Files from Disk** (write/update
  file_write            files on the host filesystem)

  bash                  **Execute Command** node (run shell commands on
                        the host; disabled by default in v2+ due to risk)

  browser_action        **Webhook** + **HTTP Request** nodes (receive
                        requests / call web apps & APIs; Webhook can
                        respond like an endpoint)
  -----------------------------------------------------------------------

## "Rules snippet" you can drop into AGENTS.md for n8n

**Use this as your baseline policy (tight, production-minded):**

-   **No public editor access. Only trusted admins get workflow edit
    rights.**

-   **Assume workflow-edit == code-exec risk. Treat it like repo write
    access.**

-   **Keep Execute Command disabled unless explicitly required and
    isolated.**

-   **Prefer Webhook + HTTP Request over shelling out for integrations
    whenever possible.**

-   **Use task runners in external mode for production code execution;
    apply hardening guidance.**

-   **Use error workflows on critical automations (alert + capture
    inputs + execution id).**

-   **If queue mode is enabled, run UI/API separately from workers;
    monitor Redis connectivity and worker health.**

-   **Log every workflow change (who/what/why) and export versions via
    CLI for backup.**

## **Security-hard baseline**

### 1) Network exposure model (what you expose, what you never expose)

**Best practice: treat the editor/UI as *private admin-only*, and only
expose the minimum set of inbound endpoints you actually need (usually
Webhooks). n8n's own docs lean heavily on "isolate n8n" + reverse proxy
base-url correctness, because that's where people accidentally
overexpose things.**

**Reverse proxy correctness (non-negotiable):**

-   **Set your public webhook base URL with WEBHOOK_URL, and set
    N8N_PROXY_HOPS properly behind a proxy.**

-   **Keep cookies locked to HTTPS (N8N_SECURE_COOKIE=true) and set
    SameSite appropriately.**

### 2) Editor roles + access control (who can edit automations)

**There are *two layers* depending on edition/plan:**

-   **Core user types: Owner + Member (and Admin on Pro/Enterprise)**

-   **Projects/RBAC (not Community edition): group workflows/credentials
    into projects and assign roles per project; feature availability
    depends on plan.**

**Hard baseline rules:**

-   **Only 1--2 people should have "Owner/Admin" level.**

-   **Everyone else should be read-only / execution-only wherever
    possible via Projects/RBAC.**

-   **Separate "prod automations" into their own project so experiments
    don't share credentials/workflows.**

### 3) Node allow-lists (block dangerous capabilities up front)

**n8n supports blocking nodes by environment variable. The docs call
out:**

-   **NODES_EXCLUDE (with defaults that already exclude some dangerous
    nodes like executeCommand / localFileTrigger)**

-   **Disabling community packages (N8N_COMMUNITY_PACKAGES_ENABLED)**

-   **Disabling Python execution (N8N_PYTHON_ENABLED)**

**Hard baseline stance:**

-   **Keep *only* the nodes you intend to allow in prod.**

-   **Explicitly exclude anything that touches the filesystem, shells,
    arbitrary code, or "open ended" networking unless you truly need
    it.**

### 4) Lock down what Code/Expressions can access (env + filesystem)

**Two high-leverage controls in the official security env list:**

-   **Block environment-variable access in expressions/Code node:
    N8N_BLOCK_ENV_ACCESS_IN_NODE=true**

-   **Restrict file access to approved directories only:
    N8N_RESTRICT_FILE_ACCESS_TO=\...**

**This is the difference between "a workflow can read secrets / crawl
your server" vs "a workflow can only operate inside a sandbox you
defined."**

### 5) Task runners (how you isolate Code node execution)

**n8n now treats "run user code" as a first-class risk surface:**

-   **Task runners are used to execute user-provided JS/Python in the
    Code node.**

-   **Internal mode is not recommended for production; use external mode
    for isolation.**

-   **In v2.0+, if you use external mode in Docker, you must run a
    separate n8nio/runners image (task runner removed from the main
    image).**

**Hardening guidance (runner container):\
n8n publishes a specific "hardening task runners" guide including
running as an unprivileged user (nobody/65532) and other container
hardening measures.**

### 6) Reduce surface area: disable APIs you don't need

**If you don't need n8n's public API on that instance:**

-   **You can disable the Public API and Swagger UI via environment
    variables (N8N_PUBLIC_API_DISABLED,
    N8N_PUBLIC_API_SWAGGERUI_DISABLED).**

### 7) Webhook endpoints: treat them like product APIs

**Your inbound "public" entry points are typically Webhook triggers. The
Webhook node supports multiple auth methods and security controls
(auth + response behavior).\
So you can design each webhook like a real API route: auth required,
validated input, and a controlled output.**

## AI-agent patterns inside n8n

### Pattern A: Chat → Agent → Tools (the "assistant inside n8n" pipeline)

-   **Chat Trigger starts and manages chat interactions and can connect
    to a memory sub-node.**

-   **Tools Agent is n8n's agent optimized for tool use and follows
    LangChain tool-calling conventions.**

**Hard baseline: don't give the agent raw "god tools." Give it a *small
toolbox*.**

### Pattern B: Human approval gates for risky tool calls

**n8n supports pausing execution until a person approves/denies specific
tool calls ("human-in-the-loop").\
Use this for:**

-   **anything that spends money**

-   **anything that writes to production systems**

-   **anything that contacts external networks beyond your allow-list**

### Pattern C: Let AI fill only *specific* parameters (instead of full control)

**\$fromAI() lets AI fill tool parameters, but only for tools connected
to the Agent---and it's explicitly not for the Code tool.\
That's a safety feature: it nudges you toward structured tool usage
rather than "run arbitrary code."**

**Practical safe pattern:**

-   **Lock the tool to a fixed endpoint (or a small allow-list)**

-   **Let AI fill only the narrow fields (like email, subject,
    customer_id)**

-   **Validate those fields before execution (or require approval)**

### Pattern D: Multi-agent orchestration inside a workflow

**If you want "specialists":**

-   **AI Agent Tool node allows a primary agent to delegate to other
    agents as tools (multi-agent orchestration).**

**This maps really well to your "swarm" approach: supervisor agent
routes tasks to narrow, controlled specialist agents.**

### Pattern E: MCP integration (expose workflows as tools to outside agents)

**You have two MCP routes:**

1.  **Instance-level MCP server: connect MCP clients to your instance
    and expose only workflows you enable. You can also completely
    disable MCP endpoints via N8N_DISABLED_MODULES=mcp.**

2.  **MCP Server Trigger node: expose tools from a single workflow via
    an MCP endpoint.**

**Security takeaway: MCP is powerful, but it's still a remote tool-call
surface---treat it like an API product with explicit exposure
decisions.**

## Building this into your own dashboard/program

**You generally don't "embed n8n" as your product UI. You use n8n as an
automation runtime, and your dashboard is the control plane.**

### Option 1: Your dashboard triggers workflows via Webhooks (recommended)

**Flow:**

-   **Your Rust API (or dashboard backend) calls an n8n Webhook endpoint
    to run a workflow.**

-   **The workflow does work and either:**

    -   **returns a result immediately, or**

    -   **calls back to your API with status/results.**

**This keeps n8n's editor private and turns n8n into a
worker/orchestrator. Webhook triggers are designed for exactly this.**

### Option 2: Your dashboard reads "execution status" from your own DB (recommended)

**Instead of giving your app direct access to n8n internals:**

-   **Have the workflow write "execution started / finished / failed"
    events into your database (or call your API).**

-   **Your dashboard reads status from your DB, not from n8n.**

**This is usually cleaner for production, and it avoids enabling/
exposing n8n APIs broadly. (If you don't need the Public API, disable
it.)**

### Option 3: Use MCP so external agents can call workflows as tools

**If your "assistant" (Claude Code / Codex CLI / ADK) needs tools:**

-   **Expose only the workflows you want as MCP-callable tools.**

-   **Keep MCP authentication and workflow exposure tightly
    controlled.**

### Option 4: Embed the editor UI (usually not recommended unless you're doing "n8n Embed")

**n8n has an official "Embed" area in docs
(prereqs/deployment/config/white-label).\
If you try to iframe the editor without the proper embed approach, you
end up fighting security headers/CSP and weakening your security
posture.**

**If you *must* frame something, n8n supports setting CSP directives
(like frame-ancestors) via N8N_CONTENT_SECURITY_POLICY, but you should
still treat UI embedding as a higher-risk route than webhook/API
integration.**

## **Mode A for n8n: editor private + webhooks private (VPN/internal only)**

**This model assumes:**

-   **No public access to the n8n editor UI *or* webhook endpoints.**

-   **Everything is reachable only over your VPN / internal network
    (WireGuard/Tailscale/LAN).**

-   **You still want strong hardening: node allow-lists/deny-lists,
    locked-down file/env access, isolated runners, minimal exposed
    ports.**

## 1) Security-hard baseline environment variable set (Mode A)

### A. Network exposure + correct URLs (private-only)

**Use these so n8n generates the right internal URLs in the UI and for
webhooks:**

-   **N8N_HOST=\<your-internal-dns-name\> (example:
    n8n.vpn.yourdomain)**

-   **N8N_PROTOCOL=https (if TLS terminates at your reverse proxy)**

-   **N8N_PORT=5678**

-   **WEBHOOK_URL=https://\<your-internal-dns-name\>/ (required when
    behind a reverse proxy so webhook URLs are correct)**

-   **N8N_PROXY_HOPS=1 (typical when you have exactly one reverse proxy
    in front)**

-   **N8N_LISTEN_ADDRESS=0.0.0.0 inside Docker (so your reverse-proxy
    container can reach it), BUT do not publish 5678 to the host; keep
    it on an internal docker network only. The variable controls what IP
    n8n listens on.**

> **Why 0.0.0.0 in Docker? If you set 127.0.0.1 inside the container,
> *other containers* (like your proxy) typically can't reach it.
> Security comes from not publishing ports + network scoping, not from
> 127.0.0.1 in-container.**

### B. Disable surfaces you don't need

-   **Disable the public API:**

    -   **N8N_PUBLIC_API_DISABLED=true**

    -   **N8N_PUBLIC_API_SWAGGERUI_DISABLED=true**

### C. Lock down env + filesystem access inside workflows

-   **N8N_BLOCK_ENV_ACCESS_IN_NODE=true (prevents access to env vars
    from expressions and the Code node)**

-   **N8N_BLOCK_FILE_ACCESS_TO_N8N_FILES=true (blocks access to .n8n +
    user-defined config files)**

-   **N8N_RESTRICT_FILE_ACCESS_TO=/data/n8n-files (only allow file
    access within a specific directory; you choose the path)**

**Baseline recommendation: mount exactly one "safe" directory for
workflow file ops (if you need it), and point
N8N_RESTRICT_FILE_ACCESS_TO there. Everything else stays blocked.**

### D. Node allow-lists / deny-lists (block the dangerous ones)

**For a private automation stack, I still recommend blocking "escape
hatch" nodes unless you *explicitly* need them:**

-   **NODES_EXCLUDE=\'\[\"n8n-nodes-base.executeCommand\",\"n8n-nodes-base.ssh\",\"n8n-nodes-base.readWriteFile\"\]\'**

**That removes the ability to run arbitrary shell commands, SSH, and
broad disk read/write via nodes.**

### E. Keep Code node imports locked down (default-secure)

**By default, the Code node restricts importing modules. Only loosen
this if you have a controlled reason.**

**So for a hard baseline: do not set:**

-   **NODE_FUNCTION_ALLOW_BUILTIN**

-   **NODE_FUNCTION_ALLOW_EXTERNAL**

**Leaving them unset preserves the restrictive default behavior.**

### F. Opt out of outbound "phone-home" features (optional but common in hardened installs)

-   **N8N_DIAGNOSTICS_ENABLED=false**

-   **N8N_VERSION_NOTIFICATIONS_ENABLED=false**

-   **N8N_TEMPLATES_ENABLED=false**

### G. Editor roles / account control (tight invitations)

**If you use multi-user (recommended), lock registrations down:**

-   **N8N_INVITE_LINKS_EMAIL_ONLY=true**

**This is a practical "don't let random accounts appear" hardening
lever.**

## 2) Task runners: isolation baseline (Mode A)

**Your goal: keep the main n8n process (editor/orchestrator) light and
protected, and push execution into separate runner process(es) with
strict network + filesystem boundaries.**

### A. Core runner/broker variables

**From the task runners env set (the "broker" is what runners connect
to):**

-   **N8N_RUNNERS_BROKER_PORT=5679**

-   **N8N_RUNNERS_BROKER_LISTEN_ADDRESS=127.0.0.1 if runners are on the
    same host (systemd)\
    or 0.0.0.0 if runners are separate containers on a private docker
    network (so they can reach the broker).**

**Also enable and harden the runner approach (n8n recommends hardening
runners; this is where you separate execution from the main process):**

## 3) Runner isolation layout (reference architecture)

**Here's the isolation topology you want for Mode A:**

**(VPN / Internal Network only)**

**\|**

**\[Reverse Proxy\]**

**(binds ONLY to VPN interface)**

**\|**

**┌──────────────────────────┐**

**│ private docker network │**

**│ (no public port publish) │**

**└──────────────────────────┘**

**\| \|**

**\[n8n main\] \[task runner(s)\]**

**(UI + orchestration) (execution sandbox)**

**\|**

**\[DB (Postgres)\]**

**\[Redis if used\]**

**Hard rules in this layout**

-   **Only the reverse proxy binds to the host network (and only on the
    VPN interface).**

-   **Do not publish n8n :5678 to the host.**

-   **Runners should:**

    -   **have no DB credentials**

    -   **have minimal/no volume mounts**

    -   **be limited to only the broker connection they require\
        (That's the whole point of runner hardening.)**

### **n8n "venv-style" setup (portable folder) + security-hard baseline + AI-agent patterns + dashboard integration**

**First: n8n is a Node app, so Python venv doesn't apply literally.\
But you *can* get the same outcome you want: a single self-contained
folder that holds *all config, secrets, and persistent data* and can be
started either by Docker Compose or by systemd (as the supervisor).**

## 1) How n8n actually executes "code" safely (why external runners matter)

**n8n has a Code node that can execute user-provided JavaScript and
Python. To keep that safe in production, n8n recommends external task
runners ("sidecar" container) so the code execution is isolated from the
main app.**

**In external mode:**

-   **n8n (main container) runs the task broker**

-   **a n8nio/runners sidecar connects over WebSocket and runs the user
    code**

-   **they share a secret token (N8N_RUNNERS_AUTH_TOKEN)**

**Core env you'll use:**

-   **N8N_RUNNERS_ENABLED=true**

-   **N8N_RUNNERS_MODE=external**

-   **N8N_RUNNERS_BROKER_LISTEN_ADDRESS=0.0.0.0 (needed for Compose)**

-   **N8N_RUNNERS_AUTH_TOKEN=\<random secret\>**

-   **runners sidecar:
    N8N_RUNNERS_TASK_BROKER_URI=http://n8n-main:5679**

## 2) Security-hard baseline knobs (the ones that matter most)

**These are the "baseline" controls that directly reduce blast-radius:**

### A) Block secrets + file access from workflows

**From Security environment variables:**

-   **N8N_BLOCK_ENV_ACCESS_IN_NODE=true\
    Blocks reading env vars in expressions + Code node (prevents
    credential/secret exfil).**

-   **N8N_BLOCK_FILE_ACCESS_TO_N8N_FILES=true\
    Blocks access to files in .n8n and config files.**

-   **N8N_RESTRICT_FILE_ACCESS_TO=/files\
    If you must allow file access, restrict it to a single mounted
    directory.**

-   **N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS=true\
    Tries to enforce 0600 on settings.**

### B) Block "dangerous" nodes + restrict module imports

**From Nodes environment variables:**

-   **NODES_EXCLUDE supports blocking risky nodes (defaults already
    include executeCommand and localFileTrigger).**

-   **NODE_FUNCTION_ALLOW_BUILTIN / NODE_FUNCTION_ALLOW_EXTERNAL are
    allow-lists for imports in the Code node (default is disabled).**

### C) User roles / editor access

**n8n has distinct account types and access patterns; you should keep
only 1 Owner and treat everyone else as least-privilege.**

## 3) "AI-agent patterns" in n8n (safe way to build them)

**n8n can run "agent-like" flows using chat/AI triggers and tool-like
nodes (you'll see core nodes like Chat Trigger, MCP Client, MCP Server
Trigger, HTTP Request, Code, etc.).**

**Here are the safe patterns that map cleanly to your automation
dashboard:**

### Pattern 1 --- Tool-gated HTTP (recommended default)

**Goal: AI decides *what to do*, but your workflow enforces *what it's
allowed to do*.**

**Flow sketch:**

1.  **Chat Trigger / Webhook Trigger**

2.  **"Policy/Guard" step (Set/If) that enforces:**

    -   **allowed domains**

    -   **allowed HTTP methods**

    -   **payload size limits**

3.  **HTTP Request node(s) only to allow-listed targets**

4.  **Respond node returns result**

**Why it's safe: you're not letting the Code node reach arbitrary
network/file/system.**

### Pattern 2 --- Guarded Code node (only when necessary)

**If you truly need Code:**

-   **Keep external runners on (so code runs in sidecar isolation).**

-   **Enable N8N_BLOCK_ENV_ACCESS_IN_NODE=true so code can't read server
    env secrets.**

-   **Use NODE_FUNCTION_ALLOW\_\* allow-lists instead of "anything
    goes".**

-   **Keep file access locked down with
    N8N_RESTRICT_FILE_ACCESS_TO=/files.**

### Pattern 3 --- Human-in-the-loop (production-grade)

**Any high-risk action (payment change, remote command, device
control):**

-   **route to an "Approve" step (email/slack/manual confirm in your
    dashboard)**

-   **only then continue execution**

## 4) How to "build this inside your own dashboard/program" (best architecture)

### Best practice: **Your Rust backend is the only thing your UI talks to**

-   **UI → your Actix Web API**

-   **API → triggers n8n via private webhooks (or internal API, if you
    choose)**

-   **n8n → does orchestration, calls services, writes results back
    (webhook callback or DB)**

**Why this is ideal:**

-   **your UI never gets n8n admin power**

-   **you can enforce auth/roles/audit logging in your Rust layer**

-   **you can swap n8n later without rewriting the UI contracts**

### If you ever want "embedded n8n editor" in your product

**n8n has an "Embed" section in docs (meant for deeply integrating
workflow editing), but treat that as high-risk because it implies giving
users workflow-edit privileges (including code execution).**

## 5) Portable "venv-style" folder layout (Docker + systemd supervisor)

**Create one folder, everything lives under it:**

**n8n_stack/**

**compose/**

**compose.yaml**

**.env**

**data/**

**n8n/ (credentials/workflows state)**

**postgres/ (db)**

**files/ (optional file access sandbox)**

### compose.yaml (production-safe baseline: Postgres + external runners)

**This uses the rule from n8n docs: runners image version must match n8n
image version.**

**services:**

**postgres:**

**image: postgres:16-alpine**

**environment:**

**POSTGRES_USER: n8n**

**POSTGRES_PASSWORD: \${POSTGRES_PASSWORD}**

**POSTGRES_DB: n8n**

**volumes:**

**- ../data/postgres:/var/lib/postgresql/data**

**restart: unless-stopped**

**n8n:**

**image: docker.n8n.io/n8nio/n8n:\${N8N_VERSION}**

**container_name: n8n-main**

**depends_on:**

**- postgres**

**ports:**

**- \"127.0.0.1:5678:5678\"**

**environment:**

**\# \-\-- DB \-\--**

**DB_TYPE: postgresdb**

**DB_POSTGRESDB_HOST: postgres**

**DB_POSTGRESDB_PORT: 5432**

**DB_POSTGRESDB_DATABASE: n8n**

**DB_POSTGRESDB_USER: n8n**

**DB_POSTGRESDB_PASSWORD: \${POSTGRES_PASSWORD}**

**\# \-\-- Core \-\--**

**N8N_ENCRYPTION_KEY: \${N8N_ENCRYPTION_KEY}**

**\# \-\-- Security hardening \-\--**

**N8N_BLOCK_ENV_ACCESS_IN_NODE: \"true\"**

**N8N_BLOCK_FILE_ACCESS_TO_N8N_FILES: \"true\"**

**N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS: \"true\"**

**N8N_RESTRICT_FILE_ACCESS_TO: \"/files\"**

**N8N_SAMESITE_COOKIE: \"strict\"**

**\# \-\-- Block risky nodes \-\--**

**NODES_EXCLUDE:
\"\[\\\"n8n-nodes-base.executeCommand\\\",\\\"n8n-nodes-base.localFileTrigger\\\",\\\"n8n-nodes-base.readWriteFile\\\",\\\"n8n-nodes-base.ssh\\\"\]\"**

**\# \-\-- External task runners \-\--**

**N8N_RUNNERS_ENABLED: \"true\"**

**N8N_RUNNERS_MODE: \"external\"**

**N8N_RUNNERS_BROKER_LISTEN_ADDRESS: \"0.0.0.0\"**

**N8N_RUNNERS_AUTH_TOKEN: \${N8N_RUNNERS_AUTH_TOKEN}**

**\# Strongly recommended for production per task runner doc note**

**OFFLOAD_MANUAL_EXECUTIONS_TO_WORKERS: \"true\"**

**volumes:**

**- ../data/n8n:/home/node/.n8n**

**- ../data/files:/files**

**restart: unless-stopped**

**task-runners:**

**image: docker.n8n.io/n8nio/runners:\${N8N_VERSION}**

**container_name: n8n-runners**

**depends_on:**

**- n8n**

**environment:**

**N8N_RUNNERS_TASK_BROKER_URI: \"http://n8n-main:5679\"**

**N8N_RUNNERS_AUTH_TOKEN: \${N8N_RUNNERS_AUTH_TOKEN}**

**restart: unless-stopped**

**What each hardening knob is doing is directly grounded in n8n docs:
external runners , security env vars , node blocking/module allow-lists
.**

### .env template (kept inside this folder)

**\# pin versions so n8n and runners match**

**N8N_VERSION=2.4.7**

**\# secrets**

**POSTGRES_PASSWORD=REPLACE_ME**

**N8N_ENCRYPTION_KEY=REPLACE_ME**

**N8N_RUNNERS_AUTH_TOKEN=REPLACE_ME**

**(If you want, I'll give you the exact one-liner commands to generate
each secret.)**

# Step 1 (run this one command, then reply "confirmed")

**mkdir -p \~/n8n_stack/{compose,data/{n8n,postgres,files}} && cd
\~/n8n_stack/compose**

## **Step 2 --- Generate secrets + write compose/.env (pins n8n stable 2.4.7)**

**Paste/run this single command:**

**cd \~/n8n_stack/compose && umask 077 && python3 - \<\<\'PY\' \> .env**

**import secrets**

**print(\"N8N_VERSION=2.4.7\")**

**print(\"POSTGRES_PASSWORD=\" + secrets.token_urlsafe(24))**

**print(\"N8N_ENCRYPTION_KEY=\" + secrets.token_hex(32))**

**print(\"N8N_RUNNERS_AUTH_TOKEN=\" + secrets.token_hex(32))**

**PY**

**This pins to current stable and creates the .env with private
permissions (umask 077**

**finalization pack" for your n8n setup that stays contained in one
folder, can run via Docker Compose, and can optionally be controlled by
systemd (while still keeping everything inside the folder). It also
includes the security-hard baseline, AI-agent patterns, and how to wire
n8n into your own Rust dashboard/app.**

## 0) Target folder layout (portable / "venv-like")

**Inside your chosen folder (example: \~/n8n_stack/):**

**n8n_stack/**

**.env**

**compose.yaml**

**data/**

**postgres/**

**n8n/**

**n8n_files/**

**systemd/**

**n8n-compose.service**

**venv/**

**(optional helper scripts)**

**Why this works: all persistence is under data/ and all secrets live in
.env, so you can move/backup the whole folder as one unit.**

## 1) Compose file (secure single-node + external task runners)

**This uses Postgres + n8n + n8n task runners (external mode). External
mode is the recommended production approach because it isolates
user-provided Code node execution from the main n8n process.**

**Create compose.yaml:**

**services:**

**postgres:**

**image: postgres:16**

**container_name: n8n-postgres**

**restart: unless-stopped**

**environment:**

**POSTGRES_DB: \${POSTGRES_DB}**

**POSTGRES_USER: \${POSTGRES_USER}**

**POSTGRES_PASSWORD: \${POSTGRES_PASSWORD}**

**volumes:**

**- ./data/postgres:/var/lib/postgresql/data**

**healthcheck:**

**test: \[\"CMD-SHELL\", \"pg_isready -U \${POSTGRES_USER} -d
\${POSTGRES_DB}\"\]**

**interval: 10s**

**timeout: 5s**

**retries: 10**

**n8n:**

**image: n8nio/n8n:\${N8N_VERSION}**

**container_name: n8n-main**

**restart: unless-stopped**

**depends_on:**

**postgres:**

**condition: service_healthy**

**\# NETWORK EXPOSURE (private-by-default):**

**\# Bind ONLY to localhost. Put a reverse proxy in front if/when you
want VPN-only HTTPS.**

**ports:**

**- \"127.0.0.1:5678:5678\"**

**environment:**

**\# Core**

**DB_TYPE: postgresdb**

**DB_POSTGRESDB_HOST: postgres**

**DB_POSTGRESDB_PORT: 5432**

**DB_POSTGRESDB_DATABASE: \${POSTGRES_DB}**

**DB_POSTGRESDB_USER: \${POSTGRES_USER}**

**DB_POSTGRESDB_PASSWORD: \${POSTGRES_PASSWORD}**

**N8N_ENCRYPTION_KEY: \${N8N_ENCRYPTION_KEY}**

**\# Security-hard baseline (Code node / filesystem)**

**N8N_BLOCK_ENV_ACCESS_IN_NODE: \"true\"**

**N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS: \"true\"**

**N8N_RESTRICT_FILE_ACCESS_TO: \"/home/node/.n8n-files\"**

**\# Block dangerous nodes (add/remove as you decide)**

**\# (Docs example shows ExecuteCommand + Read/Write Files)**

**NODES_EXCLUDE:
\"\[\\\"n8n-nodes-base.executeCommand\\\",\\\"n8n-nodes-base.readWriteFile\\\",\\\"n8n-nodes-base.localFileTrigger\\\"\]\"**

**\# Task runners (external mode)**

**N8N_RUNNERS_ENABLED: \"true\"**

**N8N_RUNNERS_MODE: \"external\"**

**N8N_RUNNERS_BROKER_LISTEN_ADDRESS: \"0.0.0.0\"**

**N8N_RUNNERS_AUTH_TOKEN: \${N8N_RUNNERS_AUTH_TOKEN}**

**\# Optional (recommended if you later add reverse proxy):**

**\# WEBHOOK_URL: \${WEBHOOK_URL}**

**\# N8N_PROXY_HOPS: \"1\"**

**volumes:**

**- ./data/n8n:/home/node/.n8n**

**- ./data/n8n_files:/home/node/.n8n-files**

**task-runners:**

**image: n8nio/runners:\${N8N_VERSION}**

**container_name: n8n-runners**

**restart: unless-stopped**

**depends_on:**

**- n8n**

**environment:**

**N8N_RUNNERS_TASK_BROKER_URI: \"http://n8n-main:5679\"**

**N8N_RUNNERS_AUTH_TOKEN: \${N8N_RUNNERS_AUTH_TOKEN}**

**\# N8N_RUNNERS_AUTO_SHUTDOWN_TIMEOUT: \"15\" \# default behavior is
fine**

**Key points this enforces from n8n docs:**

-   **External runners + matching image versions (n8nio/runners must
    match n8nio/n8n).**

-   **Broker listen address set to 0.0.0.0 for compose networking.**

-   **Block env access in Code node + restrict file access + settings
    file perms for baseline hardening.**

-   **Block nodes via NODES_EXCLUDE.**

## 2) .env (what you must have)

**Your .env should contain at least:**

**\# Version: keep stable unless you intentionally move**

**\# (n8n stable release notes show 2.4.7 as stable; 2.6.2 marked
beta)**

**N8N_VERSION=2.4.7**

**POSTGRES_DB=n8n**

**POSTGRES_USER=n8n**

**POSTGRES_PASSWORD=CHANGE_ME_STRONG**

**\# Required for credentials-at-rest encryption**

**N8N_ENCRYPTION_KEY=CHANGE_ME_64CHARS_RANDOM**

**\# Shared secret between n8n and task runners**

**N8N_RUNNERS_AUTH_TOKEN=CHANGE_ME_LONG_RANDOM**

**\# Optional if/when you add reverse proxy:**

**\# WEBHOOK_URL=https://n8n.yourdomain.example/**

**Stable vs beta note (so you don't get surprised): n8n release notes
list 2.4.7 as stable and 2.6.2 as beta.**

## 3) Bring it up + verify (no guessing)

**From inside the folder:**

### 3.1 Create persistence dirs

**mkdir -p data/postgres data/n8n data/n8n_files**

### 3.2 Start

**docker compose \--env-file .env up -d**

### 3.3 Verify containers

**docker compose ps**

**You want to see postgres, n8n-main, and n8n-runners Up.**

### 3.4 Verify runners actually connected

**docker logs \--tail=200 n8n-main**

**docker logs \--tail=200 n8n-runners**

**If you later use the Code node heavily, this is the architecture n8n
describes: broker in n8n, runner connects by websocket, requester
submits tasks.**

## 4) Reverse proxy and webhook correctness (only if you expose via VPN/HTTPS)

**If you put n8n behind a reverse proxy, you must set WEBHOOK_URL (and
usually N8N_PROXY_HOPS=1) so URLs shown in the editor and registered
with external services are correct.**

**Minimum settings (uncomment in compose + add in .env):**

**WEBHOOK_URL=https://n8n.your-vpn-domain.example/**

**And set:**

**N8N_PROXY_HOPS: \"1\"**

**Also ensure your proxy forwards these headers on the last hop:
X-Forwarded-For, X-Forwarded-Host, X-Forwarded-Proto.**

**VPN-only exposure pattern: keep ports: \"127.0.0.1:5678:5678\" and run
the reverse proxy bound to your VPN interface/IP only.**

## 5) "Security-hard baseline config" checklist

### 5.1 Runners hardening

-   **Use external runners (recommended for production isolation).**

-   **Keep n8nio/runners:\${N8N_VERSION} exactly matching
    n8nio/n8n:\${N8N_VERSION}.**

### 5.2 Code node / secrets / file access

-   **N8N_BLOCK_ENV_ACCESS_IN_NODE=true blocks env var access from
    expressions/Code node.**

-   **N8N_RESTRICT_FILE_ACCESS_TO=\... limits which directories
    workflows can read/write.**

-   **N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS=true attempts to lock
    settings permissions.**

### 5.3 Node allow/deny lists

-   **Use NODES_EXCLUDE to remove nodes you don't want available
    (example shown in docs).**

### 5.4 Editor roles (what's actually available)

**n8n has account types (owner/admin/member) and RBAC role types
(Admin/Editor/Viewer inside projects), but RBAC project roles are
Enterprise-gated per docs.\
Baseline if you're not on Enterprise: keep it single-owner, don't invite
users unless needed.**

### 5.5 Network exposure

-   **Keep n8n bound to localhost by default.**

-   **Expose via reverse proxy on VPN only (or with strict firewall
    rules).**

## 6) AI-agent patterns inside n8n (the "how it works" pieces)

**These are the concrete building blocks n8n documents:**

### 6.1 Chat-based agent entrypoint

-   **Chat Trigger starts a workflow from a chat session; it can return
    the last node output or use explicit response nodes.**

-   **Pair it with AI Agent (Tools Agent) and connect tool nodes.**

### 6.2 Guard input/output (safe agent pattern)

-   **Use Guardrails to validate user input before passing it to a
    model, and/or validate model output before tool execution.**

-   **Use Human review gating for tools that can cause side effects
    (approve/deny).**

### 6.3 Tooling patterns (safe HTTP + controlled actions)

-   **Use HTTP Request as a normal node, or attach it as an agent
    tool.**

-   **For agent tool use, prefer allow-listed destinations (your own
    API, known vendors), and avoid "freeform URL" from the model.**

### 6.4 Multi-agent orchestration (agent calls agent)

-   **The AI Agent Tool lets a root agent call other agents as tools
    (clean separation by responsibility).**

### 6.5 MCP interoperability (n8n as tools for external agents)

-   **MCP Server Trigger exposes n8n "tools" at a URL; MCP clients can
    list tools and call them.**

-   **n8n also supports an MCP Client Tool node for the opposite
    direction.**

## 7) How to build this into your own Rust dashboard/app

**You have 3 clean integration options:**

### Option A --- Your dashboard triggers workflows (recommended)

**Your Rust backend calls n8n webhooks:**

-   **Create a workflow with Webhook Trigger (or Chat Trigger for chat
    UX).**

-   **Your Rust app POSTs data to the webhook.**

-   **n8n runs automations and calls back to your Rust API if needed.**

**If you're behind a reverse proxy, set WEBHOOK_URL so
links/registrations are correct.**

**Rust example (reqwest)**

**let client = reqwest::Client::new();**

**let resp = client**

**.post(\"https://n8n.yourdomain.example/webhook/your-hook-id\")**

**.json(&serde_json::json!({**

**\"machine_id\": \"W5250S-03\",**

**\"event\": \"cycle_complete\",**

**\"timestamp\": 1738195200**

**}))**

**.send()**

**.await?;**

### Option B --- n8n calls your Rust API (event-driven)

**Use n8n nodes (HTTP Request) to hit your Actix endpoints for:**

-   **"create work order"**

-   **"raise alert"**

-   **"update machine status"**

**HTTP Request node is explicitly meant to call REST APIs and can be
used as an agent tool too.**

### Option C --- MCP bridge (agents talk to your dashboard via n8n tools)

**If you want "agentic operations" where an external agent calls your
operational tools:**

-   **Expose tools via MCP Server Trigger in n8n (each tool = a
    workflow/tool node).**

-   **Your Rust dashboard (or your own agent stack) acts as an MCP
    client and calls those tools.**

## 8) Optional: systemd control (still folder-contained)

**Create systemd/n8n-compose.service:**

**\[Unit\]**

**Description=n8n (docker compose) - folder-contained**

**After=docker.service**

**Requires=docker.service**

**\[Service\]**

**Type=oneshot**

**RemainAfterExit=yes**

**WorkingDirectory=/ABS/PATH/TO/n8n_stack**

**ExecStart=/usr/bin/docker compose \--env-file .env up -d**

**ExecStop=/usr/bin/docker compose \--env-file .env down**

**TimeoutStartSec=0**

**\[Install\]**

**WantedBy=multi-user.target**

**Enable it by symlinking into systemd (no files outside your folder
except the symlink):**

**sudo ln -sf /ABS/PATH/TO/n8n_stack/systemd/n8n-compose.service
/etc/systemd/system/n8n-compose.service**

**sudo systemctl daemon-reload**

**sudo systemctl enable \--now n8n-compose**

## 9) "Definition of done" (finalize checklist)

**You're "done" when all are true:**

1.  **docker compose ps shows postgres, n8n-main, n8n-runners up**

2.  **n8n UI loads at http://127.0.0.1:5678**

3.  **Code node executions don't error and runner logs show activity
    (external mode working)**

4.  **You have baseline hardening enabled:**

    -   **env access blocked**

    -   **file access restricted**

    -   **dangerous nodes excluded**

5.  **If using reverse proxy, webhook URLs display correctly
    (WEBHOOK_URL + proxy hops)**

**Below is a production-ready "dashboard ↔ n8n contract" you can
implement exactly as-is. It's built around:**

-   **Webhook Trigger endpoints on n8n (as your "automation gateway")**

-   **AI Agent (Tools Agent) for agentic decisions + tool calling**

-   **Guardrails to screen input/output text before anything risky
    happens**

-   **Human review to gate "dangerous" tools (approve/deny)**

-   **\$fromAI() to let the model fill *only* specific tool parameters
    (not URLs)**

-   **Safe HTTP allow-list pattern using fixed-host HTTP Request tools**

# 1) Trust boundaries and roles

### Components

-   **Dashboard UI → talks only to your Rust API (Actix).**

-   **Rust API → (a) triggers n8n webhooks, (b) receives n8n
    callbacks, (c) hosts the "tool gateway" endpoints that n8n is
    allowed to call.**

-   **n8n → orchestrates workflows and (optionally) runs AI Agent steps
    and tool calls.**

### Hard rule (keeps it safe)

**The AI agent is never allowed to choose an arbitrary URL.\
It can only:**

-   **choose among *pre-wired tools* (each tool has a fixed host + fixed
    method), and**

-   **fill limited parameters via \$fromAI() (e.g., machine_id, date
    range, action type).**

# 2) Auth strategy (production)

**You have 3 built-in webhook auth methods on the Webhook node:**

-   **Header auth**

-   **JWT auth**

-   **Basic auth**

-   **plus IP whitelist and Raw Body options**

### Recommended: JWT auth on inbound dashboard → n8n

**Set the Webhook Trigger's Authentication = JWT auth. The Webhook node
supports JWT auth directly.\
JWT credentials support either HMAC passphrase or PEM keys.**

**Why JWT here: secrets live in credentials, and you can rotate keys
cleanly without exposing them in workflows.**

**JWT requirements (contract)**

-   **Header: Authorization: Bearer \<jwt\>**

-   **Claims:**

    -   **iss: laundrytechwash-dashboard**

    -   **aud: n8n-automation**

    -   **sub: service id (e.g. dashboard-api)**

    -   **iat, exp (short-lived; e.g., 60--180s)**

    -   **jti (unique id for replay resistance)**

> **Note: Some JWT claim enforcement may depend on how you
> configure/validate; if you need strict claim checks (iss/aud/exp),
> explicitly validate them in-workflow or in your Rust gateway before
> forwarding. The Webhook credentials docs describe JWT usage via JWT
> credentials.**

### Recommended: Header auth on inbound n8n → dashboard callbacks

**For n8n → Rust API callbacks, simplest is Header auth with a token:**

-   **Header: X-LTW-Automation-Token: \<token\>**

-   **Your Rust API validates token + rate limits.**

**Webhook node supports header auth too if you ever need callbacks into
n8n.**

# 3) Endpoint contract (exact)

## 3.1 Dashboard → n8n: Execute automation job

**POST /webhook/ltw/v1/execute**

-   **Webhook Trigger node path: /ltw/v1/execute**

-   **Authentication: JWT auth**

-   **Respond mode: Using "Respond to Webhook" so you can always return
    a structured ACK immediately**

### Request JSON Schema (Draft 2020-12)

**{**

**\"\$schema\": \"https://json-schema.org/draft/2020-12/schema\",**

**\"\$id\":
\"https://laundrytechwash.com/schemas/ltw-n8n-execute.v1.json\",**

**\"type\": \"object\",**

**\"required\": \[\"meta\", \"job\", \"data\"\],**

**\"properties\": {**

**\"meta\": {**

**\"type\": \"object\",**

**\"required\": \[\"version\", \"request_id\", \"idempotency_key\",
\"sent_at\", \"tenant_id\", \"actor\"\],**

**\"properties\": {**

**\"version\": { \"type\": \"string\", \"const\": \"1.0\" },**

**\"request_id\": { \"type\": \"string\", \"format\": \"uuid\" },**

**\"idempotency_key\": { \"type\": \"string\", \"minLength\": 16,
\"maxLength\": 128 },**

**\"sent_at\": { \"type\": \"string\", \"format\": \"date-time\" },**

**\"tenant_id\": { \"type\": \"string\", \"minLength\": 1,
\"maxLength\": 64 },**

**\"trace_id\": { \"type\": \"string\", \"minLength\": 8, \"maxLength\":
128 },**

**\"actor\": {**

**\"type\": \"object\",**

**\"required\": \[\"type\", \"id\"\],**

**\"properties\": {**

**\"type\": { \"type\": \"string\", \"enum\": \[\"service\", \"user\"\]
},**

**\"id\": { \"type\": \"string\", \"minLength\": 1, \"maxLength\": 128
},**

**\"role\": { \"type\": \"string\", \"maxLength\": 64 }**

**},**

**\"additionalProperties\": false**

**}**

**},**

**\"additionalProperties\": false**

**},**

**\"job\": {**

**\"type\": \"object\",**

**\"required\": \[\"type\", \"workflow\", \"mode\"\],**

**\"properties\": {**

**\"type\": { \"type\": \"string\", \"enum\": \[\"automation.execute\"\]
},**

**\"workflow\": {**

**\"type\": \"string\",**

**\"description\": \"Stable workflow key, not an n8n internal id\",**

**\"minLength\": 3,**

**\"maxLength\": 128**

**},**

**\"mode\": { \"type\": \"string\", \"enum\": \[\"sync\", \"async\"\]
},**

**\"priority\": { \"type\": \"string\", \"enum\": \[\"low\", \"normal\",
\"high\"\], \"default\": \"normal\" },**

**\"timeout_ms\": { \"type\": \"integer\", \"minimum\": 1000,
\"maximum\": 900000, \"default\": 60000 }**

**},**

**\"additionalProperties\": false**

**},**

**\"data\": {**

**\"type\": \"object\",**

**\"description\": \"Workflow-specific payload\"**

**}**

**},**

**\"additionalProperties\": false**

**}**

### Example request

**{**

**\"meta\": {**

**\"version\": \"1.0\",**

**\"request_id\": \"9f7b3cfe-64cc-4c1a-8a72-9da1de6d6d7a\",**

**\"idempotency_key\": \"alerttriage-W5250S-03-1738195200\",**

**\"sent_at\": \"2026-01-30T23:10:00Z\",**

**\"tenant_id\": \"laundrytechwash\",**

**\"trace_id\": \"trace-8d2d7c3c\",**

**\"actor\": { \"type\": \"service\", \"id\": \"dashboard-api\" }**

**},**

**\"job\": {**

**\"type\": \"automation.execute\",**

**\"workflow\": \"alerts.triage.v1\",**

**\"mode\": \"async\",**

**\"priority\": \"high\",**

**\"timeout_ms\": 120000**

**},**

**\"data\": {**

**\"machine_id\": \"W5250S-03\",**

**\"fault_code\": \"E17\",**

**\"observed_at\": \"2026-01-30T23:09:22Z\"**

**}**

**}**

### ACK response (always immediate)

**Use Respond to Webhook node to return:**

-   **HTTP 202**

-   **JSON body:**

**{**

**\"ok\": true,**

**\"request_id\": \"9f7b3cfe-64cc-4c1a-8a72-9da1de6d6d7a\",**

**\"status\": \"accepted\"**

**}**

**Webhook respond modes are documented (Immediately / When Last Node
Finishes / Respond to Webhook).**

## 3.2 n8n → Dashboard: Job events callback

**POST /api/automation/v1/jobs/{request_id}/events**

**Header auth:**

-   **X-LTW-Automation-Token: \<token\>**

### Event schema

**{**

**\"\$schema\": \"https://json-schema.org/draft/2020-12/schema\",**

**\"\$id\":
\"https://laundrytechwash.com/schemas/ltw-n8n-job-event.v1.json\",**

**\"type\": \"object\",**

**\"required\": \[\"request_id\", \"event\", \"at\"\],**

**\"properties\": {**

**\"request_id\": { \"type\": \"string\", \"format\": \"uuid\" },**

**\"execution_id\": { \"type\": \"string\", \"description\": \"n8n
execution id (string)\" },**

**\"at\": { \"type\": \"string\", \"format\": \"date-time\" },**

**\"event\": {**

**\"type\": \"string\",**

**\"enum\": \[**

**\"accepted\",**

**\"started\",**

**\"tool_planned\",**

**\"approval_required\",**

**\"approved\",**

**\"denied\",**

**\"tool_executed\",**

**\"completed\",**

**\"failed\"**

**\]**

**},**

**\"severity\": { \"type\": \"string\", \"enum\": \[\"info\", \"warn\",
\"error\"\], \"default\": \"info\" },**

**\"summary\": { \"type\": \"string\", \"maxLength\": 5000 },**

**\"details\": { \"type\": \"object\" }**

**},**

**\"additionalProperties\": false**

**}**

### Example: approval request

**{**

**\"request_id\": \"9f7b3cfe-64cc-4c1a-8a72-9da1de6d6d7a\",**

**\"execution_id\": \"12345\",**

**\"at\": \"2026-01-30T23:10:05Z\",**

**\"event\": \"approval_required\",**

**\"severity\": \"warn\",**

**\"summary\": \"AI proposes: create work order + schedule
technician\",**

**\"details\": {**

**\"approval_id\": \"appr-7b9c2f\",**

**\"proposed_actions\": \[**

**{ \"tool\": \"ltw.create_work_order\", \"args\": { \"machine_id\":
\"W5250S-03\", \"reason\": \"E17 recurring\" } },**

**{ \"tool\": \"ltw.notify_tech\", \"args\": { \"team\":
\"maintenance\", \"priority\": \"high\" } }**

**\],**

**\"expires_at\": \"2026-01-30T23:20:05Z\"**

**}**

**}**

## 3.3 Dashboard → n8n: approval decision

**POST /webhook/ltw/v1/approve**

**Auth: JWT auth (same as execute)**

**Body:**

**{**

**\"meta\": {**

**\"version\": \"1.0\",**

**\"request_id\": \"9f7b3cfe-64cc-4c1a-8a72-9da1de6d6d7a\",**

**\"sent_at\": \"2026-01-30T23:12:00Z\",**

**\"tenant_id\": \"laundrytechwash\",**

**\"actor\": { \"type\": \"user\", \"id\": \"admin-001\", \"role\":
\"owner\" }**

**},**

**\"approval\": {**

**\"approval_id\": \"appr-7b9c2f\",**

**\"decision\": \"approved\",**

**\"comment\": \"Proceed. Add technician note: check inlet filter.\"**

**}**

**}**

# 4) Safe HTTP tool allow-list pattern (agent workflows)

**n8n's HTTP Request node can be used as a normal node or attached to an
AI Agent as a tool.\
Your goal is to never expose a "free URL" field to the model.**

## Pattern A (recommended): One tool per allowed host+purpose

**Create multiple HTTP Request tool nodes, each with:**

-   **fixed Base URL (your Rust API)**

-   **fixed Method**

-   **fixed Path**

-   **only JSON body fields use \$fromAI() for the model to fill
    values**

**Example tool nodes (all fixed to your Rust API host):**

-   **ltw.get_machine_context → POST /api/tools/v1/get_machine_context**

-   **ltw.create_work_order → POST /api/tools/v1/create_work_order**

-   **ltw.notify_tech → POST /api/tools/v1/notify_tech**

-   **ltw.lookup_parts → POST /api/tools/v1/lookup_parts**

**In the HTTP Request node body, you do:**

**{**

**\"machine_id\": \"{{ \$fromAI(\'machine_id\') }}\",**

**\"reason\": \"{{ \$fromAI(\'reason\') }}\"**

**}**

**\$fromAI() is specifically for tools connected to the AI Agent.**

### Your Rust "tool gateway" enforces the real allow-list

**Even if the AI tried to be clever, the only thing it can reach is your
tool gateway.\
Your gateway enforces:**

-   **allow-listed operation names**

-   **strict JSON schema validation**

-   **rate limits**

-   **audit logging**

-   **and it holds all vendor credentials (n8n never sees them)**

## Pattern B: "Tool router" sub-workflow (when you need many endpoints)

**If you have dozens of tools, keep the same safety property by routing
via a single internal "dispatcher" workflow:**

-   **AI outputs { tool_name, args }**

-   **You validate tool_name ∈ enum**

-   **Then you call a fixed internal endpoint or execute a mapped HTTP
    Request node.**

**(Still: tool_name never becomes a URL.)**

# 5) Guardrails + Human review in the agent flow (exact gating model)

## 5.1 Guardrails

**Use Guardrails node:**

-   **once on incoming user/dashboard text**

-   **once on model output before tool calls\
    It can block keywords and detect jailbreak attempts.**

## 5.2 Human review gating for risky tools

**In the AI Agent Tools panel you can add Human review and connect the
tools that require approval. n8n will pause and wait for approve/deny.**

**Recommended gating policy:**

-   **Always require approval:**

    -   **create/close work orders**

    -   **price changes / payments**

    -   **any outbound customer notification**

    -   **anything that triggers on-prem device commands**

-   **No approval required:**

    -   **read-only lookups**

    -   **analytics queries**

    -   **drafting a recommendation that does not execute**

# 6) Reference n8n-side workflow layout (what you actually build)

**You will typically have two workflows:**

## Workflow 1: ltw.execute_gateway.v1

**Nodes:**

1.  **Webhook Trigger /ltw/v1/execute with JWT auth, optional IP
    whitelist, optional Raw Body**

2.  **Validate meta/request_id/idempotency_key (IF nodes)**

3.  **Respond to Webhook immediately with 202 + request_id**

4.  **Post {event:\"accepted\"} to your Rust callback endpoint**

5.  **Execute the target workflow (switch on job.workflow)**

## Workflow 2: alerts.triage.v1 (agentic)

**Nodes:**

1.  **Build a short "context text" from data + machine state**

2.  **Guardrails on the context text**

3.  **AI Agent with connected tools (HTTP Request tools to your Rust
    API)**

4.  **Human review gates on risky tools**

5.  **Post progress events back to dashboard (tool_planned,
    approval_required, etc.)**

6.  **Post final completed / failed**

# 7) Minimal platform hardening you should keep enabled

-   **Block env access from expressions / Code node unless you truly
    need it**

-   **Block risky nodes globally with NODES_EXCLUDE (e.g.
    executeCommand, localFileTrigger)**

**This complements the allow-listed tool design (defense in depth).**

## Step 1 (implementation) --- create the 3 webhook endpoints in n8n

**Create three Webhook Trigger workflows with these paths + auth:**

-   **POST /ltw/v1/execute (JWT auth)**

-   **POST /ltw/v1/approve (JWT auth)**

-   **POST /ltw/v1/cancel (JWT or Header auth)**

**And set each to respond using Respond to Webhook for structured ACKs**

## **Personal-use "Dashboard ↔ n8n" Contract v1.0**

**No JWT. Auth is Header auth + optional IP allow-list, and the AI agent
can never pick arbitrary URLs---only pre-wired tools.**

### What this design assumes (personal use)

-   **Your n8n instance is not publicly exposed (bind to localhost or
    VPN-only).**

-   **The only caller is your Rust API (your dashboard UI talks to Rust,
    Rust talks to n8n).**

-   **You still keep idempotency, audit events, and human review gates
    for dangerous actions.**

# 1) Trust boundaries

### Components

-   **Dashboard UI → Rust API only**

-   **Rust API → n8n webhooks (automation gateway)**

-   **n8n → Rust API callbacks (job events + tool gateway)**

### Hard safety rule

**The AI agent can only:**

-   **choose from pre-wired tools, and**

-   **fill limited parameters via {{ \$fromAI(\'key\') }} (never
    URLs).**

# 2) Authentication strategy (No JWT)

## 2.1 Dashboard → n8n (Webhook Trigger auth)

**Use Webhook Trigger → Authentication = Header auth. Supported auth
methods include Basic auth, Header auth, JWT auth, None.**

**Header name/value (contract):**

-   **Header: X-LTW-Webhook-Token: \<LTW_WEBHOOK_TOKEN\>**

**Optional hardening (recommended even for personal use):**

-   **Webhook node option IP(s) Whitelist (restrict who can invoke the
    webhook).**

## 2.2 n8n → Dashboard (callbacks + tool gateway)

**Use a separate static token:**

-   **Header: X-LTW-Automation-Token: \<LTW_AUTOMATION_TOKEN\>**

**Your Rust API:**

-   **validates the token**

-   **rate-limits**

-   **logs every request**

> **Why this is enough for personal use: your UI never calls n8n
> directly, and your Rust API is the only client that holds the webhook
> token.**

# 3) Endpoints and payload schemas (exact)

## 3.1 Dashboard → n8n: Execute automation job

**POST /webhook/ltw/v1/execute**

-   **Webhook Trigger path: /ltw/v1/execute**

-   **Auth: Header auth**

-   **Respond mode: Using "Respond to Webhook" node (clean 202 ACK).**

### Request JSON Schema (Draft 2020-12)

**{**

**\"\$schema\": \"https://json-schema.org/draft/2020-12/schema\",**

**\"\$id\":
\"https://laundrytechwash.com/schemas/ltw-n8n-execute.v1.json\",**

**\"type\": \"object\",**

**\"required\": \[\"meta\", \"job\", \"data\"\],**

**\"properties\": {**

**\"meta\": {**

**\"type\": \"object\",**

**\"required\": \[\"version\", \"request_id\", \"idempotency_key\",
\"sent_at\", \"tenant_id\", \"actor\"\],**

**\"properties\": {**

**\"version\": { \"type\": \"string\", \"const\": \"1.0\" },**

**\"request_id\": { \"type\": \"string\", \"format\": \"uuid\" },**

**\"idempotency_key\": { \"type\": \"string\", \"minLength\": 16,
\"maxLength\": 128 },**

**\"sent_at\": { \"type\": \"string\", \"format\": \"date-time\" },**

**\"tenant_id\": { \"type\": \"string\", \"minLength\": 1,
\"maxLength\": 64 },**

**\"trace_id\": { \"type\": \"string\", \"minLength\": 8, \"maxLength\":
128 },**

**\"actor\": {**

**\"type\": \"object\",**

**\"required\": \[\"type\", \"id\"\],**

**\"properties\": {**

**\"type\": { \"type\": \"string\", \"enum\": \[\"service\", \"user\"\]
},**

**\"id\": { \"type\": \"string\", \"minLength\": 1, \"maxLength\": 128
},**

**\"role\": { \"type\": \"string\", \"maxLength\": 64 }**

**},**

**\"additionalProperties\": false**

**}**

**},**

**\"additionalProperties\": false**

**},**

**\"job\": {**

**\"type\": \"object\",**

**\"required\": \[\"type\", \"workflow\", \"mode\"\],**

**\"properties\": {**

**\"type\": { \"type\": \"string\", \"enum\": \[\"automation.execute\"\]
},**

**\"workflow\": { \"type\": \"string\", \"minLength\": 3, \"maxLength\":
128 },**

**\"mode\": { \"type\": \"string\", \"enum\": \[\"sync\", \"async\"\]
},**

**\"priority\": { \"type\": \"string\", \"enum\": \[\"low\", \"normal\",
\"high\"\], \"default\": \"normal\" },**

**\"timeout_ms\": { \"type\": \"integer\", \"minimum\": 1000,
\"maximum\": 900000, \"default\": 60000 }**

**},**

**\"additionalProperties\": false**

**},**

**\"data\": { \"type\": \"object\" }**

**},**

**\"additionalProperties\": false**

**}**

### ACK response (immediate)

**Return HTTP 202 via Respond to Webhook node.**

**{**

**\"ok\": true,**

**\"request_id\": \"9f7b3cfe-64cc-4c1a-8a72-9da1de6d6d7a\",**

**\"status\": \"accepted\"**

**}**

## 3.2 n8n → Dashboard: Job events callback

**POST /api/automation/v1/jobs/{request_id}/events\
Auth:**

-   **X-LTW-Automation-Token: \<LTW_AUTOMATION_TOKEN\>**

### Event JSON Schema

**{**

**\"\$schema\": \"https://json-schema.org/draft/2020-12/schema\",**

**\"\$id\":
\"https://laundrytechwash.com/schemas/ltw-n8n-job-event.v1.json\",**

**\"type\": \"object\",**

**\"required\": \[\"request_id\", \"event\", \"at\"\],**

**\"properties\": {**

**\"request_id\": { \"type\": \"string\", \"format\": \"uuid\" },**

**\"execution_id\": { \"type\": \"string\" },**

**\"at\": { \"type\": \"string\", \"format\": \"date-time\" },**

**\"event\": {**

**\"type\": \"string\",**

**\"enum\": \[**

**\"accepted\",**

**\"started\",**

**\"tool_planned\",**

**\"approval_required\",**

**\"approved\",**

**\"denied\",**

**\"tool_executed\",**

**\"completed\",**

**\"failed\"**

**\]**

**},**

**\"severity\": { \"type\": \"string\", \"enum\": \[\"info\", \"warn\",
\"error\"\], \"default\": \"info\" },**

**\"summary\": { \"type\": \"string\", \"maxLength\": 5000 },**

**\"details\": { \"type\": \"object\" }**

**},**

**\"additionalProperties\": false**

**}**

## 3.3 Dashboard → n8n: Approval decision

**POST /webhook/ltw/v1/approve\
Auth:**

-   **X-LTW-Webhook-Token: \<LTW_WEBHOOK_TOKEN\>**

**Body:**

**{**

**\"meta\": {**

**\"version\": \"1.0\",**

**\"request_id\": \"9f7b3cfe-64cc-4c1a-8a72-9da1de6d6d7a\",**

**\"sent_at\": \"2026-01-30T23:12:00Z\",**

**\"tenant_id\": \"laundrytechwash\",**

**\"actor\": { \"type\": \"user\", \"id\": \"admin-001\", \"role\":
\"owner\" }**

**},**

**\"approval\": {**

**\"approval_id\": \"appr-7b9c2f\",**

**\"decision\": \"approved\",**

**\"comment\": \"Proceed. Add technician note: check inlet filter.\"**

**}**

**}**

# 4) Safe HTTP tool allow-list pattern (AI Agent)

**The HTTP Request node can be attached to an AI Agent as a tool.\
Your goal is: no freeform URL field is ever influenced by the model.**

## Pattern A (recommended): One tool per allowed host + purpose

**Create multiple HTTP Request tools, each with:**

-   **fixed URL (your Rust API host + path)**

-   **fixed method**

-   **only body fields can be filled by the model via \$fromAI()**

**Example tools (all fixed to your Rust API host):**

-   **ltw.get_machine_context → POST /api/tools/v1/get_machine_context**

-   **ltw.create_work_order → POST /api/tools/v1/create_work_order
    (human review required)**

-   **ltw.notify_tech → POST /api/tools/v1/notify_tech (human review
    required)**

-   **ltw.lookup_parts → POST /api/tools/v1/lookup_parts**

**HTTP Request tool body example:**

**{**

**\"machine_id\": \"{{ \$fromAI(\'machine_id\') }}\",**

**\"reason\": \"{{ \$fromAI(\'reason\') }}\"**

**}**

### Rust "tool gateway" enforcement (the real allow-list)

**Your Rust API endpoints must enforce:**

-   **strict request JSON schema per tool**

-   **allow-listed operations only (no dynamic routing)**

-   **rate limits + audit logs**

-   **all vendor credentials stay in Rust (not in n8n)**

## Pattern B: Tool router (only if you have dozens of tools)

**Agent proposes { tool_name, args } → you validate tool_name ∈ enum →
you dispatch to a fixed internal mapping.\
Still: tool_name never becomes a URL.**

# 5) Guardrails + Human review gating model

## 5.1 Guardrails (input + output)

**Use Guardrails node:**

-   **before the AI Agent (check user/dashboard text)**

-   **after the AI Agent (check tool plan / generated text before
    actions)**

## 5.2 Human review (dangerous tools)

**Add Human review in the AI Agent Tools Panel and connect risky tools
to it. When gated, the workflow pauses and waits for approve/deny.**

**Recommended gating policy**

-   **Approval required: work orders, payments/pricing, outbound
    notifications, any on-prem device command**

-   **No approval: read-only queries, analytics lookups, drafting
    recommendations**

# 6) n8n workflow blueprints

## Workflow A: ltw.execute_gateway.v1

1.  **Webhook Trigger /ltw/v1/execute**

    -   **Auth: Header auth**

    -   **Optional: IP(s) Whitelist**

    -   **Respond: "Using Respond to Webhook"**

2.  **Validate request_id, idempotency_key, job.workflow**

3.  **Respond to Webhook → 202 { ok:true, request_id,
    status:\"accepted\" }**

4.  **HTTP Request → Rust callback: {event:\"accepted\"}**

5.  **Switch/dispatch by job.workflow (e.g., alerts.triage.v1)**

## Workflow B: alerts.triage.v1 (agentic)

1.  **Build context string (data + machine status from tool)**

2.  **Guardrails check**

3.  **AI Agent (Tools Agent) with fixed-host tools**

4.  **Human review gates on risky tools**

5.  **Post events to dashboard (tool_planned, approval_required, etc.)**

6.  **Post final completed / failed**

# 7) Minimal hardening you should keep on (even personal use)

-   **Keep Webhook auth = Header auth (not None).**

-   **Use IP(s) Whitelist if your calls come from a stable IP (VPS →
    n8n, or localhost only).**

-   **Keep the AI agent constrained to fixed-host tools (HTTP Request
    node supports tool usage).**

## Step 1 --- Pick your exact header names (one inbound, one outbound)

**Choose these exact headers (recommended defaults):**

-   **Dashboard → n8n: X-LTW-Webhook-Token**

-   **n8n → Dashboard: X-LTW-Automation-Token**

**Reply confirmed with "use defaults" or tell me your preferred header
names, and I'll give Step 2: the exact node-by-node settings for each
Webhook Trigger (execute/approve/cancel) and the exact HTTP Request tool
node configs (including \$fromAI() fields) wired into the AI Agent +
Guardrails + Human review.**

## **Production-ready contract (no JWT)**

### 0) Security note you shouldn't skip

**If your n8n is reachable from the internet, upgrade to a patched n8n
version and keep webhook/form endpoints locked down. There's an advisory
for a critical issue affecting certain versions prior to a fixed
release.\
(Your contract below still applies either way --- this is just "don't
get owned".)**

## 1) Trust boundaries and roles

**Dashboard UI → talks only to your Rust API (Actix).\
Rust API → triggers n8n webhooks, receives n8n callbacks, and exposes a
Tool Gateway (the only HTTP host n8n tools are allowed to call).\
n8n → orchestration, agent decisions, guardrails, approvals.**

**Hard rule (safety): the AI agent never chooses arbitrary URLs. It only
calls pre-wired tools (each tool is a fixed Method + fixed Host + fixed
Path), and can only fill limited JSON fields using \$fromAI(). (This is
exactly how n8n's "let AI specify parameters" + HITL tool review is
intended to work.)**

## 2) Auth strategy (no JWT)

### 2.1 Dashboard → n8n (inbound)

**Use Header Auth on the n8n Webhook trigger:**

**Header: X-LTW-Webhook-Token: \<secret\>\
n8n supports Header auth directly on the Webhook node.\
Credentials are managed via Webhook credentials.**

### 2.2 n8n → Dashboard (callbacks)

**Use your chosen callback token (you just specified it):**

**Header: X-LTW-Automation-Token: \<secret\>**

**This header is sent by n8n in HTTP Request nodes calling your Rust
API.**

## 3) Endpoint contract (exact)

### 3.1 Dashboard → n8n: execute an automation job

**POST /webhook/ltw/v1/execute**

-   **Webhook Trigger path: /ltw/v1/execute**

-   **Auth: Header auth (X-LTW-Webhook-Token)**

-   **Respond mode: Using "Respond to Webhook" node (so you can always
    ACK immediately)**

**Request body (v1)**

**{**

**\"meta\": {**

**\"version\": \"1.0\",**

**\"request_id\": \"uuid\",**

**\"idempotency_key\": \"string(16..128)\",**

**\"sent_at\": \"RFC3339 datetime\",**

**\"tenant_id\": \"string\",**

**\"trace_id\": \"string\",**

**\"actor\": { \"type\": \"service\|user\", \"id\": \"string\",
\"role\": \"string?\" }**

**},**

**\"job\": {**

**\"type\": \"automation.execute\",**

**\"workflow\": \"alerts.triage.v1\",**

**\"mode\": \"sync\|async\",**

**\"priority\": \"low\|normal\|high\",**

**\"timeout_ms\": 120000**

**},**

**\"data\": { }**

**}**

**ACK (immediate)**

-   **HTTP 202**

**{ \"ok\": true, \"request_id\": \"uuid\", \"status\": \"accepted\" }**

### 3.2 n8n → Dashboard: job events callback

**POST /api/automation/v1/jobs/{request_id}/events\
Auth header: X-LTW-Automation-Token**

**Event body (v1)**

**{**

**\"request_id\": \"uuid\",**

**\"execution_id\": \"string\",**

**\"at\": \"RFC3339 datetime\",**

**\"event\":
\"accepted\|started\|tool_planned\|approval_required\|approved\|denied\|tool_executed\|completed\|failed\",**

**\"severity\": \"info\|warn\|error\",**

**\"summary\": \"string\",**

**\"details\": {}**

**}**

### 3.3 Dashboard → n8n: approval decision

**POST /webhook/ltw/v1/approve\
Auth: X-LTW-Webhook-Token**

**{**

**\"meta\": {**

**\"version\": \"1.0\",**

**\"request_id\": \"uuid\",**

**\"sent_at\": \"RFC3339 datetime\",**

**\"tenant_id\": \"string\",**

**\"actor\": { \"type\": \"user\", \"id\": \"string\", \"role\":
\"string\" }**

**},**

**\"approval\": {**

**\"approval_id\": \"string\",**

**\"decision\": \"approved\|denied\",**

**\"comment\": \"string?\"**

**}**

**}**

## 4) Safe HTTP tool allow-list pattern (agent workflows)

### Pattern (recommended): **one tool node per allowed operation**

**You create multiple HTTP Request tool nodes, each pinned to:**

-   **Host = your Rust API tool gateway (fixed)**

-   **Method = fixed**

-   **Path = fixed**

-   **Body fields = only the allowed parameters filled with \$fromAI()**

**Example tool node: ltw.create_work_order**

-   **POST https://\<YOUR-RUST-API\>/api/tools/v1/create_work_order\
    Body:**

**{**

**\"machine_id\": \"{{ \$fromAI(\'machine_id\') }}\",**

**\"reason\": \"{{ \$fromAI(\'reason\') }}\",**

**\"priority\": \"{{ \$fromAI(\'priority\') }}\"**

**}**

### Tools you should start with (minimal safe set)

**Read-only (no approval)**

-   **ltw.get_machine_context → POST /api/tools/v1/get_machine_context**

-   **ltw.list_recent_faults → POST /api/tools/v1/list_recent_faults**

-   **ltw.lookup_parts → POST /api/tools/v1/lookup_parts**

**Write / risky (require Human Review)**

-   **ltw.create_work_order → POST /api/tools/v1/create_work_order**

-   **ltw.notify_tech → POST /api/tools/v1/notify_tech**

-   **ltw.set_machine_tag → POST /api/tools/v1/set_machine_tag**

-   **ltw.schedule_maintenance → POST
    /api/tools/v1/schedule_maintenance**

**Human review tool gating is a built-in feature: workflow pauses until
approved/denied, and the reviewer sees the exact tool + parameters.**

## 5) n8n pieces you will build (two workflows)

### Workflow A --- ltw.execute_gateway.v1

-   **Webhook Trigger /ltw/v1/execute (Header auth)**

-   **Basic validation (required fields)**

-   **Immediate Respond to Webhook (202)**

-   **Dispatch by job.workflow to a sub-workflow (Execute Sub-workflow)
    OR Switch → route**

-   **Send progress events to dashboard via HTTP Request with
    X-LTW-Automation-Token**

### Workflow B --- alerts.triage.v1 (agentic)

-   **Build context text**

-   **Guardrails on input and output**

-   **AI Agent (Tools Agent) with the fixed-host tools above**

-   **Human review gates on risky tools**

-   **Emit callbacks to dashboard**

**(You asked for one thing at a time --- so I'm not expanding Workflow B
wiring until you confirm Step 1 below.)**

# Implementation Step 1 (ONLY): create the 2 credentials + the /execute webhook

### Step 1A --- Create two credentials in n8n

1.  **Credentials → New**

2.  **Create Webhook credential named: LTW_INBOUND_WEBHOOK_TOKEN**

    -   **Type: Header Auth**

    -   **Header name: X-LTW-Webhook-Token**

    -   **Value: \<your secret\>**

3.  **Create Webhook credential named: LTW_OUTBOUND_AUTOMATION_TOKEN**

    -   **Type: Header Auth**

    -   **Header name: X-LTW-Automation-Token**

    -   **Value: \<your secret\>**

### Step 1B --- Create the Webhook trigger workflow

1.  **New workflow: ltw.execute_gateway.v1**

2.  **Add Webhook node:**

    -   **Method: POST**

    -   **Path: /ltw/v1/execute**

    -   **Authentication: Header auth**

    -   **Credential: LTW_INBOUND_WEBHOOK_TOKEN**

    -   **Respond: Using "Respond to Webhook" node**

## **Production-ready contract (no JWT)**

### 0) Security note you shouldn't skip

**If your n8n is reachable from the internet, upgrade to a patched n8n
version and keep webhook/form endpoints locked down. There's an advisory
for a critical issue affecting certain versions prior to a fixed
release.\
(Your contract below still applies either way --- this is just "don't
get owned".)**

## 1) Trust boundaries and roles

**Dashboard UI → talks only to your Rust API (Actix).\
Rust API → triggers n8n webhooks, receives n8n callbacks, and exposes a
Tool Gateway (the only HTTP host n8n tools are allowed to call).\
n8n → orchestration, agent decisions, guardrails, approvals.**

**Hard rule (safety): the AI agent never chooses arbitrary URLs. It only
calls pre-wired tools (each tool is a fixed Method + fixed Host + fixed
Path), and can only fill limited JSON fields using \$fromAI(). (This is
exactly how n8n's "let AI specify parameters" + HITL tool review is
intended to work.)**

## 2) Auth strategy (no JWT)

### 2.1 Dashboard → n8n (inbound)

**Use Header Auth on the n8n Webhook trigger:**

**Header: X-LTW-Webhook-Token: \<secret\>\
n8n supports Header auth directly on the Webhook node.\
Credentials are managed via Webhook credentials.**

### 2.2 n8n → Dashboard (callbacks)

**Use your chosen callback token (you just specified it):**

**Header: X-LTW-Automation-Token: \<secret\>**

**This header is sent by n8n in HTTP Request nodes calling your Rust
API.**

## 3) Endpoint contract (exact)

### 3.1 Dashboard → n8n: execute an automation job

**POST /webhook/ltw/v1/execute**

-   **Webhook Trigger path: /ltw/v1/execute**

-   **Auth: Header auth (X-LTW-Webhook-Token)**

-   **Respond mode: Using "Respond to Webhook" node (so you can always
    ACK immediately)**

**Request body (v1)**

**{**

**\"meta\": {**

**\"version\": \"1.0\",**

**\"request_id\": \"uuid\",**

**\"idempotency_key\": \"string(16..128)\",**

**\"sent_at\": \"RFC3339 datetime\",**

**\"tenant_id\": \"string\",**

**\"trace_id\": \"string\",**

**\"actor\": { \"type\": \"service\|user\", \"id\": \"string\",
\"role\": \"string?\" }**

**},**

**\"job\": {**

**\"type\": \"automation.execute\",**

**\"workflow\": \"alerts.triage.v1\",**

**\"mode\": \"sync\|async\",**

**\"priority\": \"low\|normal\|high\",**

**\"timeout_ms\": 120000**

**},**

**\"data\": { }**

**}**

**ACK (immediate)**

-   **HTTP 202**

**{ \"ok\": true, \"request_id\": \"uuid\", \"status\": \"accepted\" }**

### 3.2 n8n → Dashboard: job events callback

**POST /api/automation/v1/jobs/{request_id}/events\
Auth header: X-LTW-Automation-Token**

**Event body (v1)**

**{**

**\"request_id\": \"uuid\",**

**\"execution_id\": \"string\",**

**\"at\": \"RFC3339 datetime\",**

**\"event\":
\"accepted\|started\|tool_planned\|approval_required\|approved\|denied\|tool_executed\|completed\|failed\",**

**\"severity\": \"info\|warn\|error\",**

**\"summary\": \"string\",**

**\"details\": {}**

**}**

### 3.3 Dashboard → n8n: approval decision

**POST /webhook/ltw/v1/approve\
Auth: X-LTW-Webhook-Token**

**{**

**\"meta\": {**

**\"version\": \"1.0\",**

**\"request_id\": \"uuid\",**

**\"sent_at\": \"RFC3339 datetime\",**

**\"tenant_id\": \"string\",**

**\"actor\": { \"type\": \"user\", \"id\": \"string\", \"role\":
\"string\" }**

**},**

**\"approval\": {**

**\"approval_id\": \"string\",**

**\"decision\": \"approved\|denied\",**

**\"comment\": \"string?\"**

**}**

**}**

## 4) Safe HTTP tool allow-list pattern (agent workflows)

### Pattern (recommended): **one tool node per allowed operation**

**You create multiple HTTP Request tool nodes, each pinned to:**

-   **Host = your Rust API tool gateway (fixed)**

-   **Method = fixed**

-   **Path = fixed**

-   **Body fields = only the allowed parameters filled with \$fromAI()**

**Example tool node: ltw.create_work_order**

-   **POST https://\<YOUR-RUST-API\>/api/tools/v1/create_work_order\
    Body:**

**{**

**\"machine_id\": \"{{ \$fromAI(\'machine_id\') }}\",**

**\"reason\": \"{{ \$fromAI(\'reason\') }}\",**

**\"priority\": \"{{ \$fromAI(\'priority\') }}\"**

**}**

### Tools you should start with (minimal safe set)

**Read-only (no approval)**

-   **ltw.get_machine_context → POST /api/tools/v1/get_machine_context**

-   **ltw.list_recent_faults → POST /api/tools/v1/list_recent_faults**

-   **ltw.lookup_parts → POST /api/tools/v1/lookup_parts**

**Write / risky (require Human Review)**

-   **ltw.create_work_order → POST /api/tools/v1/create_work_order**

-   **ltw.notify_tech → POST /api/tools/v1/notify_tech**

-   **ltw.set_machine_tag → POST /api/tools/v1/set_machine_tag**

-   **ltw.schedule_maintenance → POST
    /api/tools/v1/schedule_maintenance**

**Human review tool gating is a built-in feature: workflow pauses until
approved/denied, and the reviewer sees the exact tool + parameters.**

## 5) n8n pieces you will build (two workflows)

### Workflow A --- ltw.execute_gateway.v1

-   **Webhook Trigger /ltw/v1/execute (Header auth)**

-   **Basic validation (required fields)**

-   **Immediate Respond to Webhook (202)**

-   **Dispatch by job.workflow to a sub-workflow (Execute Sub-workflow)
    OR Switch → route**

-   **Send progress events to dashboard via HTTP Request with
    X-LTW-Automation-Token**

### Workflow B --- alerts.triage.v1 (agentic)

-   **Build context text**

-   **Guardrails on input and output**

-   **AI Agent (Tools Agent) with the fixed-host tools above**

-   **Human review gates on risky tools**

-   **Emit callbacks to dashboard**

**(You asked for one thing at a time --- so I'm not expanding Workflow B
wiring until you confirm Step 1 below.)**

# Implementation Step 1 (ONLY): create the 2 credentials + the /execute webhook

### Step 1A --- Create two credentials in n8n

1.  **Credentials → New**

2.  **Create Webhook credential named: LTW_INBOUND_WEBHOOK_TOKEN**

    -   **Type: Header Auth**

    -   **Header name: X-LTW-Webhook-Token**

    -   **Value: \<your secret\>**

3.  **Create Webhook credential named: LTW_OUTBOUND_AUTOMATION_TOKEN**

    -   **Type: Header Auth**

    -   **Header name: X-LTW-Automation-Token**

    -   **Value: \<your secret\>**

### Step 1B --- Create the Webhook trigger workflow

1.  **New workflow: ltw.execute_gateway.v1**

2.  **Add Webhook node:**

    -   **Method: POST**

    -   **Path: /ltw/v1/execute**

    -   **Authentication: Header auth**

    -   **Credential: LTW_INBOUND_WEBHOOK_TOKEN**

    -   **Respond: Using "Respond to Webhook" node**

**full, production-ready "Dashboard ↔ n8n contract" for personal use
only, with NO JWT (header tokens only), plus the exact n8n workflow
wiring and a ready-to-run Rust (Actix Web) implementation for:**

-   **inbound webhook auth**

-   **job idempotency**

-   **job event callbacks**

-   **safe tool gateway allow-list**

-   **dashboard-driven approvals (two ways: built-in HITL *or* dashboard
    HITL via Wait resume URL)**

**Everything below is implementable exactly as-is.**

## A) Contract v1.0 (No JWT)

### A1) Secrets and headers

**You will use two secrets:**

1.  **Inbound to n8n (Rust API → n8n webhooks)**

-   **Header: X-LTW-Webhook-Token: \<LTW_WEBHOOK_TOKEN\>**

-   **Configure in Webhook node auth (Header auth).**

2.  **Outbound from n8n (n8n → Rust callbacks + tool gateway)**

-   **Header: X-LTW-Automation-Token: \<LTW_AUTOMATION_TOKEN\> ✅ (this
    is what you chose)**

**Store both as n8n credentials (encrypted) using Webhook/HTTP
credentials.**

### A2) Endpoints (exact)

#### 1) Execute a job (Rust → n8n)

**POST https://\<N8N_BASE\>/webhook/ltw/v1/execute**

-   **n8n Webhook Trigger path: /ltw/v1/execute**

-   **Auth: Header auth (X-LTW-Webhook-Token)**

-   **Response mode: Using Respond to Webhook node**

-   **Success response code: 202**

**Request body schema**

**{**

**\"meta\": {**

**\"version\": \"1.0\",**

**\"request_id\": \"uuid\",**

**\"idempotency_key\": \"string(16..128)\",**

**\"sent_at\": \"RFC3339\",**

**\"tenant_id\": \"string\",**

**\"trace_id\": \"string\",**

**\"actor\": { \"type\": \"service\|user\", \"id\": \"string\",
\"role\": \"string?\" }**

**},**

**\"job\": {**

**\"type\": \"automation.execute\",**

**\"workflow\": \"alerts.triage.v1\",**

**\"mode\": \"sync\|async\",**

**\"priority\": \"low\|normal\|high\",**

**\"timeout_ms\": 120000**

**},**

**\"data\": {}**

**}**

**ACK (immediate)**

**{ \"ok\": true, \"request_id\": \"uuid\", \"status\": \"accepted\" }**

#### 2) Job events callback (n8n → Rust)

**POST https://\<RUST_API\>/api/automation/v1/jobs/{request_id}/events\
Auth header: X-LTW-Automation-Token: \<LTW_AUTOMATION_TOKEN\>**

**Event body**

**{**

**\"request_id\": \"uuid\",**

**\"execution_id\": \"string\",**

**\"at\": \"RFC3339\",**

**\"event\":
\"accepted\|started\|tool_planned\|approval_required\|approved\|denied\|tool_executed\|completed\|failed\",**

**\"severity\": \"info\|warn\|error\",**

**\"summary\": \"string\",**

**\"details\": {}**

**}**

#### 3) Tool Gateway (n8n AI tools → Rust)

**All tools are fixed-host requests to your Rust API. The AI never
supplies a URL; it only fills parameters using \$fromAI(), which is only
available for tools connected to the AI Agent node.**

**Base: https://\<RUST_API\>/api/tools/v1/\*\
Auth header: X-LTW-Automation-Token: \<LTW_AUTOMATION_TOKEN\>**

## B) Safe HTTP Tool Allow-List Pattern (strict)

### Rule

-   **n8n tools must be HTTP Request nodes attached to the AI Agent
    (Nodes-as-tools).**

-   **Each tool node has a fixed method + fixed URL.**

-   **Only the JSON body fields are filled using {{ \$fromAI(\'key\')
    }}.**

### Minimal tool set (recommended)

**Read-only (no approval)**

-   **ltw.get_machine_context → POST /api/tools/v1/get_machine_context**

-   **ltw.list_recent_faults → POST /api/tools/v1/list_recent_faults**

-   **ltw.lookup_parts → POST /api/tools/v1/lookup_parts**

**Write / risky (approval required)**

-   **ltw.create_work_order → POST /api/tools/v1/create_work_order**

-   **ltw.notify_tech → POST /api/tools/v1/notify_tech**

-   **ltw.set_machine_tag → POST /api/tools/v1/set_machine_tag**

-   **ltw.schedule_maintenance → POST
    /api/tools/v1/schedule_maintenance**

### Example tool node body (create work order)

**{**

**\"machine_id\": \"{{ \$fromAI(\'machine_id\') }}\",**

**\"reason\": \"{{ \$fromAI(\'reason\') }}\",**

**\"priority\": \"{{ \$fromAI(\'priority\') }}\"**

**}**

## C) Human review gating (two production options)

### Option 1 --- n8n built-in Human-in-the-Loop (fastest)

**n8n supports gating tools with Human review: workflow pauses and a
human approves/denies with full tool + params visibility.**

**Pros: simplest\
Cons: approvals happen via the chosen channel (Chat/Slack/Telegram), not
your dashboard.**

### Option 2 --- Dashboard Human Review (recommended for your dashboard)

**Use n8n's Wait node "resume on webhook call" to pause and generate a
unique per-execution resume URL. n8n documents that the Wait node
generates a unique resume URL per execution using
\$execution.resumeUrl.**

**Flow:**

1.  **Agent proposes risky tool call → n8n emits approval_required event
    to Rust with:**

    -   **approval_id**

    -   **proposed_tool, args**

    -   **resume_url (from Wait node)**

2.  **Your dashboard shows Approve/Deny.**

3.  **Dashboard calls your Rust API: POST
    /api/automation/v1/approvals/{approval_id} with decision.**

4.  **Rust calls the stored resume_url to resume the waiting n8n
    execution.**

**Pros: approvals happen inside your dashboard\
Cons: slightly more wiring (still clean)**

## D) n8n Implementation (exact node-by-node)

### D1) Create credentials in n8n

#### Credential 1: inbound webhook token (Webhook credential)

-   **Type: Webhook credentials**

-   **Auth: Header auth**

-   **Name: LTW_INBOUND_WEBHOOK_TOKEN**

-   **Header name: X-LTW-Webhook-Token**

-   **Value: \<LTW_WEBHOOK_TOKEN\>**

#### Credential 2: outbound automation token (HTTP Request credential)

-   **Type: HTTP Request credentials (or Generic/Header depending on
    your n8n UI)**

-   **Name: LTW_OUTBOUND_AUTOMATION_TOKEN**

-   **Configure it to send header:**

    -   **X-LTW-Automation-Token: \<LTW_AUTOMATION_TOKEN\>**

### D2) Workflow: ltw.execute_gateway.v1

**Node 1 --- Webhook (Trigger)**

-   **Method: POST**

-   **Path: /ltw/v1/execute**

-   **Authentication: Header auth**

-   **Credentials: LTW_INBOUND_WEBHOOK_TOKEN**

-   **Respond: Using "Respond to Webhook" node**

**Node 2 --- Set (Normalize Input)\
Create fields (examples):**

-   **request_id = {{\$json.meta.request_id}}**

-   **workflow = {{\$json.job.workflow}}**

-   **mode = {{\$json.job.mode}}**

-   **payload = {{\$json}}**

**Node 3 --- Respond to Webhook**

-   **Response Code: 202**

-   **Response Body:**

**{**

**\"ok\": true,**

**\"request_id\": \"={{\$json.request_id}}\",**

**\"status\": \"accepted\"**

**}**

**Respond-to-webhook behavior is documented here.**

**Node 4 --- HTTP Request (Emit accepted event to Rust)**

-   **Method: POST**

-   **URL:
    https://\<RUST_API\>/api/automation/v1/jobs/{{\$json.request_id}}/events**

-   **Auth/Creds: LTW_OUTBOUND_AUTOMATION_TOKEN**

-   **JSON body:**

**{**

**\"request_id\": \"={{\$json.request_id}}\",**

**\"execution_id\": \"={{\$execution.id}}\",**

**\"at\": \"={{\$now.toISO()}}\",**

**\"event\": \"accepted\",**

**\"severity\": \"info\",**

**\"summary\": \"Job accepted by n8n\",**

**\"details\": { \"workflow\": \"={{\$json.workflow}}\" }**

**}**

**Node 5 --- Switch (Dispatch by workflow key)**

-   **Value: {{\$json.workflow}}**

-   **Cases:**

    -   **alerts.triage.v1 → Execute Workflow node for that workflow**

    -   **workorders.create.v1 → Execute Workflow node**

    -   **maintenance.schedule.v1 → Execute Workflow node**

**Node 6 --- Execute Workflow (Sub-workflow)**

-   **Pass the normalized payload into the sub-workflow (use "Send data"
    / "Input data" options depending on your UI).**

**Node 7 --- HTTP Request (Emit completed)\
Same as Node 4 but with event=\"completed\" or failed.**

### D3) Workflow: alerts.triage.v1 (Agentic)

**Node 1 --- HTTP Request (Get machine context, optional prefetch)**

-   **POST https://\<RUST_API\>/api/tools/v1/get_machine_context**

-   **Header: outbound automation token credential**

-   **Body (do NOT use \$fromAI here; use known job data):**

**{ \"machine_id\": \"={{\$json.data.machine_id}}\" }**

**Node 2 --- Set (Build context text)\
Combine machine context + fault info into a single text field
context_text.**

**Node 3 --- Guardrails (Input)**

-   **Text to check: {{\$json.context_text}}**

-   **Enable at least:**

    -   **Jailbreak detection**

    -   **Keyword blocking (your own denylist)\
        Guardrails node purpose: validate input/output around LLM
        usage.**

**Node 4 --- AI Agent (Tools Agent)\
AI Agent is now effectively always a Tools Agent in newer versions.\
Connect:**

-   **A chat model**

-   **Tools: attach HTTP Request tool nodes (next section)**

**Node 5 --- Guardrails (Output)**

-   **Text to check: agent's final "plan/summary" output**

-   **Block keywords like "curl", "rm -rf", "exfiltrate", etc., and use
    jailbreak detection.**

**Node 6 --- HTTP Request (Emit tool_planned / completed events)\
Post events to Rust for dashboard visibility.**

### D4) Tools (attached to AI Agent) --- exact setup rules

**Use HTTP Request node attached as a tool.\
Use \$fromAI() only inside tool nodes.**

#### Tool: ltw.get_machine_context

-   **POST https://\<RUST_API\>/api/tools/v1/get_machine_context**

-   **Body:**

**{ \"machine_id\": \"{{ \$fromAI(\'machine_id\') }}\" }**

#### Tool: ltw.create_work_order (approval-gated)

-   **POST https://\<RUST_API\>/api/tools/v1/create_work_order**

-   **Body:**

**{**

**\"machine_id\": \"{{ \$fromAI(\'machine_id\') }}\",**

**\"reason\": \"{{ \$fromAI(\'reason\') }}\",**

**\"priority\": \"{{ \$fromAI(\'priority\') }}\"**

**}**

**If using built-in HITL: connect this tool to Human review; n8n pauses
until approved/denied.**

## E) Rust (Actix Web) Implementation --- ready to run

**Below is a practical "works today" baseline using PostgreSQL + sqlx
for:**

-   **idempotency**

-   **job event storage**

-   **work orders + outbox notifications**

-   **machine data tables (minimal)**

### E1) SQL schema (Postgres)

**\-- Idempotency for execute jobs (Rust side can also enforce)**

**create table if not exists automation_idempotency (**

**tenant_id text not null,**

**workflow text not null,**

**idempotency_key text not null,**

**request_id uuid not null,**

**first_seen timestamptz not null default now(),**

**last_seen timestamptz not null default now(),**

**status text not null default \'accepted\',**

**response jsonb,**

**primary key (tenant_id, workflow, idempotency_key)**

**);**

**create table if not exists automation_job_events (**

**id bigserial primary key,**

**request_id uuid not null,**

**execution_id text,**

**at timestamptz not null,**

**event text not null,**

**severity text not null,**

**summary text,**

**details jsonb not null default \'{}\'::jsonb**

**);**

**create table if not exists machines (**

**machine_id text primary key,**

**model text,**

**location text,**

**tags text\[\] not null default \'{}\'**

**);**

**create table if not exists machine_faults (**

**id bigserial primary key,**

**machine_id text not null references machines(machine_id),**

**fault_code text not null,**

**observed_at timestamptz not null,**

**details jsonb not null default \'{}\'::jsonb**

**);**

**create table if not exists work_orders (**

**work_order_id uuid primary key,**

**machine_id text not null references machines(machine_id),**

**reason text not null,**

**priority text not null,**

**status text not null default \'open\',**

**created_at timestamptz not null default now()**

**);**

**create table if not exists notifications_outbox (**

**id bigserial primary key,**

**kind text not null, \-- e.g. \"tech\"**

**payload jsonb not null,**

**created_at timestamptz not null default now(),**

**sent_at timestamptz**

**);**

**create table if not exists approvals (**

**approval_id text primary key,**

**request_id uuid not null,**

**tool text not null,**

**args jsonb not null,**

**decision text not null default \'pending\',**

**resume_url text,**

**created_at timestamptz not null default now(),**

**decided_at timestamptz**

**);**

### E2) Cargo.toml dependencies

**\[dependencies\]**

**actix-web = \"4\"**

**serde = { version = \"1\", features = \[\"derive\"\] }**

**serde_json = \"1\"**

**uuid = { version = \"1\", features = \[\"v4\", \"serde\"\] }**

**chrono = { version = \"0.4\", features = \[\"serde\"\] }**

**sqlx = { version = \"0.8\", features = \[\"runtime-tokio\",
\"postgres\", \"uuid\", \"chrono\", \"json\"\] }**

**tokio = { version = \"1\", features = \[\"macros\",
\"rt-multi-thread\"\] }**

**thiserror = \"1\"**

**reqwest = { version = \"0.12\", features = \[\"json\",
\"rustls-tls\"\] }**

### E3) Rust code (single-file baseline)

**use actix_web::{web, App, HttpRequest, HttpResponse, HttpServer,
Responder};**

**use chrono::{DateTime, Utc};**

**use serde::{Deserialize, Serialize};**

**use serde_json::json;**

**use sqlx::{PgPool, Postgres, Transaction};**

**use uuid::Uuid;**

**#\[derive(Clone)\]**

**struct AppState {**

**db: PgPool,**

**automation_token: String, // X-LTW-Automation-Token**

**}**

**fn require_automation_token(req: &HttpRequest, state: &AppState) -\>
Result\<(), HttpResponse\> {**

**let got = req**

**.headers()**

**.get(\"X-LTW-Automation-Token\")**

**.and_then(\|v\| v.to_str().ok())**

**.unwrap_or(\"\");**

**if got == state.automation_token {**

**Ok(())**

**} else {**

**Err(HttpResponse::Unauthorized().json(json!({**

**\"ok\": false,**

**\"error\": \"missing_or_invalid_automation_token\"**

**})))**

**}**

**}**

**#\[derive(Debug, Deserialize)\]**

**struct Meta {**

**version: String,**

**request_id: Uuid,**

**idempotency_key: String,**

**sent_at: DateTime\<Utc\>,**

**tenant_id: String,**

**trace_id: Option\<String\>,**

**actor: serde_json::Value,**

**}**

**#\[derive(Debug, Deserialize)\]**

**struct Job {**

**#\[serde(rename=\"type\")\]**

**job_type: String,**

**workflow: String,**

**mode: String,**

**priority: Option\<String\>,**

**timeout_ms: Option\<i64\>,**

**}**

**#\[derive(Debug, Deserialize)\]**

**struct ExecuteRequest {**

**meta: Meta,**

**job: Job,**

**data: serde_json::Value,**

**}**

**#\[derive(Debug, Deserialize)\]**

**struct JobEvent {**

**request_id: Uuid,**

**execution_id: Option\<String\>,**

**at: DateTime\<Utc\>,**

**event: String,**

**severity: String,**

**summary: Option\<String\>,**

**details: serde_json::Value,**

**}**

**// POST /api/automation/v1/jobs/{request_id}/events (n8n -\> Rust)**

**async fn post_job_event(**

**state: web::Data\<AppState\>,**

**req: HttpRequest,**

**path: web::Path\<Uuid\>,**

**body: web::Json\<JobEvent\>,**

**) -\> impl Responder {**

**if let Err(r) = require_automation_token(&req, &state) {**

**return r;**

**}**

**let request_id = path.into_inner();**

**if request_id != body.request_id {**

**return HttpResponse::BadRequest().json(json!({**

**\"ok\": false,**

**\"error\": \"request_id_mismatch\"**

**}));**

**}**

**let \_ = sqlx::query!(**

**r#\"**

**insert into automation_job_events (request_id, execution_id, at,
event, severity, summary, details)**

**values (\$1, \$2, \$3, \$4, \$5, \$6, \$7)**

**\"#,**

**body.request_id,**

**body.execution_id,**

**body.at,**

**body.event,**

**body.severity,**

**body.summary,**

**body.details**

**)**

**.execute(&state.db)**

**.await;**

**HttpResponse::Ok().json(json!({ \"ok\": true }))**

**}**

**// \-\-\-- Tool Gateway (n8n Tools -\> Rust) \-\-\--**

**#\[derive(Debug, Deserialize)\]**

**struct MachineIdReq {**

**machine_id: String,**

**}**

**#\[derive(Debug, Serialize)\]**

**struct MachineContextResp {**

**machine: serde_json::Value,**

**recent_faults: Vec\<serde_json::Value\>,**

**}**

**async fn tool_get_machine_context(**

**state: web::Data\<AppState\>,**

**req: HttpRequest,**

**body: web::Json\<MachineIdReq\>,**

**) -\> impl Responder {**

**if let Err(r) = require_automation_token(&req, &state) {**

**return r;**

**}**

**let machine = sqlx::query!(**

**r#\"select machine_id, model, location, tags as \"tags:
Vec\<String\>\" from machines where machine_id = \$1\"#,**

**body.machine_id**

**)**

**.fetch_optional(&state.db)**

**.await**

**.ok()**

**.flatten();**

**let faults = sqlx::query!(**

**r#\"**

**select fault_code, observed_at, details**

**from machine_faults**

**where machine_id = \$1**

**order by observed_at desc**

**limit 10**

**\"#,**

**body.machine_id**

**)**

**.fetch_all(&state.db)**

**.await**

**.unwrap_or_default()**

**.into_iter()**

**.map(\|r\| json!({\"fault_code\": r.fault_code, \"observed_at\":
r.observed_at, \"details\": r.details}))**

**.collect::\<Vec\<\_\>\>();**

**let machine_json = match machine {**

**Some(m) =\> json!({\"machine_id\": m.machine_id, \"model\": m.model,
\"location\": m.location, \"tags\": m.tags}),**

**None =\> json!({\"machine_id\": body.machine_id, \"missing\":
true}),**

**};**

**HttpResponse::Ok().json(MachineContextResp {**

**machine: machine_json,**

**recent_faults: faults,**

**})**

**}**

**#\[derive(Debug, Deserialize)\]**

**struct ListFaultsReq {**

**machine_id: String,**

**limit: Option\<i64\>,**

**}**

**async fn tool_list_recent_faults(**

**state: web::Data\<AppState\>,**

**req: HttpRequest,**

**body: web::Json\<ListFaultsReq\>,**

**) -\> impl Responder {**

**if let Err(r) = require_automation_token(&req, &state) {**

**return r;**

**}**

**let lim = body.limit.unwrap_or(20).clamp(1, 200);**

**let faults = sqlx::query!(**

**r#\"**

**select fault_code, observed_at, details**

**from machine_faults**

**where machine_id = \$1**

**order by observed_at desc**

**limit \$2**

**\"#,**

**body.machine_id,**

**lim**

**)**

**.fetch_all(&state.db)**

**.await**

**.unwrap_or_default()**

**.into_iter()**

**.map(\|r\| json!({\"fault_code\": r.fault_code, \"observed_at\":
r.observed_at, \"details\": r.details}))**

**.collect::\<Vec\<\_\>\>();**

**HttpResponse::Ok().json(json!({ \"ok\": true, \"faults\": faults }))**

**}**

**#\[derive(Debug, Deserialize)\]**

**struct CreateWorkOrderReq {**

**machine_id: String,**

**reason: String,**

**priority: String, // \"low\|normal\|high\"**

**}**

**async fn tool_create_work_order(**

**state: web::Data\<AppState\>,**

**req: HttpRequest,**

**body: web::Json\<CreateWorkOrderReq\>,**

**) -\> impl Responder {**

**if let Err(r) = require_automation_token(&req, &state) {**

**return r;**

**}**

**let work_order_id = Uuid::new_v4();**

**let \_ = sqlx::query!(**

**r#\"**

**insert into work_orders (work_order_id, machine_id, reason,
priority)**

**values (\$1, \$2, \$3, \$4)**

**\"#,**

**work_order_id,**

**body.machine_id,**

**body.reason,**

**body.priority**

**)**

**.execute(&state.db)**

**.await;**

**HttpResponse::Ok().json(json!({**

**\"ok\": true,**

**\"work_order_id\": work_order_id,**

**\"status\": \"open\"**

**}))**

**}**

**#\[derive(Debug, Deserialize)\]**

**struct NotifyTechReq {**

**team: String,**

**priority: String,**

**message: String,**

**}**

**async fn tool_notify_tech(**

**state: web::Data\<AppState\>,**

**req: HttpRequest,**

**body: web::Json\<NotifyTechReq\>,**

**) -\> impl Responder {**

**if let Err(r) = require_automation_token(&req, &state) {**

**return r;**

**}**

**let payload = json!({**

**\"team\": body.team,**

**\"priority\": body.priority,**

**\"message\": body.message**

**});**

**let \_ = sqlx::query!(**

**r#\"insert into notifications_outbox (kind, payload) values (\$1,
\$2)\"#,**

**\"tech\",**

**payload**

**)**

**.execute(&state.db)**

**.await;**

**HttpResponse::Ok().json(json!({ \"ok\": true, \"queued\": true }))**

**}**

**// \-\-\-- Dashboard approval endpoint (Option 2: Wait resume URL)
\-\-\--**

**#\[derive(Debug, Deserialize)\]**

**struct DecideApprovalReq {**

**decision: String, // \"approved\"\|\"denied\"**

**comment: Option\<String\>,**

**}**

**async fn decide_approval(**

**state: web::Data\<AppState\>,**

**approval_id: web::Path\<String\>,**

**body: web::Json\<DecideApprovalReq\>,**

**) -\> impl Responder {**

**let approval_id = approval_id.into_inner();**

**let rec = sqlx::query!(**

**r#\"select resume_url from approvals where approval_id = \$1\"#,**

**approval_id**

**)**

**.fetch_optional(&state.db)**

**.await**

**.ok()**

**.flatten();**

**let Some(row) = rec else {**

**return HttpResponse::NotFound().json(json!({ \"ok\": false, \"error\":
\"approval_not_found\" }));**

**};**

**let resume_url = row.resume_url.unwrap_or_default();**

**if resume_url.is_empty() {**

**return HttpResponse::Conflict().json(json!({ \"ok\": false, \"error\":
\"missing_resume_url\" }));**

**}**

**let \_ = sqlx::query!(**

**r#\"**

**update approvals**

**set decision = \$2, decided_at = now()**

**where approval_id = \$1**

**\"#,**

**approval_id,**

**body.decision**

**)**

**.execute(&state.db)**

**.await;**

**// Resume the n8n execution via resume URL**

**// IMPORTANT: keep this URL private (VPN/localhost only). Wait node
resume URLs are per-execution unique.**

**// n8n docs: \$execution.resumeUrl drives webhook resume for Wait
node.**

**let client = reqwest::Client::new();**

**let resp = client**

**.post(resume_url)**

**.json(&json!({**

**\"decision\": body.decision,**

**\"comment\": body.comment**

**}))**

**.send()**

**.await;**

**match resp {**

**Ok(r) =\> HttpResponse::Ok().json(json!({ \"ok\": true, \"resumed\":
true, \"status\": r.status().as_u16() })),**

**Err(\_) =\> HttpResponse::BadGateway().json(json!({ \"ok\": false,
\"error\": \"resume_call_failed\" })),**

**}**

**}**

**#\[actix_web::main\]**

**async fn main() -\> std::io::Result\<()\> {**

**let db_url = std::env::var(\"DATABASE_URL\").expect(\"DATABASE_URL
missing\");**

**let automation_token =
std::env::var(\"LTW_AUTOMATION_TOKEN\").expect(\"LTW_AUTOMATION_TOKEN
missing\");**

**let db = PgPool::connect(&db_url).await.expect(\"db connect
failed\");**

**let state = web::Data::new(AppState { db, automation_token });**

**HttpServer::new(move \|\| {**

**App::new()**

**.app_data(state.clone())**

**.route(\"/api/automation/v1/jobs/{request_id}/events\",
web::post().to(post_job_event))**

**.route(\"/api/tools/v1/get_machine_context\",
web::post().to(tool_get_machine_context))**

**.route(\"/api/tools/v1/list_recent_faults\",
web::post().to(tool_list_recent_faults))**

**.route(\"/api/tools/v1/create_work_order\",
web::post().to(tool_create_work_order))**

**.route(\"/api/tools/v1/notify_tech\",
web::post().to(tool_notify_tech))**

**.route(\"/api/automation/v1/approvals/{approval_id}\",
web::post().to(decide_approval))**

**})**

**.bind((\"0.0.0.0\", 8081))?**

**.run()**

**.await**

**}**

## F) Guardrails + agent correctness rules (production baseline)

### Guardrails node usage

**Guardrails node is designed to validate user input before LLM and
validate LLM output before you take actions.**

**Minimum rules I recommend enabling:**

-   **Jailbreak detection (on input + output)**

-   **Keyword denylist for:**

    -   **shell destructive commands**

    -   **"exfiltrate", "steal", "dump secrets"**

    -   **credentials tokens patterns you want blocked**

## G) Verification (end-to-end)

### 1) Verify n8n /execute endpoint ACK

**curl -sS -D- \\**

**-H \"Content-Type: application/json\" \\**

**-H \"X-LTW-Webhook-Token: \$LTW_WEBHOOK_TOKEN\" \\**

**-X POST \"https://\<N8N_BASE\>/webhook/ltw/v1/execute\" \\**

**\--data \'{**

**\"meta\": {**

**\"version\": \"1.0\",**

**\"request_id\": \"9f7b3cfe-64cc-4c1a-8a72-9da1de6d6d7a\",**

**\"idempotency_key\": \"test-ack-00000000000001\",**

**\"sent_at\": \"2026-01-31T00:00:00Z\",**

**\"tenant_id\": \"laundrytechwash\",**

**\"trace_id\": \"trace-1\",**

**\"actor\": { \"type\": \"service\", \"id\": \"dashboard-api\" }**

**},**

**\"job\": { \"type\": \"automation.execute\", \"workflow\":
\"alerts.triage.v1\", \"mode\": \"async\", \"priority\": \"high\",
\"timeout_ms\": 120000 },**

**\"data\": { \"machine_id\": \"W5250S-03\", \"fault_code\": \"E17\",
\"observed_at\": \"2026-01-31T00:00:00Z\" }**

**}\'**

**You should see:**

-   **HTTP 202**

-   **body { ok:true, request_id, status:\"accepted\" } (using Respond
    to Webhook)**

### 2) Verify n8n can post events to Rust

**Check your Rust logs + DB table automation_job_events.**

### 3) Verify AI tool calls are fixed-host and \$fromAI() works

**\$fromAI() is only valid inside tools connected to the AI Agent.**

### 4) Verify approvals (Option 2)

**When n8n hits a Wait node configured for webhook resume, it will
create a resume URL derived from \$execution.resumeUrl, unique per
execution.\
Your dashboard approves → Rust calls resume URL → workflow continues.**

## H) What you must NOT do (or you break safety)

-   **Do not create a single "HTTP Request tool" where the AI can set
    the URL.**

-   **Do not allow Code nodes to fetch arbitrary URLs based on model
    output.**

-   **Do not forward the automation token to the UI.**

**exact endpoints + schemas**

-   **exact n8n node wiring (gateway + agentic triage)**

-   **two HITL modes:**

    -   **Dashboard approvals (recommended) using Wait →
        \$execution.resumeUrl**

    -   **Built-in n8n Human-in-the-Loop tool review (optional)**

-   **safe "fixed-host allow-list" tool pattern**

-   **copy/paste Rust (Actix Web) endpoints (tokens, tool gateway,
    approvals, events)**

-   **verification curl commands**

**Key docs used for correctness:**

-   **Webhook node behavior + auth modes**

-   **Respond to Webhook node behavior**

-   **Wait node "On Webhook Call" + \$execution.resumeUrl**

-   **AI Agent is Tools Agent + needs tools**

-   **\$fromAI() works only in tools connected to AI Agent**

-   **Human-in-the-loop tool calls + reviewer sees \$fromAI() values**

-   **HTTP Request Tool node for AI Agents**

# 0) Tokens and headers

**You will use two secrets:**

## A) Rust → n8n inbound (webhook trigger auth)

**Header:**

-   **X-LTW-Webhook-Token: \<LTW_WEBHOOK_TOKEN\>**

**Used on:**

-   **POST /webhook/ltw/v1/execute**

-   **POST /webhook/ltw/v1/approve (only if you keep this endpoint;
    dashboard-approval mode can avoid it)**

**Webhook node supports Header auth.**

## B) n8n → Rust outbound (callbacks + tool gateway)

**Header (your chosen one ✅):**

-   **X-LTW-Automation-Token: \<LTW_AUTOMATION_TOKEN\>**

**Used on:**

-   **POST /api/automation/v1/jobs/{request_id}/events**

-   **POST /api/tools/v1/\***

-   **POST /api/automation/v1/approvals/{approval_id} (dashboard UI →
    Rust; no n8n here)**

# 1) Endpoint contract v1.0 (exact)

## 1.1 Execute job (Rust → n8n)

**POST https://\<N8N_BASE\>/webhook/ltw/v1/execute\
Auth: X-LTW-Webhook-Token\
Respond style: Using "Respond to Webhook" node**

### Request body

**{**

**\"meta\": {**

**\"version\": \"1.0\",**

**\"request_id\": \"uuid\",**

**\"idempotency_key\": \"string(16..128)\",**

**\"sent_at\": \"RFC3339 datetime\",**

**\"tenant_id\": \"string\",**

**\"trace_id\": \"string\",**

**\"actor\": { \"type\": \"service\|user\", \"id\": \"string\",
\"role\": \"string?\" }**

**},**

**\"job\": {**

**\"type\": \"automation.execute\",**

**\"workflow\": \"alerts.triage.v1\",**

**\"mode\": \"sync\|async\",**

**\"priority\": \"low\|normal\|high\",**

**\"timeout_ms\": 120000**

**},**

**\"data\": {}**

**}**

### ACK (immediate)

**HTTP 202:**

**{ \"ok\": true, \"request_id\": \"uuid\", \"status\": \"accepted\" }**

## 1.2 Job events callback (n8n → Rust)

**POST https://\<RUST_API\>/api/automation/v1/jobs/{request_id}/events\
Auth: X-LTW-Automation-Token**

### Event body

**{**

**\"request_id\": \"uuid\",**

**\"execution_id\": \"string\",**

**\"at\": \"RFC3339 datetime\",**

**\"event\":
\"accepted\|started\|tool_planned\|approval_required\|approved\|denied\|tool_executed\|completed\|failed\",**

**\"severity\": \"info\|warn\|error\",**

**\"summary\": \"string\",**

**\"details\": {}**

**}**

## 1.3 Tool gateway (n8n tools → Rust)

**All tools are fixed-host calls to your Rust API:**

-   **Base: https://\<RUST_API\>/api/tools/v1/\***

-   **Auth: X-LTW-Automation-Token**

**Hard safety rule: no tool can accept a URL; only specific args.**

## 1.4 Dashboard approvals (recommended)

**This is the clean "approval in your dashboard" design using n8n Wait +
resume URL.**

### n8n → Rust: approval_required event includes resume_url

**Event example:**

**{**

**\"request_id\": \"uuid\",**

**\"execution_id\": \"12345\",**

**\"at\": \"RFC3339\",**

**\"event\": \"approval_required\",**

**\"severity\": \"warn\",**

**\"summary\": \"Risky actions pending approval\",**

**\"details\": {**

**\"approval_id\": \"appr-7b9c2f\",**

**\"resume_url\":
\"https://\<N8N_BASE\>/webhook-waiting/\<\...unique\...\>\",**

**\"proposed_actions\": \[**

**{ \"op\": \"ltw.create_work_order\", \"args\": { \"machine_id\":
\"W5250S-03\", \"reason\": \"E17 recurring\", \"priority\": \"high\" }
},**

**{ \"op\": \"ltw.notify_tech\", \"args\": { \"team\": \"maintenance\",
\"priority\": \"high\", \"message\": \"Check inlet filter + valve\" }
}**

**\]**

**}**

**}**

**Wait node supports On Webhook Call and provides \$execution.resumeUrl
(unique per execution) for exactly this purpose.**

### Dashboard UI → Rust: decide approval

**POST https://\<RUST_API\>/api/automation/v1/approvals/{approval_id}\
Body:**

**{ \"decision\": \"approved\|denied\", \"comment\": \"optional\" }**

**Rust then POSTs to the stored resume_url to resume the n8n Wait
step.**

# 2) Safe allow-list pattern (exact)

**You implement two layers:**

## Layer 1: n8n tools are fixed-host only

**Use the HTTP Request Tool node (designed for AI Agents).\
Each tool node hardcodes:**

-   **Method**

-   **Host**

-   **Path\
    ...and only exposes limited JSON body fields.**

## Layer 2: Rust tool gateway enforces allow-list + schemas

**Even if n8n was misconfigured, Rust rejects anything not
allow-listed.**

**Recommended tool set:**

### Read-only (no approval)

-   **POST /api/tools/v1/get_machine_context**

-   **POST /api/tools/v1/list_recent_faults**

-   **POST /api/tools/v1/lookup_parts**

### Write/risky (approval required)

-   **POST /api/tools/v1/create_work_order**

-   **POST /api/tools/v1/notify_tech**

-   **POST /api/tools/v1/set_machine_tag**

-   **POST /api/tools/v1/schedule_maintenance**

# 3) n8n workflows (complete wiring)

**You'll build two workflows.**

## 3.1 Workflow A: ltw.execute_gateway.v1 (Webhook gateway + dispatcher)

### Node A1 --- Webhook (Trigger)

-   **Method: POST**

-   **Path: /ltw/v1/execute**

-   **Authentication: Header auth (Webhook supports it)**

-   **Respond: Using Respond to Webhook node**

### Node A2 --- Set (Normalize)

**Create fields:**

-   **request_id = {{\$json.meta.request_id}}**

-   **workflow = {{\$json.job.workflow}}**

-   **tenant_id = {{\$json.meta.tenant_id}}**

-   **payload = {{\$json}}**

### Node A3 --- Respond to Webhook

-   **Code: 202**

-   **Body:**

**{**

**\"ok\": true,**

**\"request_id\": \"={{\$json.request_id}}\",**

**\"status\": \"accepted\"**

**}**

**Respond to Webhook behavior is defined here.**

### Node A4 --- HTTP Request (emit accepted event to Rust)

-   **POST
    https://\<RUST_API\>/api/automation/v1/jobs/{{\$json.request_id}}/events**

-   **Headers: X-LTW-Automation-Token: \<LTW_AUTOMATION_TOKEN\>**

-   **JSON:**

**{**

**\"request_id\": \"={{\$json.request_id}}\",**

**\"execution_id\": \"={{\$execution.id}}\",**

**\"at\": \"={{\$now.toISO()}}\",**

**\"event\": \"accepted\",**

**\"severity\": \"info\",**

**\"summary\": \"Job accepted\",**

**\"details\": { \"workflow\": \"={{\$json.workflow}}\" }**

**}**

### Node A5 --- Switch (dispatch)

-   **Switch on: {{\$json.workflow}}**

-   **Case alerts.triage.v1 → Execute Workflow (or inline branch)**

### Node A6 --- Execute Workflow (recommended)

**Execute Workflow node calls alerts.triage.v1 and passes payload.**

**(If you prefer "single workflow only", inline the triage branch
instead. Either way is fine.)**

## 3.2 Workflow B: alerts.triage.v1 (Guardrails + Agent + Dashboard approvals)

**This uses dashboard approvals (Wait resume) and keeps the agent
safe.**

### Node B1 --- Set (context seed)

**Build a single string field:**

-   **context_text from data.machine_id, data.fault_code, etc.**

### Node B2 --- Guardrails (input)

**Guardrails node screens input before AI runs.**

### Node B3 --- AI Agent (Tools Agent)

**AI Agent nodes are Tools Agent now, and must connect tools.**

**Agent instruction (put in System Prompt / Instructions):**

-   **Only use connected tools.**

-   **Output a single JSON object:**

    -   **summary**

    -   **read_actions (safe, executed immediately)**

    -   **write_actions (risky, require approval)**

    -   **reasoning_short (brief, no secrets)**

**Example expected output:**

**{**

**\"summary\": \"E17 recurring; likely inlet restriction or valve
issue.\",**

**\"read_actions\": \[**

**{ \"op\": \"ltw.get_machine_context\", \"args\": { \"machine_id\":
\"W5250S-03\" } }**

**\],**

**\"write_actions\": \[**

**{ \"op\": \"ltw.create_work_order\", \"args\": { \"machine_id\":
\"W5250S-03\", \"reason\": \"E17 recurring\", \"priority\": \"high\" }
},**

**{ \"op\": \"ltw.notify_tech\", \"args\": { \"team\": \"maintenance\",
\"priority\": \"high\", \"message\": \"Inspect inlet filter/valve;
verify water pressure.\" } }**

**\]**

**}**

### Node B4 --- Guardrails (output)

**Validate the agent's output (block jailbreak-y output or disallowed
ops). Guardrails supports this pattern.**

### Node B5 --- IF: has write_actions?

**If none → skip approval and run read-only + finish.**

**If present:**

1.  **Create approval_id (Set node) like appr-{{\$execution.id}}**

2.  **Store approval record via Rust endpoint (optional) or embed in
    event**

3.  **Send approval_required event to Rust with resume_url.**

### Node B6 --- Set: resume_url

-   **resume_url = {{\$execution.resumeUrl}}\
    Wait docs confirm \$execution.resumeUrl is provided for "On Webhook
    Call".**

### Node B7 --- HTTP Request: emit approval_required to Rust

**POST job event with:**

-   **approval_id**

-   **proposed_actions**

-   **resume_url**

### Node B8 --- Wait (On Webhook Call)

-   **Mode: On Webhook Call\
    This pauses execution until Rust hits the resume URL.**

### Node B9 --- IF: decision approved?

**Wait webhook body will include decision:**

-   **approved → execute write_actions**

-   **denied → emit denied + end**

### Node B10 --- Execute approved write actions (fixed-host HTTP Request nodes)

**For each approved op, you call your Rust tool endpoints (fixed host).\
(Implementation detail: easiest is to handle "batch execute" in Rust:
POST /api/tools/v1/execute_batch with validated ops. That avoids loops
inside n8n.)**

### Node B11 --- Emit completed/failed to Rust

**Send final event.**

# 4) \$fromAI() usage (exact, safe)

**\$fromAI() only works inside tools connected to AI Agent, and is meant
to fill tool parameters.**

### If you want the AI to directly call read-only tools

**Attach HTTP Request Tool nodes to the Agent and use:**

**{ \"machine_id\": \"{{ \$fromAI(\'machine_id\') }}\" }**

### For risky tools

**You have two valid patterns:**

**Pattern 1 (recommended for dashboard approvals):\
Agent outputs JSON actions; you don't connect risky tools directly to
the agent. That prevents accidental execution.**

**Pattern 2 (built-in n8n HITL tools):\
Connect risky tools through human-in-the-loop review so the reviewer
sees the \$fromAI()-filled parameters.\
(Approvals happen in n8n's HITL interface / channel, not your
dashboard.)**

# 5) Rust (Actix Web) --- complete personal-use implementation

**Below is a ready baseline that supports:**

-   **validating X-LTW-Automation-Token**

-   **receiving job events**

-   **safe tool allow-list**

-   **dashboard approvals that resume n8n Wait (resume_url)**

### 5.1 Postgres tables (minimal)

**create table if not exists automation_job_events (**

**id bigserial primary key,**

**request_id uuid not null,**

**execution_id text,**

**at timestamptz not null,**

**event text not null,**

**severity text not null,**

**summary text,**

**details jsonb not null default \'{}\'::jsonb**

**);**

**create table if not exists approvals (**

**approval_id text primary key,**

**request_id uuid not null,**

**resume_url text not null,**

**proposed_actions jsonb not null,**

**decision text not null default \'pending\',**

**created_at timestamptz not null default now(),**

**decided_at timestamptz**

**);**

### 5.2 Rust server (single file)

**use actix_web::{web, App, HttpRequest, HttpResponse, HttpServer,
Responder};**

**use chrono::{DateTime, Utc};**

**use serde::{Deserialize, Serialize};**

**use serde_json::json;**

**use sqlx::PgPool;**

**use uuid::Uuid;**

**#\[derive(Clone)\]**

**struct AppState {**

**db: PgPool,**

**automation_token: String, // X-LTW-Automation-Token**

**}**

**fn require_automation_token(req: &HttpRequest, state: &AppState) -\>
Result\<(), HttpResponse\> {**

**let got = req**

**.headers()**

**.get(\"X-LTW-Automation-Token\")**

**.and_then(\|v\| v.to_str().ok())**

**.unwrap_or(\"\");**

**if got == state.automation_token {**

**Ok(())**

**} else {**

**Err(HttpResponse::Unauthorized().json(json!({**

**\"ok\": false,**

**\"error\": \"missing_or_invalid_automation_token\"**

**})))**

**}**

**}**

**#\[derive(Debug, Deserialize)\]**

**struct JobEvent {**

**request_id: Uuid,**

**execution_id: Option\<String\>,**

**at: DateTime\<Utc\>,**

**event: String,**

**severity: String,**

**summary: Option\<String\>,**

**details: serde_json::Value,**

**}**

**async fn post_job_event(**

**state: web::Data\<AppState\>,**

**req: HttpRequest,**

**path: web::Path\<Uuid\>,**

**body: web::Json\<JobEvent\>,**

**) -\> impl Responder {**

**if let Err(r) = require_automation_token(&req, &state) {**

**return r;**

**}**

**let request_id = path.into_inner();**

**if request_id != body.request_id {**

**return HttpResponse::BadRequest().json(json!({ \"ok\": false,
\"error\": \"request_id_mismatch\" }));**

**}**

**let \_ = sqlx::query!(**

**r#\"**

**insert into automation_job_events (request_id, execution_id, at,
event, severity, summary, details)**

**values (\$1,\$2,\$3,\$4,\$5,\$6,\$7)**

**\"#,**

**body.request_id,**

**body.execution_id,**

**body.at,**

**body.event,**

**body.severity,**

**body.summary,**

**body.details**

**)**

**.execute(&state.db)**

**.await;**

**HttpResponse::Ok().json(json!({ \"ok\": true }))**

**}**

**#\[derive(Debug, Deserialize)\]**

**struct ApprovalCreate {**

**approval_id: String,**

**request_id: Uuid,**

**resume_url: String,**

**proposed_actions: serde_json::Value**

**}**

**async fn create_approval(**

**state: web::Data\<AppState\>,**

**req: HttpRequest,**

**body: web::Json\<ApprovalCreate\>,**

**) -\> impl Responder {**

**// This endpoint is called by n8n (so it uses the automation token)**

**if let Err(r) = require_automation_token(&req, &state) {**

**return r;**

**}**

**let \_ = sqlx::query!(**

**r#\"**

**insert into approvals (approval_id, request_id, resume_url,
proposed_actions)**

**values (\$1,\$2,\$3,\$4)**

**on conflict (approval_id) do update**

**set resume_url = excluded.resume_url,**

**proposed_actions = excluded.proposed_actions**

**\"#,**

**body.approval_id,**

**body.request_id,**

**body.resume_url,**

**body.proposed_actions**

**)**

**.execute(&state.db)**

**.await;**

**HttpResponse::Ok().json(json!({ \"ok\": true }))**

**}**

**#\[derive(Debug, Deserialize)\]**

**struct ApprovalDecision {**

**decision: String, // \"approved\" \| \"denied\"**

**comment: Option\<String\>,**

**}**

**async fn decide_approval(**

**state: web::Data\<AppState\>,**

**approval_id: web::Path\<String\>,**

**body: web::Json\<ApprovalDecision\>,**

**) -\> impl Responder {**

**// This endpoint is called by your Dashboard UI -\> Rust.**

**// For personal use, you can protect this with your normal dashboard
auth/session.**

**// (Do NOT reuse X-LTW-Automation-Token in the browser.)**

**let approval_id = approval_id.into_inner();**

**let rec = sqlx::query!(**

**r#\"select resume_url from approvals where approval_id = \$1\"#,**

**approval_id**

**)**

**.fetch_optional(&state.db)**

**.await**

**.ok()**

**.flatten();**

**let Some(row) = rec else {**

**return HttpResponse::NotFound().json(json!({ \"ok\": false, \"error\":
\"approval_not_found\" }));**

**};**

**let \_ = sqlx::query!(**

**r#\"**

**update approvals**

**set decision = \$2, decided_at = now()**

**where approval_id = \$1**

**\"#,**

**approval_id,**

**body.decision**

**)**

**.execute(&state.db)**

**.await;**

**// Resume n8n Wait via resume_url (Wait node: On Webhook Call)**

**// Docs: \$execution.resumeUrl is unique per execution and resumes the
Wait node.**

**// Source: n8n Wait node docs.**

**// (No secrets should be sent here; only decision + comment.)**

**let client = reqwest::Client::new();**

**let resp = client**

**.post(row.resume_url)**

**.json(&json!({**

**\"decision\": body.decision,**

**\"comment\": body.comment**

**}))**

**.send()**

**.await;**

**match resp {**

**Ok(r) =\> HttpResponse::Ok().json(json!({ \"ok\": true, \"resumed\":
true, \"http\": r.status().as_u16() })),**

**Err(\_) =\> HttpResponse::BadGateway().json(json!({ \"ok\": false,
\"error\": \"resume_call_failed\" })),**

**}**

**}**

**#\[derive(Debug, Deserialize)\]**

**struct ToolReq { machine_id: String }**

**#\[derive(Debug, Serialize)\]**

**struct ToolResp { ok: bool, data: serde_json::Value }**

**async fn tool_get_machine_context(**

**state: web::Data\<AppState\>,**

**req: HttpRequest,**

**body: web::Json\<ToolReq\>,**

**) -\> impl Responder {**

**if let Err(r) = require_automation_token(&req, &state) {**

**return r;**

**}**

**// Replace with your real DB lookups.**

**HttpResponse::Ok().json(ToolResp {**

**ok: true,**

**data: json!({**

**\"machine_id\": body.machine_id,**

**\"status\": \"ok\",**

**\"notes\": \"replace with real context\"**

**}),**

**})**

**}**

**#\[actix_web::main\]**

**async fn main() -\> std::io::Result\<()\> {**

**let db_url = std::env::var(\"DATABASE_URL\").expect(\"DATABASE_URL
missing\");**

**let automation_token =
std::env::var(\"LTW_AUTOMATION_TOKEN\").expect(\"LTW_AUTOMATION_TOKEN
missing\");**

**let db = PgPool::connect(&db_url).await.expect(\"db connect
failed\");**

**let state = web::Data::new(AppState { db, automation_token });**

**HttpServer::new(move \|\| {**

**App::new()**

**.app_data(state.clone())**

**.route(\"/api/automation/v1/jobs/{request_id}/events\",
web::post().to(post_job_event))**

**.route(\"/api/automation/v1/approvals\",
web::post().to(create_approval))**

**.route(\"/api/automation/v1/approvals/{approval_id}\",
web::post().to(decide_approval))**

**.route(\"/api/tools/v1/get_machine_context\",
web::post().to(tool_get_machine_context))**

**})**

**.bind((\"0.0.0.0\", 8081))?**

**.run()**

**.await**

**}**

# 6) End-to-end verification commands

## 6.1 Test n8n /execute ACK

**curl -sS -D- \\**

**-H \"Content-Type: application/json\" \\**

**-H \"X-LTW-Webhook-Token: \$LTW_WEBHOOK_TOKEN\" \\**

**-X POST \"https://\<N8N_BASE\>/webhook/ltw/v1/execute\" \\**

**\--data \'{**

**\"meta\": {**

**\"version\": \"1.0\",**

**\"request_id\": \"9f7b3cfe-64cc-4c1a-8a72-9da1de6d6d7a\",**

**\"idempotency_key\": \"test-ack-00000000000001\",**

**\"sent_at\": \"2026-01-31T00:00:00Z\",**

**\"tenant_id\": \"laundrytechwash\",**

**\"trace_id\": \"trace-1\",**

**\"actor\": { \"type\": \"service\", \"id\": \"dashboard-api\" }**

**},**

**\"job\": { \"type\": \"automation.execute\", \"workflow\":
\"alerts.triage.v1\", \"mode\": \"async\", \"priority\": \"high\",
\"timeout_ms\": 120000 },**

**\"data\": { \"machine_id\": \"W5250S-03\", \"fault_code\": \"E17\",
\"observed_at\": \"2026-01-31T00:00:00Z\" }**

**}\'**

## 6.2 Verify Rust receives events (n8n → Rust)

**In n8n, the HTTP Request "emit accepted" node should hit:**

-   **/api/automation/v1/jobs/{request_id}/events with header
    X-LTW-Automation-Token**

## 6.3 Verify dashboard approval resumes n8n Wait

**When workflow sends an approval_required event containing resume_url,
do:**

**curl -sS -X POST
\"https://\<RUST_API\>/api/automation/v1/approvals/appr-123\" \\**

**-H \"Content-Type: application/json\" \\**

**\--data \'{\"decision\":\"approved\",\"comment\":\"ok\"}\'**

**Rust will POST to the stored resume_url to continue the workflow. Wait
resume URL behavior is documented.**

# 7) What NOT to do (this is the safety line)

-   **Don't let the AI fill a URL field anywhere (even inside an HTTP
    Request Tool).**

-   **Don't expose X-LTW-Automation-Token to the browser.**

-   **Don't connect risky tools directly to the agent unless they're
    behind an approval gate (either dashboard Wait-resume or built-in
    HITL).**

**full, end-to-end, personal-use (NO JWT) "Dashboard ↔ n8n" contract to
the finish, including:**

-   **exact endpoints + payload schemas (JSON Schema)**

-   **event sequencing + idempotency + retries**

-   **strict safe-tool allow-list (AI cannot choose URLs)**

-   **dashboard approvals (recommended) using Wait →
    \$execution.resumeUrl**

-   **optional built-in HITL tools mode**

-   **complete Rust/Actix code: webhook caller, callbacks receiver,
    approvals store+resume, tool gateway, execute_batch with approval
    enforcement**

-   **curl verification for every hop**

**(Where I mention n8n nodes/features, they correspond to what n8n
documents for Webhook/Respond to Webhook/Wait/AI
Agent/\$fromAI/HITL/HTTP tools.)**

# 1) Architecture contract

### Components

-   **Dashboard UI → Rust API only**

-   **Rust API → n8n inbound webhooks (automation gateway)**

-   **n8n → Rust API callbacks (job events + approval_required + tool
    calls)**

-   **Tool calls always go to Rust (fixed host). Rust holds all
    credentials / vendor keys.**

### Hard safety rules (non-negotiable)

1.  **AI agent never supplies a URL (no "freeform URL" field
    anywhere).**

2.  **n8n tools are only fixed Method + fixed Host + fixed Path.**

3.  **Rust enforces:**

    -   **allow-listed operations**

    -   **strict schema validation**

    -   **rate limiting + audit logs**

    -   **write ops require an approved approval_id (2nd lock)**

# 2) Tokens + headers

## 2.1 Rust → n8n (inbound)

**Header:**

-   **X-LTW-Webhook-Token: \<LTW_WEBHOOK_TOKEN\>**

**Used when Rust calls:**

-   **POST /webhook/ltw/v1/execute**

## 2.2 n8n → Rust (outbound) ✅

**Header:**

-   **X-LTW-Automation-Token: \<LTW_AUTOMATION_TOKEN\>**

**Used when n8n calls:**

-   **POST /api/automation/v1/jobs/{request_id}/events**

-   **POST /api/automation/v1/approvals (optional helper endpoint)**

-   **POST /api/tools/v1/\***

-   **POST /api/tools/v1/execute_batch**

**Important: do not expose X-LTW-Automation-Token to the browser.**

# 3) Endpoints and JSON Schemas

## 3.1 Rust → n8n: Execute job

**POST https://\<N8N_BASE\>/webhook/ltw/v1/execute**

### Request schema: ltw-n8n-execute.v1.json

**{**

**\"\$schema\": \"https://json-schema.org/draft/2020-12/schema\",**

**\"\$id\":
\"https://laundrytechwash.com/schemas/ltw-n8n-execute.v1.json\",**

**\"type\": \"object\",**

**\"required\": \[\"meta\", \"job\", \"data\"\],**

**\"properties\": {**

**\"meta\": {**

**\"type\": \"object\",**

**\"required\": \[\"version\", \"request_id\", \"idempotency_key\",
\"sent_at\", \"tenant_id\", \"actor\"\],**

**\"properties\": {**

**\"version\": { \"type\": \"string\", \"const\": \"1.0\" },**

**\"request_id\": { \"type\": \"string\", \"format\": \"uuid\" },**

**\"idempotency_key\": { \"type\": \"string\", \"minLength\": 16,
\"maxLength\": 128 },**

**\"sent_at\": { \"type\": \"string\", \"format\": \"date-time\" },**

**\"tenant_id\": { \"type\": \"string\", \"minLength\": 1,
\"maxLength\": 64 },**

**\"trace_id\": { \"type\": \"string\", \"minLength\": 8, \"maxLength\":
128 },**

**\"actor\": {**

**\"type\": \"object\",**

**\"required\": \[\"type\", \"id\"\],**

**\"properties\": {**

**\"type\": { \"type\": \"string\", \"enum\": \[\"service\", \"user\"\]
},**

**\"id\": { \"type\": \"string\", \"minLength\": 1, \"maxLength\": 128
},**

**\"role\": { \"type\": \"string\", \"maxLength\": 64 }**

**},**

**\"additionalProperties\": false**

**}**

**},**

**\"additionalProperties\": false**

**},**

**\"job\": {**

**\"type\": \"object\",**

**\"required\": \[\"type\", \"workflow\", \"mode\"\],**

**\"properties\": {**

**\"type\": { \"type\": \"string\", \"const\": \"automation.execute\"
},**

**\"workflow\": { \"type\": \"string\", \"minLength\": 3, \"maxLength\":
128 },**

**\"mode\": { \"type\": \"string\", \"enum\": \[\"sync\", \"async\"\]
},**

**\"priority\": { \"type\": \"string\", \"enum\": \[\"low\", \"normal\",
\"high\"\], \"default\": \"normal\" },**

**\"timeout_ms\": { \"type\": \"integer\", \"minimum\": 1000,
\"maximum\": 900000, \"default\": 60000 }**

**},**

**\"additionalProperties\": false**

**},**

**\"data\": { \"type\": \"object\" }**

**},**

**\"additionalProperties\": false**

**}**

### ACK (n8n → Rust) always immediate

**HTTP 202:**

**{ \"ok\": true, \"request_id\": \"uuid\", \"status\": \"accepted\" }**

## 3.2 n8n → Rust: Job events callback

**POST https://\<RUST_API\>/api/automation/v1/jobs/{request_id}/events**

### Schema: ltw-n8n-job-event.v1.json

**{**

**\"\$schema\": \"https://json-schema.org/draft/2020-12/schema\",**

**\"\$id\":
\"https://laundrytechwash.com/schemas/ltw-n8n-job-event.v1.json\",**

**\"type\": \"object\",**

**\"required\": \[\"request_id\", \"event\", \"at\"\],**

**\"properties\": {**

**\"request_id\": { \"type\": \"string\", \"format\": \"uuid\" },**

**\"execution_id\": { \"type\": \"string\" },**

**\"at\": { \"type\": \"string\", \"format\": \"date-time\" },**

**\"event\": {**

**\"type\": \"string\",**

**\"enum\": \[**

**\"accepted\",**

**\"started\",**

**\"tool_planned\",**

**\"approval_required\",**

**\"approved\",**

**\"denied\",**

**\"tool_executed\",**

**\"completed\",**

**\"failed\"**

**\]**

**},**

**\"severity\": { \"type\": \"string\", \"enum\": \[\"info\", \"warn\",
\"error\"\], \"default\": \"info\" },**

**\"summary\": { \"type\": \"string\", \"maxLength\": 5000 },**

**\"details\": { \"type\": \"object\" }**

**},**

**\"additionalProperties\": false**

**}**

## 3.3 n8n → Rust: Store approval request (recommended helper endpoint)

**You *can* do this purely inside the approval_required job event, but
having a dedicated endpoint is cleaner.**

**POST https://\<RUST_API\>/api/automation/v1/approvals\
Auth: X-LTW-Automation-Token**

### Schema: ltw-approval-create.v1.json

**{**

**\"\$schema\": \"https://json-schema.org/draft/2020-12/schema\",**

**\"\$id\":
\"https://laundrytechwash.com/schemas/ltw-approval-create.v1.json\",**

**\"type\": \"object\",**

**\"required\": \[\"approval_id\", \"request_id\", \"resume_url\",
\"proposed_actions\"\],**

**\"properties\": {**

**\"approval_id\": { \"type\": \"string\", \"minLength\": 6,
\"maxLength\": 128 },**

**\"request_id\": { \"type\": \"string\", \"format\": \"uuid\" },**

**\"resume_url\": { \"type\": \"string\", \"minLength\": 10,
\"maxLength\": 4096 },**

**\"proposed_actions\": { \"type\": \"array\", \"minItems\": 1,
\"maxItems\": 25 }**

**},**

**\"additionalProperties\": false**

**}**

## 3.4 Dashboard UI → Rust: Decide approval

**POST https://\<RUST_API\>/api/automation/v1/approvals/{approval_id}\
Auth: your normal dashboard auth/session (not the automation token).**

**Body:**

**{ \"decision\": \"approved\|denied\", \"comment\": \"optional\" }**

**Rust then POSTs to the stored resume_url to resume the n8n Wait
step.**

# 4) Tool gateway contract

## 4.1 Tool allow-list

**Tool operation names (stable keys):**

### Read-only tools

-   **ltw.get_machine_context**

-   **ltw.list_recent_faults**

-   **ltw.lookup_parts**

### Write/risky tools (MUST require approval_id)

-   **ltw.create_work_order**

-   **ltw.notify_tech**

-   **ltw.set_machine_tag**

-   **ltw.schedule_maintenance**

## 4.2 Single tool endpoint pattern (optional)

**If you want one endpoint per tool, keep these:**

-   **POST /api/tools/v1/get_machine_context**

-   **POST /api/tools/v1/list_recent_faults**

-   **POST /api/tools/v1/lookup_parts**

-   **POST /api/tools/v1/create_work_order**

-   **POST /api/tools/v1/notify_tech**

-   **POST /api/tools/v1/set_machine_tag**

-   **POST /api/tools/v1/schedule_maintenance**

## 4.3 Batch tool endpoint (recommended)

**Use a single endpoint for execution after approval:**

**POST https://\<RUST_API\>/api/tools/v1/execute_batch\
Auth: X-LTW-Automation-Token\
Second lock: header X-LTW-Approval-Id: \<approval_id\> required if any
write op exists.**

### Schema: ltw-tools-execute-batch.v1.json

**{**

**\"\$schema\": \"https://json-schema.org/draft/2020-12/schema\",**

**\"\$id\":
\"https://laundrytechwash.com/schemas/ltw-tools-execute-batch.v1.json\",**

**\"type\": \"object\",**

**\"required\": \[\"request_id\", \"ops\"\],**

**\"properties\": {**

**\"request_id\": { \"type\": \"string\", \"format\": \"uuid\" },**

**\"ops\": {**

**\"type\": \"array\",**

**\"minItems\": 1,**

**\"maxItems\": 25,**

**\"items\": {**

**\"type\": \"object\",**

**\"required\": \[\"op\", \"args\"\],**

**\"properties\": {**

**\"op\": { \"type\": \"string\" },**

**\"args\": { \"type\": \"object\" }**

**},**

**\"additionalProperties\": false**

**}**

**}**

**},**

**\"additionalProperties\": false**

**}**

### Response schema: ltw-tools-execute-batch-resp.v1.json

**{**

**\"type\": \"object\",**

**\"required\": \[\"ok\", \"results\"\],**

**\"properties\": {**

**\"ok\": { \"type\": \"boolean\" },**

**\"results\": {**

**\"type\": \"array\",**

**\"items\": {**

**\"type\": \"object\",**

**\"required\": \[\"op\", \"ok\"\],**

**\"properties\": {**

**\"op\": { \"type\": \"string\" },**

**\"ok\": { \"type\": \"boolean\" },**

**\"data\": { \"type\": \"object\" },**

**\"error\": { \"type\": \"string\" }**

**}**

**}**

**}**

**}**

**}**

# 5) Event sequencing and retries

### Event sequence (typical)

1.  **Rust → n8n /execute**

2.  **n8n ACK 202 immediately**

3.  **n8n → Rust event: accepted**

4.  **n8n → Rust event: started**

5.  **n8n → Rust event: tool_planned**

6.  **if risky ops:**

    -   **n8n → Rust approval_required (includes approval_id +
        proposed_actions + resume_url)**

    -   **dashboard approves/denies in Rust**

    -   **Rust resumes n8n via resume_url**

    -   **n8n → Rust event: approved or denied**

7.  **n8n executes read ops and/or approved write ops**

8.  **n8n → Rust event: tool_executed (optional per op)**

9.  **n8n → Rust event: completed or failed**

### Retry rules

-   **Rust calling /execute should retry on network failure;
    idempotency_key prevents duplicates.**

-   **n8n callbacks to Rust should be accepted quickly; store then
    process asynchronously if needed.**

-   **resume_url must be treated like a secret (VPN/localhost only).**

# 6) n8n workflows: exact wiring and settings

## 6.1 Workflow A: ltw.execute_gateway.v1

### Node A1 --- Webhook (Trigger)

-   **Method: POST**

-   **Path: /ltw/v1/execute**

-   **Auth: Header auth with X-LTW-Webhook-Token**

-   **Response: "Using Respond to Webhook"**

### Node A2 --- Function (Validate minimal)

**Function code:**

**const body = \$json;**

**function bad(msg) { throw new Error(\"BAD_REQUEST: \" + msg); }**

**if (!body.meta \|\| !body.job \|\| !body.data) bad(\"missing
meta/job/data\");**

**if (body.meta.version !== \"1.0\") bad(\"bad meta.version\");**

**if (!body.meta.request_id) bad(\"missing request_id\");**

**if (!body.meta.idempotency_key \|\| body.meta.idempotency_key.length
\< 16) bad(\"bad idempotency_key\");**

**if (!body.job.workflow) bad(\"missing job.workflow\");**

**if (body.job.type !== \"automation.execute\") bad(\"bad job.type\");**

**return \[{ \...body, \_norm: {**

**request_id: body.meta.request_id,**

**workflow: body.job.workflow,**

**tenant_id: body.meta.tenant_id \|\| \"default\"**

**}}\];**

### Node A3 --- Respond to Webhook (Immediate ACK)

-   **Code: 202**

-   **Body:**

**{**

**\"ok\": true,**

**\"request_id\": \"={{\$json.\_norm.request_id}}\",**

**\"status\": \"accepted\"**

**}**

### Node A4 --- HTTP Request (Emit accepted event → Rust)

-   **POST
    https://\<RUST_API\>/api/automation/v1/jobs/{{\$json.\_norm.request_id}}/events**

-   **Header: X-LTW-Automation-Token: \<LTW_AUTOMATION_TOKEN\>**

-   **JSON body:**

**{**

**\"request_id\": \"={{\$json.\_norm.request_id}}\",**

**\"execution_id\": \"={{\$execution.id}}\",**

**\"at\": \"={{\$now.toISO()}}\",**

**\"event\": \"accepted\",**

**\"severity\": \"info\",**

**\"summary\": \"Job accepted\",**

**\"details\": { \"workflow\": \"={{\$json.\_norm.workflow}}\" }**

**}**

### Node A5 --- Switch (Dispatch)

-   **Switch on: {{\$json.\_norm.workflow}}**

-   **Case: alerts.triage.v1 → Execute Workflow node**

### Node A6 --- Execute Workflow (Subworkflow)

-   **Target: alerts.triage.v1**

-   **Pass entire input JSON**

### Node A7 --- HTTP Request (Emit completed/failed)

**Use a success path and an error path:**

-   **on success: event=\"completed\"**

-   **on error: event=\"failed\" and include error message in details**

## 6.2 Workflow B: alerts.triage.v1 (Guardrails + Agent + Dashboard approvals)

### Node B1 --- Set (Build context string)

**Create:**

-   **context_text:**

**Machine={{\$json.data.machine_id}} Fault={{\$json.data.fault_code}}
Observed={{\$json.data.observed_at}}**

### Node B2 --- Guardrails (Input)

-   **Check {{\$json.context_text}}**

-   **Enable jailbreak/keyword filters (your denylist)**

### Node B3 --- AI Agent (Tools Agent)

**Agent instructions (paste as system/instructions):**

> **You are a maintenance triage agent.\
> You may ONLY use the connected tools and may NOT request external
> URLs.\
> Produce STRICT JSON with keys: summary, read_ops, write_ops.\
> read_ops must only contain read-only ops.\
> write_ops contains risky ops requiring approval.\
> Each op: { \"op\": \"\<op-name\>\", \"args\": { \... } }.\
> Keep args minimal and deterministic.**

**Connected tools (as tool nodes):**

-   **Read-only tool nodes can be connected to the agent directly.**

-   **For risky tools, I recommend the "plan then approve then
    execute_batch" pattern (below), not direct tool calls.**

### Node B4 --- Function (Parse agent output JSON)

**Function code:**

**function bad(msg) { throw new Error(\"AGENT_OUTPUT_INVALID: \" + msg);
}**

**let out = \$json;**

**let raw = out.text \|\| out.output \|\| out.result \|\| out; // adjust
depending on your AI node output field**

**if (typeof raw !== \"string\") raw = JSON.stringify(raw);**

**let parsed;**

**try { parsed = JSON.parse(raw); } catch(e) { bad(\"not valid JSON\");
}**

**if (!parsed.summary \|\| !Array.isArray(parsed.read_ops) \|\|
!Array.isArray(parsed.write_ops)) {**

**bad(\"missing summary/read_ops/write_ops\");**

**}**

**return \[{ \...\$json, agent: parsed }\];**

### Node B5 --- HTTP Request (Emit tool_planned event → Rust)

-   **POST /api/automation/v1/jobs/{request_id}/events**

-   **details include agent.summary, agent.read_ops, agent.write_ops**

### Node B6 --- IF (Any write_ops?)

**Condition: {{\$json.agent.write_ops.length \> 0}}**

#### If NO

-   **Execute read_ops (optional) then emit completed.**

#### If YES (approval path)

**Continue:**

### Node B7 --- Set approval_id + resume_url

-   **approval_id = appr-{{\$execution.id}}**

-   **resume_url = {{\$execution.resumeUrl}}**

### Node B8 --- HTTP Request (Store approval in Rust)

**POST https://\<RUST_API\>/api/automation/v1/approvals\
Header: X-LTW-Automation-Token\
Body:**

**{**

**\"approval_id\": \"={{\$json.approval_id}}\",**

**\"request_id\": \"={{\$json.meta.request_id}}\",**

**\"resume_url\": \"={{\$json.resume_url}}\",**

**\"proposed_actions\": \"={{\$json.agent.write_ops}}\"**

**}**

### Node B9 --- HTTP Request (Emit approval_required event)

**Emit job event with details:**

-   **approval_id**

-   **proposed_actions**

-   **resume_url**

### Node B10 --- Wait (On Webhook Call)

**This pauses until Rust calls the resume_url.**

### Node B11 --- IF (Decision approved?)

**Assume Wait receives JSON
{\"decision\":\"approved\|denied\",\"comment\":\"\...\"}.\
Condition: {{\$json.decision === \"approved\"}}**

### Node B12 --- HTTP Request (Execute approved write ops via execute_batch)

**POST https://\<RUST_API\>/api/tools/v1/execute_batch\
Headers:**

-   **X-LTW-Automation-Token: \<LTW_AUTOMATION_TOKEN\>**

-   **X-LTW-Approval-Id: {{\$json.approval_id}}\
    Body:**

**{**

**\"request_id\": \"={{\$json.meta.request_id}}\",**

**\"ops\": \"={{\$json.agent.write_ops}}\"**

**}**

### Node B13 --- Emit approved/denied + completed

-   **If approved: emit approved, then completed**

-   **If denied: emit denied, then completed (or failed if you prefer)**

# 7) Rust (Actix) complete implementation

**This is a "works now" baseline with:**

-   **/api/automation/v1/execute (dashboard → Rust) calls n8n (optional
    but recommended)**

-   **/api/automation/v1/jobs/{id}/events (n8n → Rust)**

-   **/api/automation/v1/approvals (n8n → Rust)**

-   **/api/automation/v1/approvals/{id} (dashboard UI → Rust) resumes
    n8n**

-   **/api/tools/v1/execute_batch (n8n → Rust) strict allow list +
    approval enforcement**

-   **tool handler stubs you fill with your real business logic**

## 7.1 Postgres schema

**create table if not exists automation_idempotency (**

**tenant_id text not null,**

**workflow text not null,**

**idempotency_key text not null,**

**request_id uuid not null,**

**first_seen timestamptz not null default now(),**

**last_seen timestamptz not null default now(),**

**response jsonb,**

**primary key (tenant_id, workflow, idempotency_key)**

**);**

**create table if not exists automation_job_events (**

**id bigserial primary key,**

**request_id uuid not null,**

**execution_id text,**

**at timestamptz not null,**

**event text not null,**

**severity text not null,**

**summary text,**

**details jsonb not null default \'{}\'::jsonb**

**);**

**create table if not exists approvals (**

**approval_id text primary key,**

**request_id uuid not null,**

**resume_url text not null,**

**proposed_actions jsonb not null,**

**decision text not null default \'pending\',**

**created_at timestamptz not null default now(),**

**decided_at timestamptz**

**);**

**create table if not exists tool_audit (**

**id bigserial primary key,**

**at timestamptz not null default now(),**

**request_id uuid,**

**approval_id text,**

**op text not null,**

**ok boolean not null,**

**details jsonb not null default \'{}\'::jsonb**

**);**

## 7.2 Cargo.toml dependencies

**\[dependencies\]**

**actix-web = \"4\"**

**serde = { version = \"1\", features = \[\"derive\"\] }**

**serde_json = \"1\"**

**uuid = { version = \"1\", features = \[\"v4\", \"serde\"\] }**

**chrono = { version = \"0.4\", features = \[\"serde\"\] }**

**sqlx = { version = \"0.8\", features = \[\"runtime-tokio\",
\"postgres\", \"uuid\", \"chrono\", \"json\"\] }**

**tokio = { version = \"1\", features = \[\"macros\",
\"rt-multi-thread\"\] }**

**reqwest = { version = \"0.12\", features = \[\"json\",
\"rustls-tls\"\] }**

**thiserror = \"1\"**

## 7.3 Rust server (single file, complete)

**use actix_web::{web, App, HttpRequest, HttpResponse, HttpServer,
Responder};**

**use chrono::{DateTime, Utc};**

**use serde::{Deserialize, Serialize};**

**use serde_json::{json, Value};**

**use sqlx::{PgPool};**

**use uuid::Uuid;**

**#\[derive(Clone)\]**

**struct AppState {**

**db: PgPool,**

**n8n_base: String,**

**n8n_webhook_token: String, // X-LTW-Webhook-Token**

**automation_token: String, // X-LTW-Automation-Token**

**}**

**fn header(req: &HttpRequest, name: &str) -\> &str {**

**req.headers().get(name).and_then(\|v\|
v.to_str().ok()).unwrap_or(\"\")**

**}**

**fn require_token(req: &HttpRequest, expected: &str) -\> Result\<(),
HttpResponse\> {**

**let got = header(req, \"X-LTW-Automation-Token\");**

**if got == expected {**

**Ok(())**

**} else {**

**Err(HttpResponse::Unauthorized().json(json!({**

**\"ok\": false,**

**\"error\": \"missing_or_invalid_automation_token\"**

**})))**

**}**

**}**

**#\[derive(Debug, Deserialize)\]**

**struct ExecuteMeta {**

**version: String,**

**request_id: Uuid,**

**idempotency_key: String,**

**sent_at: DateTime\<Utc\>,**

**tenant_id: String,**

**trace_id: Option\<String\>,**

**actor: Value,**

**}**

**#\[derive(Debug, Deserialize)\]**

**struct ExecuteJob {**

**#\[serde(rename=\"type\")\]**

**job_type: String, // \"automation.execute\"**

**workflow: String,**

**mode: String,**

**priority: Option\<String\>,**

**timeout_ms: Option\<i64\>,**

**}**

**#\[derive(Debug, Deserialize)\]**

**struct ExecuteReq {**

**meta: ExecuteMeta,**

**job: ExecuteJob,**

**data: Value,**

**}**

**#\[derive(Debug, Deserialize)\]**

**struct JobEvent {**

**request_id: Uuid,**

**execution_id: Option\<String\>,**

**at: DateTime\<Utc\>,**

**event: String,**

**severity: String,**

**summary: Option\<String\>,**

**details: Value,**

**}**

**#\[derive(Debug, Deserialize)\]**

**struct ApprovalCreate {**

**approval_id: String,**

**request_id: Uuid,**

**resume_url: String,**

**proposed_actions: Vec\<ToolOp\>,**

**}**

**#\[derive(Debug, Deserialize)\]**

**struct ApprovalDecision {**

**decision: String, // approved\|denied**

**comment: Option\<String\>,**

**}**

**#\[derive(Debug, Deserialize, Serialize, Clone)\]**

**struct ToolOp {**

**op: String,**

**args: Value,**

**}**

**#\[derive(Debug, Deserialize)\]**

**struct BatchReq {**

**request_id: Uuid,**

**ops: Vec\<ToolOp\>,**

**}**

**#\[derive(Debug, Serialize)\]**

**struct BatchRespItem {**

**op: String,**

**ok: bool,**

**data: Option\<Value\>,**

**error: Option\<String\>,**

**}**

**#\[derive(Debug, Serialize)\]**

**struct BatchResp {**

**ok: bool,**

**results: Vec\<BatchRespItem\>,**

**}**

**// \-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\--**

**// Dashboard -\> Rust: execute (optional, but recommended)**

**// This calls n8n /webhook/ltw/v1/execute and stores idempotency.**

**// \-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\--**

**async fn dashboard_execute(**

**state: web::Data\<AppState\>,**

**body: web::Json\<ExecuteReq\>,**

**) -\> impl Responder {**

**// Validate minimal (you can expand)**

**if body.meta.version != \"1.0\" \|\| body.job.job_type !=
\"automation.execute\" {**

**return HttpResponse::BadRequest().json(json!({ \"ok\": false,
\"error\": \"bad_request\" }));**

**}**

**// Idempotency check**

**let existing = sqlx::query!(**

**r#\"**

**select response**

**from automation_idempotency**

**where tenant_id = \$1 and workflow = \$2 and idempotency_key = \$3**

**\"#,**

**body.meta.tenant_id,**

**body.job.workflow,**

**body.meta.idempotency_key**

**)**

**.fetch_optional(&state.db)**

**.await**

**.ok()**

**.flatten();**

**if let Some(row) = existing {**

**return HttpResponse::Ok().json(json!({**

**\"ok\": true,**

**\"idempotent\": true,**

**\"response\": row.response**

**}));**

**}**

**// Call n8n**

**let url = format!(\"{}/webhook/ltw/v1/execute\",
state.n8n_base.trim_end_matches(\'/\'));**

**let client = reqwest::Client::new();**

**let resp = client**

**.post(url)**

**.header(\"X-LTW-Webhook-Token\", &state.n8n_webhook_token)**

**.json(&\*body)**

**.send()**

**.await;**

**let (status, resp_json) = match resp {**

**Ok(r) =\> {**

**let st = r.status().as_u16();**

**let js =
r.json::\<Value\>().await.unwrap_or(json!({\"ok\":false,\"error\":\"bad_json\"}));**

**(st, js)**

**}**

**Err(\_) =\> (502,
json!({\"ok\":false,\"error\":\"n8n_unreachable\"})),**

**};**

**// Persist idempotency**

**let \_ = sqlx::query!(**

**r#\"**

**insert into automation_idempotency (tenant_id, workflow,
idempotency_key, request_id, response)**

**values (\$1,\$2,\$3,\$4,\$5)**

**\"#,**

**body.meta.tenant_id,**

**body.job.workflow,**

**body.meta.idempotency_key,**

**body.meta.request_id,**

**resp_json**

**)**

**.execute(&state.db)**

**.await;**

**HttpResponse::Ok().json(json!({**

**\"ok\": true,**

**\"n8n_status\": status,**

**\"response\": resp_json**

**}))**

**}**

**// \-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\--**

**// n8n -\> Rust: job events**

**// \-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\--**

**async fn post_job_event(**

**state: web::Data\<AppState\>,**

**req: HttpRequest,**

**path: web::Path\<Uuid\>,**

**body: web::Json\<JobEvent\>,**

**) -\> impl Responder {**

**if let Err(r) = require_token(&req, &state.automation_token) { return
r; }**

**let request_id = path.into_inner();**

**if request_id != body.request_id {**

**return HttpResponse::BadRequest().json(json!({ \"ok\": false,
\"error\": \"request_id_mismatch\" }));**

**}**

**let \_ = sqlx::query!(**

**r#\"**

**insert into automation_job_events (request_id, execution_id, at,
event, severity, summary, details)**

**values (\$1,\$2,\$3,\$4,\$5,\$6,\$7)**

**\"#,**

**body.request_id,**

**body.execution_id,**

**body.at,**

**body.event,**

**body.severity,**

**body.summary,**

**body.details**

**)**

**.execute(&state.db)**

**.await;**

**HttpResponse::Ok().json(json!({ \"ok\": true }))**

**}**

**// \-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\--**

**// n8n -\> Rust: store approvals (recommended helper)**

**// \-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\--**

**async fn create_approval(**

**state: web::Data\<AppState\>,**

**req: HttpRequest,**

**body: web::Json\<ApprovalCreate\>,**

**) -\> impl Responder {**

**if let Err(r) = require_token(&req, &state.automation_token) { return
r; }**

**let proposed_json =
serde_json::to_value(&body.proposed_actions).unwrap_or(json!(\[\]));**

**let \_ = sqlx::query!(**

**r#\"**

**insert into approvals (approval_id, request_id, resume_url,
proposed_actions)**

**values (\$1,\$2,\$3,\$4)**

**on conflict (approval_id) do update**

**set resume_url = excluded.resume_url,**

**proposed_actions = excluded.proposed_actions**

**\"#,**

**body.approval_id,**

**body.request_id,**

**body.resume_url,**

**proposed_json**

**)**

**.execute(&state.db)**

**.await;**

**HttpResponse::Ok().json(json!({ \"ok\": true }))**

**}**

**// \-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\--**

**// Dashboard -\> Rust: decide approval (resume n8n)**

**// \-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\--**

**async fn decide_approval(**

**state: web::Data\<AppState\>,**

**approval_id: web::Path\<String\>,**

**body: web::Json\<ApprovalDecision\>,**

**) -\> impl Responder {**

**let approval_id = approval_id.into_inner();**

**let rec = sqlx::query!(**

**r#\"select resume_url from approvals where approval_id = \$1\"#,**

**approval_id**

**)**

**.fetch_optional(&state.db)**

**.await**

**.ok()**

**.flatten();**

**let Some(row) = rec else {**

**return HttpResponse::NotFound().json(json!({ \"ok\": false, \"error\":
\"approval_not_found\" }));**

**};**

**// mark decided**

**let \_ = sqlx::query!(**

**r#\"**

**update approvals set decision = \$2, decided_at = now()**

**where approval_id = \$1**

**\"#,**

**approval_id,**

**body.decision**

**)**

**.execute(&state.db)**

**.await;**

**// resume n8n**

**let client = reqwest::Client::new();**

**let resp = client**

**.post(row.resume_url)**

**.json(&json!({**

**\"decision\": body.decision,**

**\"comment\": body.comment**

**}))**

**.send()**

**.await;**

**match resp {**

**Ok(r) =\> HttpResponse::Ok().json(json!({ \"ok\": true, \"resumed\":
true, \"http\": r.status().as_u16() })),**

**Err(\_) =\> HttpResponse::BadGateway().json(json!({ \"ok\": false,
\"error\": \"resume_call_failed\" })),**

**}**

**}**

**// \-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\--**

**// Tool allow-list + approval enforcement**

**// \-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\-\--**

**fn is_write_op(op: &str) -\> bool {**

**matches!(op,**

**\"ltw.create_work_order\" \|**

**\"ltw.notify_tech\" \|**

**\"ltw.set_machine_tag\" \|**

**\"ltw.schedule_maintenance\"**

**)**

**}**

**fn is_allowed_op(op: &str) -\> bool {**

**matches!(op,**

**\"ltw.get_machine_context\" \|**

**\"ltw.list_recent_faults\" \|**

**\"ltw.lookup_parts\" \|**

**\"ltw.create_work_order\" \|**

**\"ltw.notify_tech\" \|**

**\"ltw.set_machine_tag\" \|**

**\"ltw.schedule_maintenance\"**

**)**

**}**

**async fn require_approved_approval(**

**db: &PgPool,**

**approval_id: &str,**

**) -\> Result\<(), String\> {**

**let rec = sqlx::query!(**

**r#\"select decision from approvals where approval_id = \$1\"#,**

**approval_id**

**)**

**.fetch_optional(db)**

**.await**

**.map_err(\|\_\| \"db_error\".to_string())?**

**.ok_or_else(\|\| \"approval_not_found\".to_string())?;**

**if rec.decision == \"approved\" {**

**Ok(())**

**} else {**

**Err(format!(\"approval_not_approved: {}\", rec.decision))**

**}**

**}**

**async fn audit_tool(db: &PgPool, request_id: Uuid, approval_id:
Option\<&str\>, op: &str, ok: bool, details: Value) {**

**let \_ = sqlx::query!(**

**r#\"insert into tool_audit (request_id, approval_id, op, ok, details)
values (\$1,\$2,\$3,\$4,\$5)\"#,**

**request_id,**

**approval_id,**

**op,**

**ok,**

**details**

**)**

**.execute(db)**

**.await;**

**}**

**// Tool handlers (replace internals with your real logic)**

**async fn handle_tool(op: &str, args: &Value) -\> Result\<Value,
String\> {**

**match op {**

**\"ltw.get_machine_context\" =\> Ok(json!({\"context\": args})),**

**\"ltw.list_recent_faults\" =\> Ok(json!({\"faults\": \[\], \"input\":
args})),**

**\"ltw.lookup_parts\" =\> Ok(json!({\"parts\": \[\], \"input\":
args})),**

**\"ltw.create_work_order\" =\> Ok(json!({\"work_order_id\":
Uuid::new_v4(), \"status\":\"open\"})),**

**\"ltw.notify_tech\" =\> Ok(json!({\"queued\": true})),**

**\"ltw.set_machine_tag\" =\> Ok(json!({\"updated\": true})),**

**\"ltw.schedule_maintenance\" =\> Ok(json!({\"scheduled\": true})),**

**\_ =\> Err(\"unknown_op\".to_string())**

**}**

**}**

**// n8n -\> Rust: execute_batch**

**async fn execute_batch(**

**state: web::Data\<AppState\>,**

**req: HttpRequest,**

**body: web::Json\<BatchReq\>,**

**) -\> impl Responder {**

**if let Err(r) = require_token(&req, &state.automation_token) { return
r; }**

**if body.ops.is_empty() \|\| body.ops.len() \> 25 {**

**return HttpResponse::BadRequest().json(json!({ \"ok\": false,
\"error\": \"bad_ops_length\" }));**

**}**

**// Validate allow-list**

**for op in &body.ops {**

**if !is_allowed_op(&op.op) {**

**return HttpResponse::BadRequest().json(json!({ \"ok\": false,
\"error\": \"op_not_allowed\", \"op\": op.op }));**

**}**

**}**

**// If any write op exists, require approval id header AND
approval=approved**

**let any_write = body.ops.iter().any(\|o\| is_write_op(&o.op));**

**let approval_id_hdr = header(&req, \"X-LTW-Approval-Id\");**

**let approval_id = if any_write {**

**if approval_id_hdr.is_empty() {**

**return HttpResponse::Forbidden().json(json!({ \"ok\": false,
\"error\": \"missing_approval_id\" }));**

**}**

**match require_approved_approval(&state.db, approval_id_hdr).await {**

**Ok(\_) =\> Some(approval_id_hdr.to_string()),**

**Err(e) =\> return HttpResponse::Forbidden().json(json!({ \"ok\":
false, \"error\": e })),**

**}**

**} else {**

**None**

**};**

**let mut results = Vec::with_capacity(body.ops.len());**

**for op in &body.ops {**

**let res = handle_tool(&op.op, &op.args).await;**

**match res {**

**Ok(data) =\> {**

**audit_tool(&state.db, body.request_id, approval_id.as_deref(), &op.op,
true, json!({\"args\": op.args, \"data\": data})).await;**

**results.push(BatchRespItem { op: op.op.clone(), ok: true, data:
Some(data), error: None });**

**}**

**Err(err) =\> {**

**audit_tool(&state.db, body.request_id, approval_id.as_deref(), &op.op,
false, json!({\"args\": op.args, \"error\": err})).await;**

**results.push(BatchRespItem { op: op.op.clone(), ok: false, data: None,
error: Some(err) });**

**}**

**}**

**}**

**let ok = results.iter().all(\|r\| r.ok);**

**HttpResponse::Ok().json(BatchResp { ok, results })**

**}**

**#\[actix_web::main\]**

**async fn main() -\> std::io::Result\<()\> {**

**let db_url = std::env::var(\"DATABASE_URL\").expect(\"DATABASE_URL
missing\");**

**let n8n_base = std::env::var(\"N8N_BASE\").expect(\"N8N_BASE missing
(e.g. http://127.0.0.1:5678)\");**

**let n8n_webhook_token =
std::env::var(\"LTW_WEBHOOK_TOKEN\").expect(\"LTW_WEBHOOK_TOKEN
missing\");**

**let automation_token =
std::env::var(\"LTW_AUTOMATION_TOKEN\").expect(\"LTW_AUTOMATION_TOKEN
missing\");**

**let db = PgPool::connect(&db_url).await.expect(\"db connect
failed\");**

**let state = web::Data::new(AppState { db, n8n_base, n8n_webhook_token,
automation_token });**

**HttpServer::new(move \|\| {**

**App::new()**

**.app_data(state.clone())**

**// optional: dashboard triggers -\> rust -\> n8n**

**.route(\"/api/automation/v1/execute\",
web::post().to(dashboard_execute))**

**// n8n callbacks**

**.route(\"/api/automation/v1/jobs/{request_id}/events\",
web::post().to(post_job_event))**

**.route(\"/api/automation/v1/approvals\",
web::post().to(create_approval))**

**// dashboard decision -\> resume n8n**

**.route(\"/api/automation/v1/approvals/{approval_id}\",
web::post().to(decide_approval))**

**// tools**

**.route(\"/api/tools/v1/execute_batch\",
web::post().to(execute_batch))**

**})**

**.bind((\"0.0.0.0\", 8081))?**

**.run()**

**.await**

**}**

# 8) n8n tool node definitions (fixed-host) you should create

**Even though you'll likely use execute_batch for write ops, you can
still provide read-only tools to the agent for better context:**

### Tool: ltw.get_machine_context

**HTTP Request Tool node:**

-   **Method: POST**

-   **URL: https://\<RUST_API\>/api/tools/v1/get_machine_context (or a
    dedicated endpoint if you add one)**

-   **Headers: X-LTW-Automation-Token**

-   **Body:**

**{ \"machine_id\": \"{{ \$fromAI(\'machine_id\') }}\" }**

### Tool: ltw.list_recent_faults

**Body:**

**{ \"machine_id\": \"{{ \$fromAI(\'machine_id\') }}\", \"limit\": \"{{
\$fromAI(\'limit\') }}\" }**

### Tool: ltw.lookup_parts

**Body:**

**{ \"query\": \"{{ \$fromAI(\'query\') }}\" }**

**Do not connect write tools directly unless you're using HITL; for
dashboard approvals, the agent plans them and execute_batch executes
them after approval.**

# 9) Curl verification (complete)

## 9.1 Verify Rust → n8n execute (direct to n8n)

**curl -sS -D- \\**

**-H \"Content-Type: application/json\" \\**

**-H \"X-LTW-Webhook-Token: \$LTW_WEBHOOK_TOKEN\" \\**

**-X POST \"https://\<N8N_BASE\>/webhook/ltw/v1/execute\" \\**

**\--data \'{**

**\"meta\": {**

**\"version\": \"1.0\",**

**\"request_id\": \"9f7b3cfe-64cc-4c1a-8a72-9da1de6d6d7a\",**

**\"idempotency_key\": \"triage-W5250S-03-1738195200\",**

**\"sent_at\": \"2026-01-31T00:00:00Z\",**

**\"tenant_id\": \"laundrytechwash\",**

**\"trace_id\": \"trace-1\",**

**\"actor\": { \"type\": \"service\", \"id\": \"dashboard-api\" }**

**},**

**\"job\": { \"type\": \"automation.execute\", \"workflow\":
\"alerts.triage.v1\", \"mode\": \"async\", \"priority\": \"high\",
\"timeout_ms\": 120000 },**

**\"data\": { \"machine_id\": \"W5250S-03\", \"fault_code\": \"E17\",
\"observed_at\": \"2026-01-31T00:00:00Z\" }**

**}\'**

## 9.2 Verify n8n → Rust event callback

**In n8n, your "emit accepted event" node should call:**

-   **POST /api/automation/v1/jobs/\<request_id\>/events\
    with header:**

-   **X-LTW-Automation-Token: \$LTW_AUTOMATION_TOKEN**

## 9.3 Verify dashboard approval resumes n8n

**After Rust receives/stores approval_id + resume_url:**

**curl -sS -X POST
\"https://\<RUST_API\>/api/automation/v1/approvals/appr-123\" \\**

**-H \"Content-Type: application/json\" \\**

**\--data \'{\"decision\":\"approved\",\"comment\":\"ok\"}\'**

## 9.4 Verify execute_batch (write ops require approval id)

**curl -sS -X POST \"https://\<RUST_API\>/api/tools/v1/execute_batch\"
\\**

**-H \"Content-Type: application/json\" \\**

**-H \"X-LTW-Automation-Token: \$LTW_AUTOMATION_TOKEN\" \\**

**-H \"X-LTW-Approval-Id: appr-123\" \\**

**\--data \'{**

**\"request_id\": \"9f7b3cfe-64cc-4c1a-8a72-9da1de6d6d7a\",**

**\"ops\": \[**

**{ \"op\": \"ltw.create_work_order\", \"args\": {
\"machine_id\":\"W5250S-03\", \"reason\":\"E17 recurring\",
\"priority\":\"high\" } },**

**{ \"op\": \"ltw.notify_tech\", \"args\": { \"team\":\"maintenance\",
\"priority\":\"high\", \"message\":\"Inspect inlet filter/valve.\" } }**

**\]**

**}\'**

# 10) Done definition (you're fully complete when)

1.  **Rust can call n8n /execute and receives 202 ACK**

2.  **n8n posts accepted/started/\... events to Rust successfully**

3.  **approval_required contains approval_id + resume_url +
    proposed_actions**

4.  **dashboard decision resumes n8n and the flow continues**

5.  **execute_batch rejects:**

    -   **unknown ops**

    -   **write ops without X-LTW-Approval-Id**

    -   **approvals not marked approved**

6.  **tool_audit table shows every tool op with request_id + approval_id
    (when relevant)**

**===================================================================================**

**===================================================================================**

**===================================================================================**
