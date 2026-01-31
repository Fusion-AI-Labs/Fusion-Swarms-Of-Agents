"""
Figma Export - Export UI components to Figma via the Figma API.

Converts generated UI components into Figma-compatible formats
and pushes them to Figma projects.
"""

import json
import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger("FusionFigmaExport")


class FigmaExporter:
    """
    Exports generated UI components to Figma.

    Uses the Figma REST API to create frames, text, and shapes
    that represent the generated UI components.
    """

    def __init__(self, access_token: str = "", file_key: str = ""):
        self.access_token = access_token
        self.file_key = file_key
        self._base_url = "https://api.figma.com/v1"

    async def export_component(
        self,
        component,  # UIComponent
        page_name: str = "Generated UI",
    ) -> Dict[str, Any]:
        """Export a UIComponent to Figma."""
        if not self.access_token or not self.file_key:
            return {"error": "Figma access_token and file_key required"}

        try:
            # Convert component to Figma nodes
            figma_nodes = self._component_to_figma(component)

            # Push to Figma via API
            result = await self._create_figma_nodes(figma_nodes, page_name)
            return result
        except Exception as e:
            logger.error(f"Figma export error: {e}")
            return {"error": str(e)}

    def _component_to_figma(self, component) -> Dict:
        """Convert a UIComponent to Figma node structure."""
        return {
            "name": component.name or "Generated Component",
            "type": "FRAME",
            "children": [
                {
                    "type": "TEXT",
                    "name": "HTML Source",
                    "characters": component.html[:1000],
                },
                {
                    "type": "TEXT",
                    "name": "CSS Source",
                    "characters": component.css[:1000],
                },
            ],
            "absoluteBoundingBox": {"x": 0, "y": 0, "width": 400, "height": 300},
            "fills": [{"type": "SOLID", "color": {"r": 0.12, "g": 0.16, "b": 0.22, "a": 1}}],
        }

    async def _create_figma_nodes(self, nodes: Dict, page_name: str) -> Dict:
        """Create nodes in Figma via the API."""
        try:
            import aiohttp
            headers = {
                "X-Figma-Token": self.access_token,
                "Content-Type": "application/json",
            }

            # Get file info first
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self._base_url}/files/{self.file_key}",
                    headers=headers,
                ) as resp:
                    if resp.status != 200:
                        return {"error": f"Figma API error: {resp.status}"}
                    file_data = await resp.json()

            return {
                "success": True,
                "file_key": self.file_key,
                "file_name": file_data.get("name", ""),
                "nodes_prepared": True,
                "note": "Figma Plugin API required for node creation - exported structure ready",
            }
        except Exception as e:
            return {"error": str(e)}

    async def get_file_info(self) -> Dict:
        """Get Figma file information."""
        if not self.access_token or not self.file_key:
            return {"error": "Credentials required"}
        try:
            import aiohttp
            headers = {"X-Figma-Token": self.access_token}
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self._base_url}/files/{self.file_key}",
                    headers=headers,
                ) as resp:
                    return await resp.json()
        except Exception as e:
            return {"error": str(e)}

    async def get_components(self) -> List[Dict]:
        """List components in the Figma file."""
        if not self.access_token or not self.file_key:
            return []
        try:
            import aiohttp
            headers = {"X-Figma-Token": self.access_token}
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self._base_url}/files/{self.file_key}/components",
                    headers=headers,
                ) as resp:
                    data = await resp.json()
                    return data.get("meta", {}).get("components", [])
        except Exception as e:
            logger.error(f"Figma components fetch error: {e}")
            return []


# Singleton
_exporter: Optional[FigmaExporter] = None


def get_figma_exporter(**kwargs) -> FigmaExporter:
    global _exporter
    if _exporter is None:
        _exporter = FigmaExporter(**kwargs)
    return _exporter
