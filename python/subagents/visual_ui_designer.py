"""
Visual UI Designer Subagent — Powered by Qwen3-VL

Specialized subagent for converting visual designs to production-ready code.
Leverages Qwen3-VL's state-of-the-art vision capabilities for:
- Screenshot to HTML/CSS/JS conversion
- UI design replication with pixel precision
- Design-to-implementation comparison
- Visual element extraction and grounding
"""

from python.subagents.base_subagent import BaseSubagent, SubagentResult, register_subagent


@register_subagent
class VisualUIDesignerSubagent(BaseSubagent):
    """
    Elite UI developer powered by Qwen3-VL vision model.
    
    Capabilities:
    - Convert screenshots/designs to pixel-perfect HTML/CSS/JS
    - Compare reference designs with implementations
    - Extract UI components from visual mockups
    - Generate responsive layouts from images
    - Replicate animations and interactions
    """
    
    _registry_name = "visual_ui_designer"
    
    # Class attributes for model preference
    preferred_model = "qwen3-vl:8b"
    preferred_provider = "qwen3vl"

    @property
    def name(self) -> str:
        return "Visual UI Designer"

    @property
    def role(self) -> str:
        return "Converts screenshots/designs to production-ready HTML/CSS/JS using Qwen3-VL vision model"

    @property
    def tools(self) -> list:
        return ["vision_load", "file_read", "file_write"]

    async def execute(self, task: str, **kwargs) -> SubagentResult:
        """
        Execute a visual UI design task.
        
        Task types:
        - ui_replication: Convert screenshot to code
        - design_comparison: Compare two designs
        - component_extraction: Extract components from screenshot
        - design_system: Create design system from image
        - responsive_analysis: Analyze for responsive breakpoints
        """
        import base64
        import os
        
        task_type = kwargs.get("task_type", "ui_replication")
        image_path = kwargs.get("image_path", "")
        image_paths = kwargs.get("images", [])
        framework = kwargs.get("framework", "vanilla")
        additional_requirements = kwargs.get("additional_requirements", "")
        
        # Validate inputs
        if not image_path and not image_paths:
            return SubagentResult(
                success=False,
                summary="No image provided",
                issues=[{"severity": "error", "message": "image_path or images required"}]
            )
        
        # Get the appropriate prompt template
        prompt = self._get_task_prompt(task_type, framework, additional_requirements)
        
        # Load images using vision_load
        images = []
        if image_path:
            images.append(image_path)
        if image_paths:
            images.extend(image_paths)
        
        # Validate image files exist
        missing_images = [img for img in images if not os.path.exists(img)]
        if missing_images:
            return SubagentResult(
                success=False,
                summary=f"Image(s) not found: {missing_images}",
                issues=[{"severity": "error", "message": f"Missing files: {missing_images}"}]
            )
        
        # Build the result
        return SubagentResult(
            success=True,
            summary=f"Visual UI task '{task_type}' prepared for {len(images)} image(s)",
            details={
                "task_type": task_type,
                "images": images,
                "prompt": prompt,
                "framework": framework,
                "preferred_model": self.preferred_model,
                "preferred_provider": self.preferred_provider,
                "note": "Use vision_load tool with these images and the provided prompt"
            },
            suggestions=[
                f"Run with model: {self.preferred_model}",
                f"For better quality, use qwen3-vl:32b or cloud 235b model",
                "Validate generated code in a browser"
            ]
        )

    def _get_task_prompt(self, task_type: str, framework: str, additional: str) -> str:
        """Get specialized prompt for task type."""
        
        templates = {
            "ui_replication": """Analyze this UI design and generate pixel-perfect HTML/CSS/JS code.

Requirements:
1. Match the design EXACTLY - colors, spacing, typography
2. Use {framework} framework
3. Include responsive breakpoints
4. Add hover/active states for interactive elements
5. Use semantic HTML5
6. CSS should use Flexbox/Grid for layout
7. Extract and use exact hex colors from the image
8. Match font families, sizes, and weights precisely

Output: Complete, working code ready for production.{additional}""",

            "design_comparison": """Compare these two images - Image 1 (reference) vs Image 2 (implementation).

Identify ALL differences:
1. Color discrepancies (provide hex values for both)
2. Typography differences (font, size, weight, line-height)
3. Layout/spacing issues (padding, margin, alignment)
4. Missing or extra elements
5. Sizing discrepancies
6. Interactive state differences

Provide specific, actionable fixes.{additional}""",

            "component_extraction": """Extract all UI components from this screenshot.

For each component found:
1. Component type (button, input, card, navigation, etc.)
2. Exact styling (CSS properties with values)
3. Interactive states (hover, active, disabled)
4. Position in the layout
5. Reusable code snippet

Format as a design system documentation with CSS variables.{additional}""",

            "design_system": """Create a complete design system from this UI screenshot.

Extract:
1. Color palette (all colors with hex codes)
2. Typography scale (font families, sizes, weights, line heights)
3. Spacing system (padding, margin values used)
4. Component patterns (buttons, inputs, cards, modals)
5. Shadow/border styles (values for elevation)
6. Grid/breakpoint specifications

Document as reusable CSS custom properties and classes.{additional}""",

            "responsive_analysis": """Analyze this desktop UI for responsive behavior.

1. Identify necessary breakpoint changes (mobile: <480px, tablet: 481-768px, desktop: 769px+)
2. Suggest layout adaptations for each breakpoint
3. Prioritize content for smaller screens
4. Identify touch-friendly element sizes needed
5. Generate responsive CSS with media queries
6. Note any elements that need reordering or hiding

Assume the screenshot shows the desktop view.{additional}""",
        }
        
        template = templates.get(task_type, templates["ui_replication"])
        additional_text = f"\n\nAdditional requirements: {additional}" if additional else ""
        
        return template.format(framework=framework, additional=additional_text)

    def validate_output(self, output: str, task_type: str) -> dict:
        """Validate generated code for completeness."""
        validation = {
            "valid": True,
            "issues": [],
            "warnings": [],
        }
        
        if task_type == "ui_replication":
            # Check for required sections
            if "<html" not in output.lower() and "<!doctype" not in output.lower():
                if "<div" not in output.lower():
                    validation["issues"].append("Missing HTML structure")
                    validation["valid"] = False
            
            if "<style" not in output.lower() and "style=" not in output.lower():
                if ".css" not in output.lower():
                    validation["warnings"].append("No CSS found - styling may be inline")
            
            # Check for color definitions
            if "#" not in output and "rgb" not in output.lower():
                validation["warnings"].append("No color definitions found")
        
        return validation
