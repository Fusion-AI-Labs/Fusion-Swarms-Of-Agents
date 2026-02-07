from python.helpers.tool import Tool, Response
from python.helpers.print_style import PrintStyle
import aiohttp
import json

RUST_GENUI_BASE = "http://127.0.0.1:37779"

class GenUIDashboard(Tool):
    async def execute(self, **kwargs) -> Response:
        action = self.args.get("action", "generate")
        actions = {
            "generate": self._generate,
            "update_surface": self._update_surface,
            "delete_surface": self._delete_surface,
            "list_components": self._list_components,
        }
        handler = actions.get(action)
        if not handler:
            return Response(message=f"Unknown GenUI action: {action}", break_loop=False)
        return await handler()

    async def _generate(self) -> Response:
        content = self.args.get("content", "")
        title = self.args.get("title", None)
        if not content:
            return Response(message="No content provided for dashboard generation.", break_loop=False)

        try:
            # Step 1: Content analysis via Rust
            analysis = await self._call_rust("POST", "/api/genui/analyze", {"content": content})
            if not analysis or not analysis.get("ok"):
                return Response(message=f"Content analysis failed: {analysis}", break_loop=False)
            analysis_data = analysis["data"]

            # Step 2: LLM component selection
            from python.genui.llm_bridge import generate_surfaces
            surfaces = await generate_surfaces(self.agent, analysis_data)
            if not surfaces:
                return Response(message="LLM failed to generate surface specs.", break_loop=False)

            # Step 3: Layout generation via Rust
            layout_req = {"analysis": analysis_data, "surfaces": surfaces}
            if title:
                layout_req["title"] = title
            spec = await self._call_rust("POST", "/api/genui/layout", layout_req)
            if not spec or not spec.get("ok"):
                return Response(message=f"Layout generation failed: {spec}", break_loop=False)
            dashboard = spec["data"]

            # Step 4: Validation via Rust
            validation = await self._call_rust("POST", "/api/genui/validate", {"spec": dashboard})
            warnings = []
            if validation and validation.get("ok") and validation["data"].get("warnings"):
                warnings = validation["data"]["warnings"]

            # Step 5: Emit to WebUI via Socket.IO
            try:
                from python.helpers import socket_handler
                socketio = socket_handler.get_socketio()
                if socketio and self.agent.context:
                    socketio.emit("genui_update", {"dashboard": dashboard}, room=self.agent.context.id)
            except Exception as e:
                PrintStyle.error(f"GenUI socket emit failed: {e}")

            # Store dashboard ref on agent
            self.agent.set_data("_genui_active_dashboard", dashboard)

            warn_msg = f" Warnings: {'; '.join(warnings)}" if warnings else ""
            surface_count = len(dashboard.get("surfaces", []))
            return Response(
                message=f"Dashboard '{dashboard.get('title', 'Untitled')}' generated with {surface_count} components.{warn_msg}",
                break_loop=False,
            )
        except Exception as e:
            PrintStyle.error(f"GenUI generate error: {e}")
            return Response(message=f"Dashboard generation error: {e}", break_loop=False)

    async def _update_surface(self) -> Response:
        dashboard = self.agent.get_data("_genui_active_dashboard")
        if not dashboard:
            return Response(message="No active dashboard to update.", break_loop=False)
        surface_id = self.args.get("surface_id", "")
        updates = self.args.get("updates", {})
        if not surface_id:
            return Response(message="surface_id is required.", break_loop=False)

        for s in dashboard.get("surfaces", []):
            if s["id"] == surface_id:
                if isinstance(updates, dict):
                    s["props"].update(updates)
                try:
                    from python.helpers import socket_handler
                    socketio = socket_handler.get_socketio()
                    if socketio and self.agent.context:
                        socketio.emit("genui_update", {"dashboard": dashboard}, room=self.agent.context.id)
                except Exception:
                    pass
                self.agent.set_data("_genui_active_dashboard", dashboard)
                return Response(message=f"Surface {surface_id} updated.", break_loop=False)
        return Response(message=f"Surface {surface_id} not found.", break_loop=False)

    async def _delete_surface(self) -> Response:
        dashboard = self.agent.get_data("_genui_active_dashboard")
        if not dashboard:
            return Response(message="No active dashboard.", break_loop=False)
        surface_id = self.args.get("surface_id", "")
        before = len(dashboard.get("surfaces", []))
        dashboard["surfaces"] = [s for s in dashboard.get("surfaces", []) if s["id"] != surface_id]
        after = len(dashboard["surfaces"])
        if before == after:
            return Response(message=f"Surface {surface_id} not found.", break_loop=False)
        try:
            from python.helpers import socket_handler
            socketio = socket_handler.get_socketio()
            if socketio and self.agent.context:
                socketio.emit("genui_update", {"dashboard": dashboard}, room=self.agent.context.id)
        except Exception:
            pass
        self.agent.set_data("_genui_active_dashboard", dashboard)
        return Response(message=f"Surface {surface_id} deleted.", break_loop=False)

    async def _list_components(self) -> Response:
        try:
            result = await self._call_rust("GET", "/api/genui/components", None)
            if result and result.get("ok"):
                components = result["data"]
                summary = f"Available: {len(components)} component types."
                return Response(message=summary, break_loop=False)
            return Response(message="Failed to fetch component catalog.", break_loop=False)
        except Exception as e:
            return Response(message=f"Error listing components: {e}", break_loop=False)

    async def _call_rust(self, method: str, path: str, body=None):
        url = f"{RUST_GENUI_BASE}{path}"
        try:
            async with aiohttp.ClientSession() as session:
                if method == "GET":
                    async with session.get(url, timeout=aiohttp.ClientTimeout(total=30)) as resp:
                        return await resp.json()
                else:
                    async with session.post(url, json=body, timeout=aiohttp.ClientTimeout(total=30)) as resp:
                        return await resp.json()
        except Exception as e:
            PrintStyle.error(f"Rust GenUI API call failed ({method} {path}): {e}")
            return None
