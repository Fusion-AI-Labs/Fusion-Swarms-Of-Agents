"""
Extension: Register any v1 API routes added after server start.
Flask with use_reloader=False cannot hot-reload new route files.
This runs once on agent 0's first message loop iteration and
dynamically registers any missing *_v1.py route modules.
"""

from python.helpers.extension import Extension
from python.helpers.print_style import PrintStyle
from python.helpers.types import LoopData

_routes_checked = False


class RegisterLateRoutes(Extension):
    async def execute(self, loop_data: LoopData = LoopData(), **kwargs):
        global _routes_checked

        if self.agent.number != 0 or _routes_checked:
            return

        _routes_checked = True

        try:
            import importlib
            import glob as _glob
            import os
            from python.helpers.files import get_abs_path

            from run_ui import webapp

            existing = set(rule.endpoint for rule in webapp.url_map.iter_rules())

            v1_dir = get_abs_path("python/api")
            pattern = os.path.join(v1_dir, "*_v1.py")
            registered = []

            for filepath in sorted(_glob.glob(pattern)):
                basename = os.path.basename(filepath)
                module_name = "python.api." + basename[:-3]

                try:
                    mod = importlib.import_module(module_name)
                except Exception:
                    continue

                for attr_name in dir(mod):
                    if attr_name.startswith("register_") and attr_name.endswith("_routes"):
                        fn = getattr(mod, attr_name)
                        if callable(fn):
                            try:
                                fn(webapp)
                                after = set(rule.endpoint for rule in webapp.url_map.iter_rules())
                                new = after - existing
                                if new:
                                    registered.append(f"{basename}: {', '.join(sorted(new))}")
                                    existing = after
                            except Exception:
                                pass

            if registered:
                PrintStyle(font_color="#00BFFF", bold=True, padding=False).print(
                    f"[Late Routes] Registered {len(registered)} new route module(s):"
                )
                for r in registered:
                    PrintStyle(font_color="#00BFFF", padding=False).print(f"  + {r}")
            else:
                PrintStyle(font_color="gray", padding=False).print(
                    "[Late Routes] All v1 routes already registered."
                )

        except Exception as e:
            PrintStyle().error(f"[Late Routes] Failed: {e}")
