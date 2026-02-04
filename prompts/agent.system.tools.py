import os
from typing import Any
from python.helpers.files import VariablesPlugin
from python.helpers import files
from python.helpers.print_style import PrintStyle


# Core tools the agent MUST always know about — these are the primary action tools.
# Without these, the agent can't respond, execute code, or do file operations.
CORE_TOOLS = [
    "agent.system.tool.response.md",
    "agent.system.tool.code_exe.md",
    "agent.system.tool.file_ops.md",
    "agent.system.tool.memory.md",
    "agent.system.tool.call_sub.md",
    "agent.system.tool.search_engine.md",
    "agent.system.tool.browser.md",
    "agent.system.tool.swarm_orchestrate.md",
    "agent.system.tool.swarm_status.md",
    "agent.system.tool.agents_network.md",
]

# Extended tools — loaded in addition to core when the model can handle them.
# These are specialized and less frequently used.
EXTENDED_TOOLS = [
    "agent.system.tool.image_generation.md",
    "agent.system.tool.vision_load.md",
    "agent.system.tool.spawn_subagent.md",
    "agent.system.tool.notify_user.md",
    "agent.system.tool.document_query.md",
    "agent.system.tool.scheduler.md",
    "agent.system.tool.a2a_chat.md",
    "agent.system.tool.wait.md",
    "agent.system.tool.input.md",
    "agent.system.tool.behaviour.md",
]


class BuidToolsPrompt(VariablesPlugin):
    def get_variables(self, file: str, backup_dirs: list[str] | None = None, **kwargs) -> dict[str, Any]:

        # collect all prompt folders in order of their priority
        folder = files.get_abs_path(os.path.dirname(file))
        folders = [folder]
        if backup_dirs:
            for backup_dir in backup_dirs:
                folders.append(files.get_abs_path(backup_dir))

        # discover all available tool prompt files
        all_prompt_files = files.get_unique_filenames_in_dirs(folders, "agent.system.tool.*.md")

        # build lookup: basename → full path
        file_map = {os.path.basename(f): f for f in all_prompt_files}

        # always load core tools first (in defined order)
        ordered_files = []
        for name in CORE_TOOLS:
            if name in file_map:
                ordered_files.append(file_map[name])

        # then load extended tools
        for name in EXTENDED_TOOLS:
            if name in file_map:
                ordered_files.append(file_map[name])

        # also pick up any new tool prompts not in either list (future-proof)
        known = set(CORE_TOOLS) | set(EXTENDED_TOOLS)
        for name, path in file_map.items():
            if name not in known:
                ordered_files.append(path)

        # load tool instructions
        tools = []
        for prompt_file in ordered_files:
            try:
                tool = files.read_prompt_file(prompt_file, **kwargs)
                tools.append(tool)
            except Exception as e:
                PrintStyle().error(f"Error loading tool '{prompt_file}': {e}")

        return {"tools": "\n\n".join(tools)}
