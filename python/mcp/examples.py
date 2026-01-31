"""
MCP Tool-use Examples - Auto-generate example calls per tool.

Provides example inputs and expected outputs for each MCP tool
to help AI clients understand how to use them correctly.
"""

import json
import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger("FusionMCPExamples")


# Pre-defined examples for Fusion MCP tools
TOOL_EXAMPLES: Dict[str, List[Dict[str, Any]]] = {
    "fusion_file_read": [
        {
            "description": "Read an entire file",
            "input": {"file_path": "/path/to/file.py"},
            "expected_output": "File contents as string",
        },
        {
            "description": "Read specific line range",
            "input": {"file_path": "/path/to/file.py", "start_line": 10, "end_line": 20},
            "expected_output": "Lines 10-20 of the file",
        },
    ],
    "fusion_file_write": [
        {
            "description": "Create a new file",
            "input": {"file_path": "/path/to/new_file.py", "content": "print('hello')"},
            "expected_output": {"success": True},
        },
    ],
    "fusion_file_edit": [
        {
            "description": "Replace a string in a file",
            "input": {
                "file_path": "/path/to/file.py",
                "old_string": "def old_name(",
                "new_string": "def new_name(",
            },
            "expected_output": {"success": True, "replacements": 1},
        },
    ],
    "fusion_bash": [
        {
            "description": "Run a simple command",
            "input": {"command": "ls -la"},
            "expected_output": "Directory listing output",
        },
        {
            "description": "Run with timeout",
            "input": {"command": "cargo test", "timeout_ms": 60000},
            "expected_output": "Test output with exit code",
        },
    ],
    "fusion_glob": [
        {
            "description": "Find all Python files",
            "input": {"pattern": "**/*.py", "path": "/project"},
            "expected_output": ["file1.py", "dir/file2.py"],
        },
    ],
    "fusion_grep": [
        {
            "description": "Search for a function definition",
            "input": {"pattern": "def process_message", "path": "/project/src"},
            "expected_output": "Matching lines with context",
        },
    ],
    "fusion_browser": [
        {
            "description": "Take a screenshot",
            "input": {"method": "screenshot", "url": "http://localhost:5000"},
            "expected_output": {"screenshot_path": "/tmp/screenshot.png"},
        },
        {
            "description": "Navigate to a page",
            "input": {"method": "navigate", "url": "https://example.com"},
            "expected_output": {"status": 200, "title": "Example Domain"},
        },
    ],
    "fusion_deploy": [
        {
            "description": "Deploy to staging",
            "input": {"environment": "staging", "branch": "develop"},
            "expected_output": {"status": "running", "url": "http://localhost:5001"},
        },
    ],
    "fusion_verify": [
        {
            "description": "Run all checks on Python code",
            "input": {"path": ".", "language": "python"},
            "expected_output": {"passed": True, "checks": ["lint", "format", "typecheck", "test"]},
        },
    ],
}


def get_examples(tool_name: str) -> List[Dict[str, Any]]:
    """Get usage examples for a specific tool."""
    return TOOL_EXAMPLES.get(tool_name, [])


def get_all_examples() -> Dict[str, List[Dict[str, Any]]]:
    """Get examples for all tools."""
    return TOOL_EXAMPLES.copy()


def generate_example_from_schema(tool_name: str, input_schema: Dict) -> Dict[str, Any]:
    """Auto-generate an example call from a tool's input schema."""
    example_input = {}
    properties = input_schema.get("properties", {})
    required = input_schema.get("required", [])

    for prop_name, prop_def in properties.items():
        prop_type = prop_def.get("type", "string")
        if prop_name in required or len(example_input) < 3:
            if prop_type == "string":
                if "enum" in prop_def:
                    example_input[prop_name] = prop_def["enum"][0]
                elif "path" in prop_name.lower():
                    example_input[prop_name] = "/path/to/file"
                elif "url" in prop_name.lower():
                    example_input[prop_name] = "https://example.com"
                elif "command" in prop_name.lower():
                    example_input[prop_name] = "echo hello"
                elif "pattern" in prop_name.lower():
                    example_input[prop_name] = "*.py"
                else:
                    example_input[prop_name] = f"example_{prop_name}"
            elif prop_type == "integer":
                default = prop_def.get("default", 0)
                example_input[prop_name] = default if default else 1
            elif prop_type == "boolean":
                example_input[prop_name] = prop_def.get("default", False)
            elif prop_type == "array":
                example_input[prop_name] = []

    return {
        "description": f"Auto-generated example for {tool_name}",
        "input": example_input,
    }


def register_example(tool_name: str, example: Dict[str, Any]):
    """Register a custom example for a tool."""
    if tool_name not in TOOL_EXAMPLES:
        TOOL_EXAMPLES[tool_name] = []
    TOOL_EXAMPLES[tool_name].append(example)


def format_examples_markdown(tool_name: str) -> str:
    """Format tool examples as markdown."""
    examples = get_examples(tool_name)
    if not examples:
        return f"No examples available for `{tool_name}`."

    lines = [f"## Examples for `{tool_name}`\n"]
    for i, ex in enumerate(examples, 1):
        lines.append(f"### Example {i}: {ex.get('description', '')}")
        lines.append(f"\n**Input:**\n```json\n{json.dumps(ex['input'], indent=2)}\n```")
        if "expected_output" in ex:
            output = ex["expected_output"]
            if isinstance(output, str):
                lines.append(f"\n**Expected Output:** {output}")
            else:
                lines.append(f"\n**Expected Output:**\n```json\n{json.dumps(output, indent=2)}\n```")
        lines.append("")
    return "\n".join(lines)
