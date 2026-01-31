
import sys
import os
import json

# Add project root to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from agent import Agent, AgentConfig
from python.helpers.extract_tools import json_parse_dirty
import models

def test_parsing_logic():
    print("Testing robust JSON extraction logic...")
    
    malformed_content = """
Here is what I will do:
I will list the files in the directory.

```python
list_files(directory=".")
```

Actually, here is the JSON tool call:
{
  "thought": "Listing files now.",
  "tool_name": "list_files",
  "args": {
    "directory": "."
  }
}
"""
    
    # Test json_parse_dirty directly
    result = json_parse_dirty(malformed_content)
    print(f"Extraction result: {result}")
    
    assert result is not None
    assert result.get("tool_name") == "list_files"
    assert result.get("args", {}).get("directory") == "."
    print("✅ json_parse_dirty passed!")

    # Test Agent.process_tools logic (mocked context/loop_data)
    # We can't easily instantiate a full Agent without complex setup, 
    # but we can test the function that Agent calls.
    
    print("Verification complete.")

if __name__ == "__main__":
    test_parsing_logic()
