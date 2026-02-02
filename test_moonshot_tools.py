
import sys
import os
import asyncio
from langchain_core.messages import HumanMessage

sys.path.append(os.getcwd())

from python.helpers import settings
import models

# Force enable web search to trigger the injection
def mock_get_settings():
    s = settings._read_settings_file() or {}
    s["moonshot_enable_web_search"] = True
    return s

settings.get_settings = mock_get_settings

async def main():
    print("Testing Moonshot with builtin_function tool...")
    
    # Use the configured model
    provider = "moonshot"
    model_name = "moonshot-v1-8k"
    
    try:
        model = models.get_chat_model(provider, model_name)
        print(f"Model kwargs tools: {model.kwargs.get('tools')}")
        
        msg = HumanMessage(content="What is the weather in Beijing?")
        await model.ainvoke([msg])
        print("Success!")
    except Exception as e:
        print(f"Caught expected error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())
