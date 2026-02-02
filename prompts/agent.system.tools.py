import os
from typing import Any
from python.helpers.files import VariablesPlugin
from python.helpers import files
from python.helpers.print_style import PrintStyle


class BuidToolsPrompt(VariablesPlugin):
    def get_variables(self, file: str, backup_dirs: list[str] | None = None, **kwargs) -> dict[str, Any]:

        # collect all prompt folders in order of their priority
        folder = files.get_abs_path(os.path.dirname(file))
        folders = [folder]
        if backup_dirs:
            for backup_dir in backup_dirs:
                folders.append(files.get_abs_path(backup_dir))

        # collect only essential tool instruction files for local models
        essential_tools = [
            "agent.system.tool.response.md",
            "agent.system.tool.code_exe.md",
            "agent.system.tool.swarm_orchestrate.md",
            "agent.system.tool.swarm_status.md",
        ]
        prompt_files = files.get_unique_filenames_in_dirs(folders, "agent.system.tool.*.md")
        # filter only essential ones to avoid prompt bloat
        prompt_files = [f for f in prompt_files if os.path.basename(f) in essential_tools]
        
        # load tool instructions
        tools = []
        for prompt_file in prompt_files:
            try:
                tool = files.read_prompt_file(prompt_file, **kwargs)
                tools.append(tool)
            except Exception as e:
                PrintStyle().error(f"Error loading tool '{prompt_file}': {e}")

        return {"tools": "\n\n".join(tools)}
