import sys
from huggingface_hub import HfApi
from gradio_client import Client

api = HfApi()
spaces_to_check = ["Wan-AI/Wan2.1", "zai-org/CogVideoX-5B-Space", "VideoSys/CogVideoX", "Smart44/HunyuanVideo"]

for space_id in spaces_to_check:
    print(f"--- Checking {space_id} ---")
    try:
        # Check space status first
        space_info = api.space_info(space_id)
        print(f"Status: {space_info.stage}")
        if space_info.stage != 'RUNNING':
            print("Skipping as it is not running.")
            continue
        
        client = Client(space_id)
        # client.view_api() sometimes doesn't print to stdout in all environments
        # Let's list the endpoints manually
        print("Endpoints:")
        for d in client.endpoints:
            print(f" - {d}")
    except Exception as e:
        print(f"Failed to check {space_id}: {e}")

