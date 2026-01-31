from gradio_client import Client
import sys

target_space = "Wan-AI/Wan2.1"
print(f"Inspecting {target_space}...")
try:
    client = Client(target_space)
    client.view_api()
except Exception as e:
    print(f"Error with {target_space}: {e}")
    print("Trying fallback: zai-org/CogVideoX-5B-Space")
    try:
        client = Client("zai-org/CogVideoX-5B-Space")
        client.view_api()
    except Exception as e2:
        print(f"Fallback failed: {e2}")
