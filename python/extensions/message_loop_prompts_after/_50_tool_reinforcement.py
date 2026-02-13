"""
Extension: Tool Format Reinforcement v2.0
Injects compact tool-use reminder with full 27-tool manifest.
Prevents any model from losing track of JSON format mid-conversation.
"""

from python.helpers.extension import Extension
from python.helpers.types import LoopData


TOOL_REINFORCEMENT = """## OUTPUT FORMAT (MANDATORY — EVERY RESPONSE)
```json
{"thoughts":["..."],"headline":"...","tool_name":"TOOL","tool_args":{...}}
```

## TOOL MANIFEST (27 tools, 100+ methods, 36+ providers)
**Execution:** code_execution_tool (terminal/python/nodejs/output/reset) | file_ops (read/write/edit/list/glob/grep/grep_files/bash) | browser_tools (navigate/click/screenshot/dom_snapshot/console/fill_form/tabs/evaluate/pdf) | browser_agent | input
**Intelligence:** memory_load | memory_save | memory_delete | memory_forget | search_engine | document_query | html_extractor (schema-driven)
**Delegation:** call_subordinate (developer/hacker/researcher) | spawn_subagent (verifier/explorer/code_reviewer/browser) | swarm_orchestrate | swarm_status
**Communication:** response (ends turn) | notify_user (INFO/WARNING/ERROR/SUCCESS) | a2a_chat
**Utility:** vision_load | image_generation (text_to_image/edit/variations/style_transfer/history) | scheduler (cron/adhoc/planned) | genui_dashboard | behaviour_adjustment | wait
**Background Systems:** CLI Monitor (error detection + auto-fix) | Provider Ranker (36+ providers) | Traffic Monitor | Tool Cache

CRITICAL: "tool_name" MUST be present in EVERY response. No exceptions."""


class ToolReinforcement(Extension):
    async def execute(self, loop_data: LoopData = LoopData(), **kwargs):
        # Inject on iterations 2+ and every 3rd iteration to avoid prompt bloat
        if loop_data.iteration >= 2 and loop_data.iteration % 3 == 0:
            loop_data.extras_temporary["tool_reminder"] = TOOL_REINFORCEMENT
