# Fusion Swarms: Integration Blueprint

**Source:** Analyzed from `Fusion Swarms Of Agents_Automations.docx`
**Status:** In Progress (Phase 6 Logic Hardening)

## 1. Core Architecture Contract

### A. Components

- **Dashboard UI → Python API**: Triggers workflows.
- **Python API → n8n Webhook**: Sends `automation.execute` jobs.
- **n8n Workflow**: Orchestrates logic, uses AI Agents.
- **n8n → Python API**: Callbacks for Events, Approvals, and Tool Execution.

### B. Security Model (Non-Negotiable)

1. **Tokens**:
   - `X-Fusion-Webhook-Token`: Authenticates Python -> n8n.
   - `X-Fusion-Automation-Token`: Authenticates n8n -> Python.
2. **Write-Op Protection**:
   - All "Write" operations (e.g., `create_work_order`) **MUST** require a valid `X-Fusion-Approval-Id` header.
   - This acts as a "Second Lock" to prevent AI from executing risky actions without human approval.

## 2. API Endpoints (Rebranded)

### Trigger (Python -> n8n)

- **POST** `/webhook/fusion/v1/execute`
- **Payload**: Standardized `meta` + `job` + `data` envelope.

### Callbacks (n8n -> Python)

- **POST** `/automation/v1/jobs/{request_id}/events` (Status updates)
- **POST** `/automation/v1/approvals` (Request HITL approval)
- **POST** `/tools_batch` (Execute Agent Tools)

## 3. Tool Catalog

### A. Read-Only Tools (Safe)

*Can be called directly by Agent/n8n.*

1. **`fusion.get_machine_context`**: Get status of a specific machine.
2. **`fusion.list_recent_faults`**: History of errors.
3. **`fusion.lookup_parts`**: Inventory check.

### B. Write Tools (Risky)

*Requires `X-Fusion-Approval-Id`.*

1. **`fusion.create_work_order`**: Dispatch maintenance.
2. **`fusion.notify_tech`**: Send alert to team.
3. **`fusion.set_machine_tag`**: Tag machine state (e.g., "Out of Order").
4. **`fusion.schedule_maintenance`**: Book time slot.

## 4. Execution Workflow

1. **User** requests Action.
2. **Python** triggers n8n (`/execute`).
3. **n8n** runs AI Agent. Agent plans tools.
4. **n8n** sees "Write" tools? -> **Stops**. Sends `approval_required` event to Python.
5. **User** approves in Dashboard.
6. **Python** resumes n8n.
7. **n8n** calls `/tools_batch` WITH `approval_id`.
8. **Python** verifies ID + executes tools.

## 5. Verification Checklist

- [ ] `curl` reject write-op without approval (403 Forbidden).
- [ ] `curl` accept write-op with approval (200 OK).
- [ ] Audit Log contains `approval_id`.
