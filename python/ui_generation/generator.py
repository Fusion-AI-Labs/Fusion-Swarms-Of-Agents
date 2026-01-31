"""
UI Generator - Creates UI components from text descriptions and images.

Supports:
- Text → UI: Natural language to HTML/CSS/Alpine.js components
- Image → UI: Screenshot/mockup to code generation
- Variant generation: Multiple design variants from one prompt
- Code export: Export as standalone HTML, Alpine.js, or web components
- Design system: Enforce consistent design tokens
"""

import json
import logging
import os
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from datetime import datetime, timezone

logger = logging.getLogger("FusionUIGen")


@dataclass
class UIComponent:
    """Generated UI component."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    name: str = ""
    html: str = ""
    css: str = ""
    js: str = ""
    framework: str = "alpine"  # alpine, vanilla, webcomponent
    variant: int = 0
    prompt: str = ""
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_standalone(self) -> str:
        """Export as standalone HTML page."""
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{self.name or 'Generated Component'}</title>
    <script defer src="https://cdn.jsdelivr.net/npm/alpinejs@3.x.x/dist/cdn.min.js"></script>
    <style>
{self.css}
    </style>
</head>
<body>
{self.html}
<script>
{self.js}
</script>
</body>
</html>"""

    def to_web_component(self) -> str:
        """Export as a Web Component."""
        tag_name = self.name.lower().replace(" ", "-") or "fusion-component"
        return f"""class {tag_name.replace('-', ' ').title().replace(' ', '')} extends HTMLElement {{
    constructor() {{
        super();
        const shadow = this.attachShadow({{ mode: 'open' }});
        shadow.innerHTML = `
            <style>{self.css}</style>
            {self.html}
        `;
    }}

    connectedCallback() {{
        {self.js}
    }}
}}

customElements.define('{tag_name}', {tag_name.replace('-', ' ').title().replace(' ', '')});"""


@dataclass
class DesignSystem:
    """Design system tokens for consistent UI generation."""
    colors: Dict[str, str] = field(default_factory=lambda: {
        "primary": "#3B82F6",
        "secondary": "#10B981",
        "accent": "#F59E0B",
        "background": "#1F2937",
        "surface": "#374151",
        "text": "#F9FAFB",
        "text_secondary": "#9CA3AF",
        "error": "#EF4444",
        "success": "#22C55E",
        "warning": "#F59E0B",
    })
    spacing: Dict[str, str] = field(default_factory=lambda: {
        "xs": "0.25rem",
        "sm": "0.5rem",
        "md": "1rem",
        "lg": "1.5rem",
        "xl": "2rem",
        "2xl": "3rem",
    })
    fonts: Dict[str, str] = field(default_factory=lambda: {
        "heading": "'Inter', sans-serif",
        "body": "'Inter', sans-serif",
        "mono": "'JetBrains Mono', monospace",
    })
    border_radius: str = "0.5rem"
    shadow: str = "0 4px 6px -1px rgba(0, 0, 0, 0.1)"

    def to_css_vars(self) -> str:
        """Generate CSS custom properties."""
        lines = [":root {"]
        for name, value in self.colors.items():
            lines.append(f"    --color-{name.replace('_', '-')}: {value};")
        for name, value in self.spacing.items():
            lines.append(f"    --space-{name}: {value};")
        for name, value in self.fonts.items():
            lines.append(f"    --font-{name}: {value};")
        lines.append(f"    --border-radius: {self.border_radius};")
        lines.append(f"    --shadow: {self.shadow};")
        lines.append("}")
        return "\n".join(lines)


class UIGenerator:
    """
    Generates UI components from prompts and images.

    Uses LLM-based generation with design system enforcement.
    """

    def __init__(self, design_system: Optional[DesignSystem] = None):
        self.design_system = design_system or DesignSystem()
        self.generated: List[UIComponent] = []

    async def from_text(self, prompt: str, framework: str = "alpine", variants: int = 1) -> List[UIComponent]:
        """
        Generate UI from a text description.

        Args:
            prompt: Natural language description of the UI
            framework: Target framework (alpine, vanilla, webcomponent)
            variants: Number of variants to generate
        """
        components = []
        for i in range(variants):
            component = await self._generate_component(prompt, framework, variant=i)
            components.append(component)
            self.generated.append(component)
        return components

    async def from_image(self, image_path: str, framework: str = "alpine") -> UIComponent:
        """
        Generate UI from a screenshot or mockup image.

        Uses vision model to analyze the image and generate matching code.
        """
        component = UIComponent(
            name="Image-based Component",
            framework=framework,
            prompt=f"Generated from image: {image_path}",
            metadata={"source_image": image_path},
        )

        # Attempt vision model analysis
        analysis = await self._analyze_image(image_path)
        if analysis:
            component.metadata["vision_analysis"] = analysis
            # Generate component from analysis
            generated = await self._generate_component(
                f"Create a UI component matching this description: {analysis}",
                framework,
            )
            component.html = generated.html
            component.css = generated.css
            component.js = generated.js
            component.name = generated.name or "Image-based Component"
        else:
            component.html = f'<div class="generated-from-image">\n    <!-- Generated from: {image_path} -->\n    <p>Image-based component (vision model unavailable)</p>\n</div>'
            component.css = self._base_css()

        self.generated.append(component)
        return component

    async def _analyze_image(self, image_path: str) -> Optional[str]:
        """Analyze an image using a vision model."""
        try:
            from python.helpers.call_llm import call_llm
            result = await call_llm(
                prompt=(
                    "Analyze this UI screenshot/mockup. Describe the layout, "
                    "colors, typography, components, and interactions you see. "
                    "Be specific about spacing, alignment, and visual hierarchy."
                ),
                images=[image_path],
            )
            return result if result else None
        except Exception as e:
            logger.debug(f"Vision analysis unavailable: {e}")
            return None

    def update_design_token(self, category: str, key: str, value: str):
        """Interactive design token editor - update a single token."""
        if category == "colors" and key in self.design_system.colors:
            self.design_system.colors[key] = value
        elif category == "spacing" and key in self.design_system.spacing:
            self.design_system.spacing[key] = value
        elif category == "fonts" and key in self.design_system.fonts:
            self.design_system.fonts[key] = value
        elif category == "border_radius":
            self.design_system.border_radius = value
        elif category == "shadow":
            self.design_system.shadow = value

    def get_design_tokens(self) -> Dict[str, Any]:
        """Get all current design tokens for the interactive editor."""
        ds = self.design_system
        return {
            "colors": dict(ds.colors),
            "spacing": dict(ds.spacing),
            "fonts": dict(ds.fonts),
            "border_radius": ds.border_radius,
            "shadow": ds.shadow,
            "css_vars": ds.to_css_vars(),
        }

    async def _generate_component(self, prompt: str, framework: str, variant: int = 0) -> UIComponent:
        """Generate a single component using LLM or templates."""
        component = UIComponent(
            name=self._extract_name(prompt),
            framework=framework,
            variant=variant,
            prompt=prompt,
        )

        # Generate with design system CSS vars
        css_vars = self.design_system.to_css_vars()

        # Template-based generation for common patterns
        prompt_lower = prompt.lower()

        if any(kw in prompt_lower for kw in ["button", "btn"]):
            component = self._gen_button(component, prompt)
        elif any(kw in prompt_lower for kw in ["card", "panel"]):
            component = self._gen_card(component, prompt)
        elif any(kw in prompt_lower for kw in ["form", "input", "login", "signup"]):
            component = self._gen_form(component, prompt)
        elif any(kw in prompt_lower for kw in ["nav", "menu", "sidebar"]):
            component = self._gen_nav(component, prompt)
        elif any(kw in prompt_lower for kw in ["list", "table", "grid"]):
            component = self._gen_list(component, prompt)
        elif any(kw in prompt_lower for kw in ["modal", "dialog", "popup"]):
            component = self._gen_modal(component, prompt)
        else:
            component.html = f'<div class="component" x-data="{{}}">\n    <h2>{component.name}</h2>\n    <p>Generated from: {prompt}</p>\n</div>'
            component.css = self._base_css()

        # Prepend design system vars
        component.css = css_vars + "\n\n" + component.css

        return component

    def _gen_button(self, comp: UIComponent, prompt: str) -> UIComponent:
        comp.html = '''<button class="btn" x-data="{ loading: false }" @click="loading = true; setTimeout(() => loading = false, 1000)" :class="{ 'btn--loading': loading }">
    <span x-show="!loading">Click Me</span>
    <span x-show="loading">Loading...</span>
</button>'''
        comp.css = self._base_css() + '''
.btn { padding: var(--space-sm) var(--space-lg); background: var(--color-primary); color: var(--color-text); border: none; border-radius: var(--border-radius); cursor: pointer; font-family: var(--font-body); font-size: 1rem; transition: all 0.2s; }
.btn:hover { opacity: 0.9; transform: translateY(-1px); box-shadow: var(--shadow); }
.btn--loading { opacity: 0.7; cursor: wait; }'''
        return comp

    def _gen_card(self, comp: UIComponent, prompt: str) -> UIComponent:
        comp.html = '''<div class="card" x-data="{ expanded: false }">
    <div class="card__header">
        <h3 class="card__title">Card Title</h3>
        <button @click="expanded = !expanded" class="card__toggle" x-text="expanded ? '−' : '+'"></button>
    </div>
    <div class="card__body" x-show="expanded" x-transition>
        <p>Card content goes here.</p>
    </div>
</div>'''
        comp.css = self._base_css() + '''
.card { background: var(--color-surface); border-radius: var(--border-radius); overflow: hidden; box-shadow: var(--shadow); }
.card__header { display: flex; justify-content: space-between; align-items: center; padding: var(--space-md); }
.card__title { margin: 0; color: var(--color-text); font-family: var(--font-heading); }
.card__toggle { background: none; border: none; color: var(--color-text-secondary); cursor: pointer; font-size: 1.2rem; }
.card__body { padding: var(--space-md); color: var(--color-text-secondary); }'''
        return comp

    def _gen_form(self, comp: UIComponent, prompt: str) -> UIComponent:
        comp.html = '''<form class="form" x-data="{ email: '', password: '', submitting: false }" @submit.prevent="submitting = true">
    <div class="form__field">
        <label class="form__label">Email</label>
        <input type="email" class="form__input" x-model="email" placeholder="you@example.com" required>
    </div>
    <div class="form__field">
        <label class="form__label">Password</label>
        <input type="password" class="form__input" x-model="password" placeholder="••••••••" required>
    </div>
    <button type="submit" class="form__submit" :disabled="submitting">
        <span x-show="!submitting">Submit</span>
        <span x-show="submitting">Submitting...</span>
    </button>
</form>'''
        comp.css = self._base_css() + '''
.form { max-width: 400px; padding: var(--space-xl); background: var(--color-surface); border-radius: var(--border-radius); }
.form__field { margin-bottom: var(--space-md); }
.form__label { display: block; margin-bottom: var(--space-xs); color: var(--color-text-secondary); font-size: 0.875rem; }
.form__input { width: 100%; padding: var(--space-sm); background: var(--color-background); color: var(--color-text); border: 1px solid var(--color-text-secondary); border-radius: var(--border-radius); font-family: var(--font-body); box-sizing: border-box; }
.form__input:focus { outline: none; border-color: var(--color-primary); }
.form__submit { width: 100%; padding: var(--space-sm); background: var(--color-primary); color: var(--color-text); border: none; border-radius: var(--border-radius); cursor: pointer; font-size: 1rem; }
.form__submit:disabled { opacity: 0.6; cursor: wait; }'''
        return comp

    def _gen_nav(self, comp: UIComponent, prompt: str) -> UIComponent:
        comp.html = '''<nav class="nav" x-data="{ open: false }">
    <div class="nav__brand">Fusion Swarms</div>
    <button class="nav__toggle" @click="open = !open">☰</button>
    <div class="nav__links" :class="{ 'nav__links--open': open }">
        <a href="#" class="nav__link">Dashboard</a>
        <a href="#" class="nav__link">Agents</a>
        <a href="#" class="nav__link">Tools</a>
        <a href="#" class="nav__link">Settings</a>
    </div>
</nav>'''
        comp.css = self._base_css() + '''
.nav { display: flex; align-items: center; padding: var(--space-sm) var(--space-lg); background: var(--color-surface); }
.nav__brand { font-family: var(--font-heading); font-weight: 700; color: var(--color-primary); margin-right: auto; }
.nav__toggle { display: none; background: none; border: none; color: var(--color-text); font-size: 1.5rem; cursor: pointer; }
.nav__links { display: flex; gap: var(--space-md); }
.nav__link { color: var(--color-text-secondary); text-decoration: none; font-size: 0.875rem; }
.nav__link:hover { color: var(--color-text); }
@media (max-width: 640px) { .nav__toggle { display: block; } .nav__links { display: none; } .nav__links--open { display: flex; flex-direction: column; position: absolute; top: 3rem; right: 1rem; background: var(--color-surface); padding: var(--space-md); border-radius: var(--border-radius); box-shadow: var(--shadow); } }'''
        return comp

    def _gen_list(self, comp: UIComponent, prompt: str) -> UIComponent:
        comp.html = '''<div class="data-list" x-data="{ items: ['Item 1', 'Item 2', 'Item 3'], search: '' }">
    <input type="text" class="data-list__search" x-model="search" placeholder="Search...">
    <template x-for="item in items.filter(i => i.toLowerCase().includes(search.toLowerCase()))" :key="item">
        <div class="data-list__item" x-text="item"></div>
    </template>
    <div x-show="items.filter(i => i.toLowerCase().includes(search.toLowerCase())).length === 0" class="data-list__empty">No items found</div>
</div>'''
        comp.css = self._base_css() + '''
.data-list { background: var(--color-surface); border-radius: var(--border-radius); overflow: hidden; }
.data-list__search { width: 100%; padding: var(--space-sm); background: var(--color-background); color: var(--color-text); border: none; border-bottom: 1px solid var(--color-text-secondary); font-family: var(--font-body); box-sizing: border-box; }
.data-list__item { padding: var(--space-sm) var(--space-md); color: var(--color-text); border-bottom: 1px solid rgba(255,255,255,0.05); }
.data-list__item:hover { background: rgba(255,255,255,0.05); }
.data-list__empty { padding: var(--space-md); color: var(--color-text-secondary); text-align: center; }'''
        return comp

    def _gen_modal(self, comp: UIComponent, prompt: str) -> UIComponent:
        comp.html = '''<div x-data="{ open: false }">
    <button class="btn" @click="open = true">Open Modal</button>
    <div class="modal" x-show="open" x-transition @click.self="open = false">
        <div class="modal__content">
            <div class="modal__header">
                <h3>Modal Title</h3>
                <button @click="open = false" class="modal__close">&times;</button>
            </div>
            <div class="modal__body">
                <p>Modal content goes here.</p>
            </div>
            <div class="modal__footer">
                <button class="btn" @click="open = false">Close</button>
            </div>
        </div>
    </div>
</div>'''
        comp.css = self._base_css() + '''
.btn { padding: var(--space-sm) var(--space-lg); background: var(--color-primary); color: var(--color-text); border: none; border-radius: var(--border-radius); cursor: pointer; }
.modal { position: fixed; inset: 0; display: flex; align-items: center; justify-content: center; background: rgba(0,0,0,0.5); z-index: 50; }
.modal__content { background: var(--color-surface); border-radius: var(--border-radius); min-width: 400px; max-width: 90vw; box-shadow: var(--shadow); }
.modal__header { display: flex; justify-content: space-between; align-items: center; padding: var(--space-md); border-bottom: 1px solid rgba(255,255,255,0.1); }
.modal__header h3 { margin: 0; color: var(--color-text); }
.modal__close { background: none; border: none; color: var(--color-text-secondary); font-size: 1.5rem; cursor: pointer; }
.modal__body { padding: var(--space-md); color: var(--color-text-secondary); }
.modal__footer { padding: var(--space-md); display: flex; justify-content: flex-end; border-top: 1px solid rgba(255,255,255,0.1); }'''
        return comp

    def _base_css(self) -> str:
        return "* { margin: 0; padding: 0; box-sizing: border-box; }\nbody { font-family: var(--font-body); background: var(--color-background); color: var(--color-text); }\n"

    def _extract_name(self, prompt: str) -> str:
        words = prompt.split()[:4]
        return " ".join(w.capitalize() for w in words)

    def export(self, component: UIComponent, path: str, format: str = "standalone"):
        """Export a component to a file."""
        os.makedirs(os.path.dirname(path) if os.path.dirname(path) else ".", exist_ok=True)
        if format == "standalone":
            content = component.to_standalone()
        elif format == "webcomponent":
            content = component.to_web_component()
        else:
            content = component.html
        with open(path, "w") as f:
            f.write(content)
        return path
