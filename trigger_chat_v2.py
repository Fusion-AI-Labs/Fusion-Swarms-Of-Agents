
import requests
import json
import uuid
import time

url = "http://localhost:9009/message_async"
payload = {
    "text": "Hello! Please use the web search tool to find the current time in London.",
    "context": "debug_session_" + str(int(time.time())),
    "message_id": str(uuid.uuid4())
}
headers = {
    "Content-Type": "application/json"
}

try:
    print(f"Sending request to {url}...")
    response = requests.post(url, json=payload, headers=headers)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text}")
except Exception as e:
    print(f"Error: {e}")
