from gradio_client import Client
import shutil
import os
import sys

try:
    client = Client("Wan-AI/Wan2.1")
    prompt = "Cinematic wildlife photography, two majestic mountain rams bucking and locking horns on a rocky peak, sunset light, 4k, hyper-realistic, slow motion."
    
    print("Submitting generation job to Wan2.1...")
    # Using predict for simplicity but wrapping in a better try-except
    # The previous timeout was at the script level; the space might still be processing
    result = client.predict(
        prompt=prompt,
        size="1280*720",
        watermark_wan=False,
        seed=-1,
        api_name="/t2v_generation_async"
    )
    
    # The async endpoint returns (cost, wait_time). We then need to poll /status_refresh
    print(f"Job accepted. Estimated wait: {result[1]}s. Polling status...")
    
    import time
    for i in range(100): # Poll for up to 25 minutes
        time.sleep(15)
        status = client.predict(api_name="/status_refresh")
        # status -> (generated_video, cost, wait, progress)
        video_info = status[0]
        progress = status[3] if len(status) > 3 else "..."
        
        if video_info and isinstance(video_info, dict) and video_info.get('video'):
            video_path = video_info['video']
            print(f"\nGeneration Success: {video_path}")
            shutil.copy(video_path, "raw_video_final.mp4")
            sys.exit(0)
        else:
            print(f"Progress: {progress}%", end='\r')

except Exception as e:
    print(f"Error: {e}")
    sys.exit(1)
