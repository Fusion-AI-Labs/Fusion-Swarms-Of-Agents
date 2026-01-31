import sys
import os

# Add the project root to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from python.helpers.extract_tools import json_parse_dirty

def test_robustness():
    cases = [
        {
            "name": "Narrative + JSON",
            "input": 'Here is the tool request:\n\n{"thought": "test", "tool_name": "ls", "tool_args": {"path": "."}}\n\nI hope this helps!',
            "expected_tool": "ls"
        },
        {
            "name": "Python Code Hallucination + Real JSON",
            "input": '```python\ndef tool():\n    pass\n```\n\nFinal response:\n{"tool_name": "response", "tool_args": {"text": "Hello"}}\n',
            "expected_tool": "response"
        },
        {
            "name": "Multiple JSON objects, one with tool_name",
            "input": 'Config: {"theme": "dark"}\n\nCall: {"tool_name": "shell", "tool_args": {"command": "ls"}}',
            "expected_tool": "shell"
        },
        {
            "name": "Malformed JSON start",
            "input": 'Some text { not json } and then {"tool_name": "test"}',
            "expected_tool": "test"
        },
        {
            "name": "Captured Misformat from Logs",
            "input": 'Here is the code in Python, organized by tool:\n\n**1. Response**\n```python\ndef response(text):\n    return {"text": text}\n```\n\n{"tool_name": "response", "tool_args": {"text": "Hello"}}',
            "expected_tool": "response"
        }
    ]

    for case in cases:
        print(f"Testing: {case['name']}")
        result = json_parse_dirty(case['input'])
        if result and result.get("tool_name") == case['expected_tool']:
            print(f"  ✅ SUCCESS: Found {case['expected_tool']}")
        else:
            print(f"  ❌ FAILURE: Expected {case['expected_tool']}, got {result}")

if __name__ == "__main__":
    test_robustness()
