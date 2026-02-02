#!/usr/bin/env python3
"""GOD Model UI Display - Trained image and content presentation"""
import base64
import os

class UI:
    """Trained UI presentation system"""

    @staticmethod
    def present_image(path, title="Image"):
        """Present an image with proper UI formatting"""
        if not os.path.exists(path):
            return f"[Image not found: {path}]"

        with open(path, 'rb') as f:
            data = f.read()

        b64 = base64.b64encode(data).decode()
        size_kb = len(data) / 1024

        # Return markdown-style image reference that UI can render
        return {
            'type': 'image',
            'path': path,
            'title': title,
            'size_kb': round(size_kb, 2),
            'base64': b64,
            'format': 'png' if path.endswith('.png') else 'jpeg'
        }

    @staticmethod
    def present_screenshot(path, description=""):
        """Present screenshot with GOD Model styling"""
        if not os.path.exists(path):
            return f"[Screenshot not found: {path}]"

        with open(path, 'rb') as f:
            data = f.read()

        b64 = base64.b64encode(data).decode()

        html = f"""<div style="border:3px solid #0066ff;border-radius:12px;padding:16px;background:linear-gradient(135deg,#1a1a2e 0%,#16213e 100%);margin:10px 0;">
  <div style="background:#0066ff;color:#fff;display:inline-block;padding:6px 14px;border-radius:6px;font-weight:bold;font-size:13px;margin-bottom:12px;">🔵 GOD MODEL SCREENSHOT</div>
  <img src="data:image/png;base64,{b64}" style="width:100%;border-radius:8px;box-shadow:0 4px 20px rgba(0,0,0,0.4);" />
  <div style="margin-top:12px;color:#888;font-size:12px;">{len(data):,} bytes | {description}</div>
</div>"""

        return html

    @staticmethod
    def card(title, content, icon="🔷"):
        """Present information card"""
        return f"""<div style="background:linear-gradient(135deg,#667eea 0%,#764ba2 100%);color:#fff;padding:20px;border-radius:16px;margin:12px 0;box-shadow:0 8px 32px rgba(102,126,234,0.3);">
  <div style="font-size:20px;font-weight:bold;margin-bottom:10px;">{icon} {title}</div>
  <div style="opacity:0.95;line-height:1.6;">{content}</div>
</div>"""

    @staticmethod
    def code_block(code, language="python"):
        """Present code with syntax highlighting"""
        escaped = code.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')
        return f"""<pre style="background:#0d1117;color:#c9d1d9;padding:20px;border-radius:12px;overflow-x:auto;font-family:'SF Mono',monospace;font-size:13px;line-height:1.5;border:1px solid #30363d;"><code>{escaped}</code></pre>"""

    @staticmethod
    def metric(label, value, unit=""):
        """Present metric card"""
        return f"""<div style="display:inline-block;background:#1a1a2e;border:2px solid #0066ff;padding:16px 24px;border-radius:12px;margin:8px;text-align:center;min-width:120px;">
  <div style="color:#888;font-size:12px;text-transform:uppercase;letter-spacing:1px;">{label}</div>
  <div style="color:#fff;font-size:28px;font-weight:bold;margin-top:8px;">{value}<span style="font-size:14px;color:#888;margin-left:4px;">{unit}</span></div>
</div>"""

# Quick access functions
def show_image(path, title="Image"):
    return UI.present_image(path, title)

def show_screenshot(path, desc=""):
    return UI.present_screenshot(path, desc)

def show_card(title, content, icon="🔷"):
    return UI.card(title, content, icon)

def show_code(code, lang="python"):
    return UI.code_block(code, lang)

def show_metric(label, value, unit=""):
    return UI.metric(label, value, unit)
