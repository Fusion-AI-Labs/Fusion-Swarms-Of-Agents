import re, os, importlib, importlib.util, inspect
from types import ModuleType
from typing import Any, Type, TypeVar
from .dirty_json import DirtyJson
from .files import get_abs_path, deabsolute_path
import regex
from fnmatch import fnmatch

def json_parse_dirty(json_str:str) -> dict[str,Any] | None:
    if not json_str or not isinstance(json_str, str):
        return None

    # Strip markdown code fences if present (common with Moonshot/Kimi models)
    cleaned = json_str
    if "```" in cleaned:
        # Remove ```json ... ``` or ``` ... ``` wrappers
        cleaned = re.sub(r'```(?:json|JSON)?\s*\n?', '', cleaned)
        cleaned = cleaned.replace('```', '')

    # 1. Try to find all balanced { ... } blocks using recursive regex
    pattern = r'\{(?:[^{}]|(?R))*\}'
    matches = regex.findall(pattern, cleaned, regex.DOTALL)

    if not matches:
        return None

    parsed_objects = []
    for match in matches:
        try:
            data = DirtyJson.parse_string(match)
            if isinstance(data, dict):
                # If it has tool_name, prioritize it and return immediately
                if "tool_name" in data:
                    return data
                parsed_objects.append(data)
        except Exception:
            continue

    # 2. Fallback: if we found dicts but none had tool_name,
    #    check if any have keys that look like tool calls (common model variants)
    for obj in parsed_objects:
        # Many models use alternative key names
        # NOTE: "type" was removed from this chain because it's too generic —
        # it picks up data fields like create_post's "type": "task_opened"
        # and misinterprets them as tool names.
        alt_name = (
            obj.get("tool") or obj.get("name") or obj.get("function")
            or obj.get("action") or obj.get("command")
        )
        if alt_name and isinstance(alt_name, str):
            alt_args = obj.get("tool_args") or obj.get("args") or obj.get("arguments") or obj.get("parameters") or obj.get("input") or {}
            return {"tool_name": str(alt_name), "tool_args": alt_args if isinstance(alt_args, dict) else {"text": str(alt_args)}}

    # 2b. If a dict has "thoughts" + text-like field but no tool name,
    #     wrap it as a response so the agent doesn't loop
    for obj in parsed_objects:
        if "thoughts" in obj or "thinking" in obj or "reasoning" in obj:
            text_val = obj.get("text") or obj.get("content") or obj.get("message") or obj.get("response") or obj.get("answer") or obj.get("output")
            if text_val:
                return {"tool_name": "response", "tool_args": {"text": str(text_val)}}

    # 2c. Last resort: any dict with a text-like field → wrap as response
    #     Better than returning a dict with no tool_name that triggers misformat errors
    for obj in parsed_objects:
        text_val = (
            obj.get("text") or obj.get("content") or obj.get("message")
            or obj.get("response") or obj.get("answer") or obj.get("output")
            or obj.get("result") or obj.get("reply")
        )
        if text_val and isinstance(text_val, str) and len(text_val) > 5:
            return {"tool_name": "response", "tool_args": {"text": str(text_val)}}

    # 3. Return first parsed object as-is (original fallback)
    if parsed_objects:
        return parsed_objects[0]

    return None

def extract_json_object_string(content):
    # This function is now mostly redundant but kept for compatibility
    # It will still perform the basic find-first-and-last-brace extraction
    start = content.find('{')
    if start == -1:
        return ""

    end = content.rfind('}')
    if end == -1:
        return content[start:]
    else:
        return content[start:end+1]

def extract_json_string(content):
    # This uses the same regex-based logic as the new json_parse_dirty
    pattern = r'\{(?:[^{}]|(?R))*\}'
    match = regex.search(pattern, content, regex.DOTALL)

    if match:
        return match.group(0)
    else:
        return ""

def fix_json_string(json_string):
    # Function to replace unescaped line breaks within JSON string values
    def replace_unescaped_newlines(match):
        return match.group(0).replace('\n', '\\n')

    # Use regex to find string values and apply the replacement function
    fixed_string = re.sub(r'(?<=: ")(.*?)(?=")', replace_unescaped_newlines, json_string, flags=re.DOTALL)
    return fixed_string


T = TypeVar('T')  # Define a generic type variable

def import_module(file_path: str) -> ModuleType:
    # Handle file paths with periods in the name using importlib.util
    abs_path = get_abs_path(file_path)
    module_name = os.path.basename(abs_path).replace('.py', '')
    
    # Create the module spec and load the module
    spec = importlib.util.spec_from_file_location(module_name, abs_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load module from {abs_path}")
        
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def load_classes_from_folder(folder: str, name_pattern: str, base_class: Type[T], one_per_file: bool = True) -> list[Type[T]]:
    classes = []
    abs_folder = get_abs_path(folder)

    # Get all .py files in the folder that match the pattern, sorted alphabetically
    py_files = sorted(
        [file_name for file_name in os.listdir(abs_folder) if fnmatch(file_name, name_pattern) and file_name.endswith(".py")]
    )

    # Iterate through the sorted list of files
    for file_name in py_files:
        file_path = os.path.join(abs_folder, file_name)
        # Use the new import_module function
        module = import_module(file_path)

        # Get all classes in the module
        class_list = inspect.getmembers(module, inspect.isclass)

        # Filter for classes that are subclasses of the given base_class
        # iterate backwards to skip imported superclasses
        for cls in reversed(class_list):
            if cls[1] is not base_class and issubclass(cls[1], base_class):
                classes.append(cls[1])
                if one_per_file:
                    break

    return classes

def load_classes_from_file(file: str, base_class: type[T], one_per_file: bool = True) -> list[type[T]]:
    classes = []
    # Use the new import_module function
    module = import_module(file)
    
    # Get all classes in the module
    class_list = inspect.getmembers(module, inspect.isclass)
    
    # Filter for classes that are subclasses of the given base_class
    # iterate backwards to skip imported superclasses
    for cls in reversed(class_list):
        if cls[1] is not base_class and issubclass(cls[1], base_class):
            classes.append(cls[1])
            if one_per_file:
                break
                
    return classes
