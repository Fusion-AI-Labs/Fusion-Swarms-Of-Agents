"""
Extension: Inject GenUI dashboard context into agent prompt.
When a GenUI dashboard is active, inform the agent about it so
it can reference, update, or extend the dashboard.
"""

from python.helpers.extension import Extension
from python.helpers.types import LoopData


class GenUIContextInject(Extension):
    async def execute(self, loop_data: LoopData = LoopData(), **kwargs):
        # Only inject for the main agent
        if self.agent.number != 0:
            return

        dashboard = self.agent.get_data("_genui_active_dashboard")
        if not dashboard:
            return

        title = dashboard.get("title", "Untitled")
        strategy = dashboard.get("layout_strategy", "unknown")
        surfaces = dashboard.get("surfaces", [])
        surface_types = list(set(s.get("component_type", "") for s in surfaces))

        context_text = f"""## Active GenUI Dashboard
- **Title**: {title}
- **Layout**: {strategy}
- **Components**: {len(surfaces)} surfaces using types: {', '.join(surface_types[:15])}
- **Dashboard ID**: {dashboard.get('id', 'unknown')}

You can update this dashboard using the `genui_dashboard` tool with actions:
- `update_surface`: Modify a surface's props (requires surface_id and updates)
- `delete_surface`: Remove a surface (requires surface_id)
- `generate`: Create a new dashboard from content"""

        loop_data.extras_temporary["genui_context"] = context_text
