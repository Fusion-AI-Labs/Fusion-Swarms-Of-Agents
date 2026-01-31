from gradio_client import Client
import time
import os
import sys

try:
    client = Client("Wan-AI/Wan2.1")
    prompt = "Professional wildlife cinematography of two majestic rams bucking and locking horns on a rocky mountain peak during sunset, high resolution, 4K, photorealistic, cinematic lighting."
    size = "1280*720"

    print("Triggering generation...")
    res = client.predict(prompt, size, False, -1, api_name="/t2v_generation_async")
    print(f"Generation started. Estimated wait: {res[1]} seconds.")

    max_retries = 60
    for i in range(max_retries):
        time.sleep(15)
        status = client.predict(api_name="/status_refresh")
        video_info = status[0]
        progress = status[3]
        
        if video_info and isinstance(video_info, dict) and video_info.get('video'):
            video_path = video_info['video']
            print(f"\nVideo completed: {video_path}")
            os.system(f"cp {video_path} raw_video.mp4")
            sys.exit(0)
        else:
            print(f"Progress: {progress}%... ", end='', flush=True)
    
    print("\nTimed out waiting for video.")
    sys.exit(1)
except Exception as e:
    print(f"Error: {e}")
    sys.exit(1)
