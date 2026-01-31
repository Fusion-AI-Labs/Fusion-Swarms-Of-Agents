# TOOLS.md - Available Tools Reference

## File Operations (via Rust Core)
| Tool | Description |
|------|-------------|
| `file_read` | Read file with line numbers and range support |
| `file_write` | Write/create files with directory creation |
| `file_edit` | Exact-match string replacement |
| `list_dir` | Directory tree listing |
| `glob` | Pattern-based file discovery |
| `grep_file` | Find files matching regex |
| `grep_content` | Search content with line numbers |

## Process Operations
| Tool | Description |
|------|-------------|
| `bash` | Execute shell commands with timeout |
| `spawn_process` | Start background processes |
| `kill_process` | Terminate processes by PID |
| `process_status` | Check process running state |

## Browser Operations
| Tool | Description |
|------|-------------|
| `browser_agent` | High-level browser automation |
| `browser_tools` | Low-level Playwright operations |

## Agent Operations
| Tool | Description |
|------|-------------|
| `call_subordinate` | Delegate to subordinate agent |
| `spawn_subagent` | Spawn specialized subagent |

## Git Operations
| Tool | Description |
|------|-------------|
| `git_status` | Current repository state |
| `git_diff` | View changes |
| `git_commit` | Create commits |
| `git_checkpoint` | Create named checkpoints |

## Subagent Types
| Type | Role |
|------|------|
| `verifier` | Lint, type-check, security scan, test |
| `explorer` | Codebase mapping, dependency analysis |
| `code_reviewer` | Diff review, security audit |
| `browser` | Navigation, scraping, form filling |
