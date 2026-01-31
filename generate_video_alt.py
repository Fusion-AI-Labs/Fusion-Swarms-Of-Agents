from gradio_client import Client
import time
import os
import sys
import shutil

try:
    # Using CogVideoX-5B-Space as it is robust
    client = Client("zai-org/CogVideoX-5B-Space")
    prompt = "Cinematic 4K wildlife footage of two massive rams bucking and colliding horns on a steep rocky mountain ridge, golden hour lighting, slow motion, hyper-realistic, 16:9 aspect ratio."
    
    print(f"Triggering generation on CogVideoX-5B with prompt: {prompt}")
    
    # Note: CogVideoX API often uses different parameters. 
    # Let's try the standard predict for this space based on common CogVideoX Gradio implementations
    # Usually: predict(prompt, seed, steps, cfg_scale, api_name="/generate")
    # We'll use a try-block to catch specific API signatures
    
    res = client.predict(
        prompt=prompt,
        seed=42,
        num_inference_steps=50,
        guidance_scale=7.0,
        api_name="/predict"
    )
    
    if isinstance(res, str) and res.endswith(('.mp4', '.webp')):
        video_path = res
    elif isinstance(res, (list, tuple)):
        video_path = res[0]
    else:
        print(f"Unexpected response format: {res}")
        sys.exit(1)

    print(f"\nSuccess! Video generated at: {video_path}")
    shutil.copy(video_path, "raw_video_alt.mp4")
    sys.exit(0)

except Exception as e:
    print(f"\nAn error occurred: {e}")
    sys.exit(1)
