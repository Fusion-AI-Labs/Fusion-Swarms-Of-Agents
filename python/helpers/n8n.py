import requests
import os
import json
import logging
from python.helpers import dotenv

logger = logging.getLogger("FusionN8N")

class N8NClient:
    def __init__(self):
        self.base_url = dotenv.get_dotenv_value("N8N_BASE_URL") or "http://localhost:5678"
        self.webhook_token = dotenv.get_dotenv_value("FUSION_WEBHOOK_TOKEN") or "dev-token"

    def trigger_workflow(self, workflow, payload):
        """
        Triggers an n8n webhook.
        :param workflow: Name/ID of the workflow path component (e.g. 'ltw/v1/execute')
        :param payload: JSON dictionary to send
        """
        # Default webhook path structure based on docs example: 
        # https://<N8N_BASE>/webhook/ltw/v1/execute
        # workflow argument might override or be part of path.
        
        # Doc said: POST .../webhook/ltw/v1/execute
        endpoint = f"{self.base_url}/webhook/{workflow}"
        
        headers = {
            "Content-Type": "application/json",
            "X-Fusion-Webhook-Token": self.webhook_token
        }
        
        try:
            logger.info(f"Triggering n8n workflow at {endpoint}")
            response = requests.post(endpoint, json=payload, headers=headers, timeout=10)
            response.raise_for_status()
            logger.info(f"n8n Trigger Success: {response.status_code}")
            return True, response.json() if response.content else {}
        except Exception as e:
            logger.error(f"Failed to trigger n8n: {e}")
            return False, str(e)
