from gradio_client import Client
import sys

targets = ["Smart44/HunyuanVideo", "zai-org/CogVideoX-5B-Space"]
for target in targets:
    print(f"--- {target} ---")
    try:
        client = Client(target)
        client.view_api()
    except Exception as e:
        print(f"Error: {e}")
