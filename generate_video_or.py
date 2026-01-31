import requests
import time
import os
import sys

api_key = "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"
prompt = "Two majestic mountain rams charging at each other on a rocky cliffside, diving and bucking their horns with immense force, slow motion impact, 4k resolution, cinematic lighting, 16:9 aspect ratio."

try:
    response = requests.post(
        url="https://openrouter.ai/api/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model": "minimax/video-01",
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        }
    )
    
    res_json = response.json()
    if "error" in res_json:
        print(f"Error: {res_json['error']}")
        sys.exit(1)
        
    # Note: For video models, OpenRouter might return a URL in the response or a task ID.
    # Checking the response structure for video content.
    print(f"Response: {res_json}")
    
    # If the model directly returns a URL (common for some video integrations on OR)
    content = res_json['choices'][0]['message']['content']
    print(f"Content: {content}")

except Exception as e:
    print(f"Exception: {e}")
    sys.exit(1)
