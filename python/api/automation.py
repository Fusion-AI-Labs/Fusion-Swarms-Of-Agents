import flask
from flask import request, jsonify
import uuid
import datetime
import threading
import logging
import requests
from typing import Dict, Any, Optional

# Global in-memory state for approvals (MockDB for now, as per Rust impl)
# In a real persistence layer, this would be SQLite/Postgres.
_APPROVALS: Dict[str, Dict[str, Any]] = {}
_JOBS: Dict[str, Dict[str, Any]] = {}

class AutomationAPI:
    def __init__(self, app: flask.Flask):
        self.app = app
        self.register_routes()
        self.logger = logging.getLogger("FusionAutomation")

    def register_routes(self):
        # Trigger Workflow: Dashboard -> n8n
        self.app.route('/automation/v1/execute', methods=['POST'])(self.dashboard_execute)
        
        # Job Events: n8n -> Dashboard
        self.app.route('/automation/v1/jobs/<request_id>/events', methods=['POST'])(self.post_job_event)
        
        # Approvals: n8n -> Dashboard (Request Approval)
        self.app.route('/automation/v1/approvals', methods=['POST'])(self.create_approval)
        
        # Approvals: Dashboard -> n8n (Decide Approval)
        self.app.route('/automation/v1/approvals/<approval_id>', methods=['POST'])(self.decide_approval)

    def dashboard_execute(self):
        """
        Triggers an automation workflow on n8n.
        Expected Body: { "workflow": "name", "data": {...} }
        """
        try:
            payload = request.json
            workflow_name = payload.get("workflow")
            data = payload.get("data", {})
            
            request_id = str(uuid.uuid4())
            
            # Construct the payload for n8n webhook
            n8n_payload = {
                "meta": {
                    "version": "1.0",
                    "request_id": request_id,
                    "sent_at": datetime.datetime.now(datetime.UTC).isoformat().replace("+00:00", "Z"),
                    "actor": { "type": "service", "id": "dashboard-api" }
                },
                "job": {
                    "type": "automation.execute",
                    "workflow": workflow_name,
                    "priority": "high"
                },
                "data": data
            }
            
            # Send to n8n
            from python.helpers.n8n import N8NClient
            client = N8NClient()
            # Assuming the webhook path in n8n is 'fusion/v1/execute' or configured via env
            # For now, we hardcode the path suffix consistent with docs but rebranded
            webhook_path = "fusion/v1/execute" 
            
            success, result = client.trigger_workflow(webhook_path, n8n_payload)
            
            if not success:
                 self.logger.error(f"n8n Trigger Failed: {result}")
                 return jsonify({"status": "error", "message": "Failed to trigger upstream automation", "details": result}), 502
            
            self.logger.info(f"Triggered workflow {workflow_name} [ID: {request_id}]")
            
            return jsonify({
                "status": "success", 
                "message": "Workflow triggered", 
                "request_id": request_id,
                "upstream": result
            }), 202
            
        except Exception as e:
            self.logger.error(f"Error executing workflow: {e}")
            return jsonify({"status": "error", "message": str(e)}), 500

    def post_job_event(self, request_id):
        """
        Receives event updates from n8n for a specific job.
        Header: X-Fusion-Automation-Token
        """
        # simplified auth check
        token = request.headers.get("X-Fusion-Automation-Token")
        # if token != sensitive_token: return 401
        
        event_data = request.json
        self.logger.info(f"Received Event for {request_id}: {event_data.get('type')}")
        
        # Update job state in memory
        if request_id not in _JOBS:
            _JOBS[request_id] = {"events": []}
        _JOBS[request_id]["events"].append(event_data)
        
        return jsonify({"status": "accepted"}), 202

    def create_approval(self):
        """
        n8n requests an approval from the dashboard.
        Body: { "request_id": "...", "resume_url": "...", "ops": [...] }
        """
        try:
            data = request.json
            approval_id = f"appr-{uuid.uuid4().hex[:8]}"
            
            approval_record = {
                "id": approval_id,
                "request_id": data.get("request_id"),
                "resume_url": data.get("resume_url"),
                "ops": data.get("ops", []),
                "status": "pending",
                "created_at": datetime.datetime.now(datetime.UTC).isoformat()
            }
            
            _APPROVALS[approval_id] = approval_record
            self.logger.info(f"Created Approval {approval_id} for Request {data.get('request_id')}")
            
            # In a real app, this would trigger a Notification via api_message.py
            
            return jsonify({"approval_id": approval_id, "status": "created"}), 201
            
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 500

    def decide_approval(self, approval_id):
        """
        Dashboard user approves or rejects the request.
        Body: { "decision": "approved" | "rejected", "comment": "..." }
        """
        if approval_id not in _APPROVALS:
            return jsonify({"status": "error", "message": "Approval not found"}), 404
            
        record = _APPROVALS[approval_id]
        if record["status"] != "pending":
             return jsonify({"status": "error", "message": "Approval already decided"}), 400
             
        decision = request.json.get("decision")
        if decision not in ["approved", "rejected"]:
             return jsonify({"status": "error", "message": "Invalid decision"}), 400
             
        record["status"] = decision
        record["decided_at"] = datetime.datetime.now(datetime.UTC).isoformat()

        self.logger.info(f"Approval {approval_id} decided: {decision}")

        # Resume Logic: Call the resume_url to notify n8n/workflow of decision
        resume_url = record.get("resume_url")
        if resume_url:
            try:
                response = requests.post(
                    resume_url,
                    json={"decision": decision, "approval_id": approval_id},
                    timeout=10
                )
                if response.status_code == 200:
                    self.logger.info(f"Successfully resumed workflow at {resume_url}")
                    record["resumed"] = True
                    record["resume_response"] = response.json()
                else:
                    self.logger.error(f"Resume failed: {response.status_code} {response.text}")
                    record["resumed"] = False
                    record["resume_error"] = f"HTTP {response.status_code}: {response.text}"
            except requests.exceptions.RequestException as e:
                self.logger.error(f"Failed to call resume_url {resume_url}: {e}")
                record["resumed"] = False
                record["resume_error"] = str(e)
        else:
            self.logger.warning(f"No resume_url provided for approval {approval_id}")
            record["resumed"] = False
            record["resume_error"] = "No resume_url"

        return jsonify({
            "status": "success",
            "decision": decision,
            "resumed": record.get("resumed", False),
            "resume_error": record.get("resume_error")
        }), 200
