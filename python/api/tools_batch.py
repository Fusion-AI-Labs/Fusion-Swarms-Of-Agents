import flask
from flask import request, jsonify
from python.helpers.api import ApiHandler
from python.helpers.files import get_abs_path
from python.helpers import runtime
import logging
import importlib
import json

class ToolsBatchAPI(ApiHandler):
    def __init__(self, app: flask.Flask, lock):
        super().__init__(app, lock)
        self.logger = logging.getLogger("FusionTools")

    @staticmethod
    def get_methods():
        return ["POST"]

    @staticmethod
    def requires_csrf():
        return False

    @staticmethod
    def requires_auth():
        return False

    async def handle_request(self, request):
        if request.method == "POST":
            return self.execute_batch(request)
        return jsonify({"error": "Method Not Allowed"}), 405

    # Define Write Ops that require Explicit Approval
    WRITE_OPS = [
        "fusion.create_work_order",
        "fusion.notify_tech",
        "fusion.set_machine_tag",
        "fusion.schedule_maintenance"
    ]

    async def execute_batch(self, request):
        """
        Executes a batch of tool operations.
        Header: X-Fusion-Automation-Token
        Header: X-Fusion-Approval-Id (Required for Write Ops)
        """
        try:
            data = request.json
            ops = data.get("ops", [])
            request_id = data.get("request_id", str(uuid.uuid4()))
            
            # Extract Approval ID from headers (Security Requirement)
            approval_id = request.headers.get("X-Fusion-Approval-Id")
            
            results = []
            
            for op in ops:
                tool_name = op.get("op")
                args = op.get("args", {})
                
                # 1. Security Check: Write Ops REQUIRE Approval ID
                if tool_name in self.WRITE_OPS and not approval_id:
                     self.logger.warning(f"REJECTED: Write Op {tool_name} missing Approval ID. [Req: {request_id}]")
                     return jsonify({
                         "status": "error",
                         "message": f"Operation {tool_name} requires X-Fusion-Approval-Id header.",
                         "request_id": request_id
                     }), 403

                # 2. Execute (Mock/Simulated Logic based on Spec definitions)
                
                # --- READ TOOLS (Safe) ---
                if tool_name == "fusion.get_machine_context":
                    # Mock: Return status for W5250S-03 etc.
                    output = {"machine_id": args.get("machine_id", "UNKNOWN"), "status": "Error", "last_fault": "E17", "model": "Washer-500"}
                    
                elif tool_name == "fusion.list_recent_faults":
                    output = [
                        {"code": "E17", "at": "2026-01-30T10:00:00Z", "desc": "Inlet/Drain Error"},
                        {"code": "E17", "at": "2026-01-29T14:30:00Z", "desc": "Inlet/Drain Error"}
                    ]
                    
                elif tool_name == "fusion.lookup_parts":
                    output = [
                        {"part_id": "VLV-001", "name": "Inlet Valve", "stock": 4, "location": "Shelf-A1"},
                        {"part_id": "FLT-002", "name": "Drain Filter", "stock": 12, "location": "Shelf-B3"}
                    ]

                # --- WRITE TOOLS (Requires Approval) ---
                elif tool_name == "fusion.create_work_order":
                    output = f"Work Order Created: WO-{uuid.uuid4().hex[:6].upper()} for {args.get('machine_id')} (Reason: {args.get('reason')})"
                    
                elif tool_name == "fusion.notify_tech":
                    output = f"Tech Notified: {args.get('team')} alerted via SMS/Slack. Message: {args.get('message')}"

                elif tool_name == "fusion.set_machine_tag":
                    output = f"Machine {args.get('machine_id')} tagged as: {args.get('tag')}"

                elif tool_name == "fusion.schedule_maintenance":
                    output = f"Maintenance scheduled for {args.get('machine_id')} at {args.get('time_slot')}"

                # --- TEST/UNKNOWN ---
                elif tool_name == "test.tool":
                    output = "Mock Success"
                
                else:
                    output = "Unknown Tool"
                    self.logger.error(f"Unknown tool requested: {tool_name}")
                    return jsonify({"status": "error", "message": f"Unknown tool: {tool_name}"}), 400
                
                # 3. Audit Log (Includes Approval ID)
                log_entry = f"TOOL_AUDIT: {tool_name} | User: {request.remote_addr} | ReqID: {request_id} | ApprID: {approval_id or 'N/A'} | Args: {args} | Out: {output}"
                self.logger.info(log_entry)
                
                results.append({
                    "tool": tool_name,
                    "status": "executed",
                    "output": output
                })
            
            return jsonify({
                "status": "success",
                "request_id": request_id, 
                "results": results
            })

        except Exception as e:
            self.logger.error(f"Batch Execution Failed: {e}")
            return jsonify({"error": str(e)}), 500
