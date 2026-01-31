from gradio_client import Client
import shutil
import sys

try:
    client = Client("Smart44/HunyuanVideo")
    prompt = "Professional cinematic wildlife footage of two majestic rams bucking and locking horns on a rocky mountain peak during sunset, high resolution, photorealistic, slow motion, cinematic lighting."
    
    print(f"Triggering HunyuanVideo generation...")
    # predict(param_0, param_1, param_2, param_3, param_4, param_5, param_6, param_7, api_name="/lambda")
    # param_0: prompt, param_1: res, param_2: steps, param_3: seed, ...
    result = client.predict(
        prompt,
        "1280x720",
        "129",
        -1,    # seed
        5,     # param_4 (default)
        1.0,   # param_5 (default)
        7.0,   # param_6 (default)
        6.0,   # param_7 (default)
        api_name="/lambda"
    )

    video_path = result['video']
    print(f"Success! Video generated at: {video_path}")
    shutil.copy(video_path, "raw_video_hunyuan.mp4")

except Exception as e:
    print(f"Error during generation: {e}")
    sys.exit(1)
