# Phase Update Template (Before/After)

Use this template to keep the troubleshooting process in sync across interruptions and agent handoffs.

## Phase Name

**Date:** YYYY-MM-DD  
**Owner:** (human/agent)  
**Status:** NOT STARTED | IN PROGRESS | DONE | BLOCKED

### Before

- Current `HEAD`:
- Current branch:
- Server state (running/not running):
- UI state (renders/frozen):
- Repro URL used (example `/?safe=1`):
- Evidence files:
  - `logs/client_diag.log`:
  - `logs/server.log`:

### Plan For This Phase

- Intended change:
- Files expected to change:
- How success will be measured:
- How failure will be rolled back:

### Actions Taken

- Commands executed:
- Code changes made:
- Notes:

### After

- UI result:
- Error rate result (from `logs/client_diag.log`):
- Server log result (tail highlights):
- Tests run (commands + result):

### Next Phase

- Next action:
- Who/what is blocked:

