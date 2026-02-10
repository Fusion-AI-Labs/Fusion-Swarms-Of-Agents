# Implementation Plan - Fusion Swarms Automation Integration

## Goal Description
Integrate `n8n` automation capabilities into the Fusion Swarms (Python) backend.
This "native integration" ports the logic from the Rust-based `Clawdbot` directly into `python/api/` modules.

## User Review Required
> [!IMPORTANT]
> - **Architecture**: We are porting Rust `actix-web` logic to Python `Flask`.
> - **Authentication**: We will use the existing `ApiHandler` patterns.
> - **Rebranding**: All tokens and headers will use `X-Fusion-*` instead of `X-LTW-*`.

## Proposed Changes

### Phase 1: Preparation
#### [backup]
- Create full backup of current state to `../0_Fusion_Swarms_Of_Agents_BACKUP`.
- Create and active `venv`.

### Phase 2: Core Infrastructure
#### [NEW] [python/api/automation.py](file:///run/media/blackarch/My_System_Backup/0_Fusion_Swarms_Of_Agents/python/api/automation.py)
- **Porting**: `HttpServer` routes / `dashboard_execute`.
- **Endpoints**:
    - `POST /automation/v1/execute` (Trigger n8n workflow).
    - `POST /automation/v1/jobs/{request_id}/events` (Receive n8n events).
    - `POST /automation/v1/approvals` (Create approval request).
    - `POST /automation/v1/approvals/{id}` (Approve/Reject).

#### [MODIFY] [run_ui.py](file:///run/media/blackarch/My_System_Backup/0_Fusion_Swarms_Of_Agents/run_ui.py)
- Register `AutomationAPI` handler.
- Ensure `CORS` allows n8n webhook origin.

### Phase 3: Tool Execution
#### [NEW] [python/api/tools_batch.py](file:///run/media/blackarch/My_System_Backup/0_Fusion_Swarms_Of_Agents/python/api/tools_batch.py)
- **Porting**: `/api/tools/v1/execute_batch`.
- **Logic**:
    - Receive batch of tool calls.
    - Check for `request_id` and `approval_id`.
    - Execute tools (delegating to existing tool logic).
    - Log audit trail.

### Phase 4: n8n Integration Logic
#### [NEW] [python/helpers/n8n.py](file:///run/media/blackarch/My_System_Backup/0_Fusion_Swarms_Of_Agents/python/helpers/n8n.py)
- Helper class to format and send webhooks to n8n.
- Replaces Rust `reqwest` client logic.

## Verification Plan

### Automated Tests
- **Endpoint Availability**: `curl -I http://localhost:5000/automation/v1/execute`.
- **Mock Workflow**: Trigger a local test event and verify it hits the `events` endpoint.

### Manual Verification
- **Rebranding**: Confirm headers are `X-Fusion-Automation-Token`.
- **Functionality**: Send a dummy approval and verify state change.
