from gradio_client import Client
import time
import os
import sys

try:
    client = Client("Wan-AI/Wan2.1")
    prompt = "Professional wildlife cinematography of two majestic rams bucking and locking horns on a rocky mountain peak during sunset, high resolution, 4K, photorealistic, cinematic lighting, sharp focus."
    size = "1280*720"

    print(f"Triggering generation on Wan2.1 with prompt: {prompt}")
    # predict(prompt, size, watermark_wan, seed, api_name="/t2v_generation_async")
    res = client.predict(prompt, size, False, -1, api_name="/t2v_generation_async")
    print(f"Generation started. Estimated wait: {res[1]} seconds.")

    # Poll for status
    max_retries = 120 # Long timeout for video generation
    for i in range(max_retries):
        time.sleep(15)
        # predict(api_name="/status_refresh") -> (generated_video, cost_timesecs, estimated_waiting_timesecs, progress)
        status = client.predict(api_name="/status_refresh")
        video_info = status[0]
        progress = status[3] if len(status) > 3 else "Unknown"
        
        if video_info and isinstance(video_info, dict) and video_info.get('video'):
            video_path = video_info['video']
            print(f"\nSuccess! Video generated at: {video_path}")
            # Copy to local directory
            import shutil
            shutil.copy(video_path, "raw_video_wan.mp4")
            sys.exit(0)
        else:
            print(f"Progress: {progress}%... ", end='', flush=True)
    
    print("\nGeneration timed out.")
    sys.exit(1)
except Exception as e:
    print(f"\nAn error occurred: {e}")
    sys.exit(1)
