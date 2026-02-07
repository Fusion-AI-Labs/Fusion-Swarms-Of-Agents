#!/usr/bin/env python3
"""
Hot-patch the running Fusion Swarms UI without browser refresh.
Reloads CSS and re-renders existing process steps with updated JS.

Usage: python hot_patch_ui.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from python.helpers.socket_handler import get_socketio

def hot_patch():
    sio = get_socketio()
    if not sio:
        print("SocketIO not initialized. Trying direct emit...")
        # Fallback: connect as client
        import socketio as sio_client
        client = sio_client.Client()
        try:
            port = os.environ.get("WEB_UI_PORT", "9009")
            client.connect(f"http://localhost:{port}")
            client.emit("hot_patch", {
                "css": True,
                "js": RE_RENDER_JS,
            })
            import time; time.sleep(1)
            client.disconnect()
            print("Hot patch sent via client connection.")
        except Exception as e:
            print(f"Failed: {e}")
            print("\nAlternative: paste this into browser console:")
            print("  window._fusionSocket.emit('hot_patch_request', {})")
        return

    sio.emit("hot_patch", {
        "css": True,
        "js": RE_RENDER_JS,
    })
    print("Hot patch broadcast sent to all clients.")


# JS to re-render existing process step content with new markdown/code formatting
RE_RENDER_JS = """
(function() {
  // Force reload messages.js module by importing fresh copy
  const ts = Date.now();

  // Re-highlight all existing plain-text code blocks in process steps
  const steps = document.querySelectorAll('.process-step-detail-content');
  let fixed = 0;

  steps.forEach(step => {
    // Find tool-arg-values that are plain text but contain code
    step.querySelectorAll('.tool-arg-value:not(.tool-arg-code-block)').forEach(val => {
      const text = val.textContent || '';
      if (text.includes('\\n') && text.length > 200) {
        val.classList.add('step-kvp-value-rich');
        val.style.gridColumn = '1 / -1';
        // Wrap in pre/code
        const pre = document.createElement('pre');
        pre.classList.add('lp-neon-code', 'tool-args-code');
        pre.style.maxHeight = '70vh';
        pre.style.overflowY = 'auto';
        pre.style.borderRadius = '6px';
        pre.style.fontSize = '0.78rem';
        pre.style.lineHeight = '1.5';
        const code = document.createElement('code');
        code.textContent = text;
        pre.appendChild(code);
        val.textContent = '';
        val.appendChild(pre);
        fixed++;
      }
    });

    // Find plain step-kvp-values with multi-line content
    step.querySelectorAll('.step-kvp-value').forEach(val => {
      const text = val.textContent || '';
      if (text.includes('\\n') && text.length > 120 && !val.querySelector('pre') && !val.classList.contains('step-kvp-value-rich')) {
        val.classList.add('step-kvp-value-rich');
        val.style.gridColumn = '1 / -1';
        val.style.whiteSpace = 'normal';
        val.style.opacity = '1';
        val.style.fontSize = '0.8rem';
        val.style.lineHeight = '1.6';
        // Simple markdown-like rendering
        let html = text
          .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
          .replace(/```([\\s\\S]*?)```/g, '<pre class="lp-neon-code"><code>$1</code></pre>')
          .replace(/`([^`]+)`/g, '<code style="background:rgba(255,255,255,0.06);padding:1px 5px;border-radius:3px">$1</code>')
          .replace(/^- (.+)$/gm, '<li>$1</li>')
          .replace(/^(#{1,3}) (.+)$/gm, (m, h, t) => '<h' + h.length + ' style="margin:4px 0;font-size:0.85rem">' + t + '</h' + h.length + '>')
          .replace(/\\n/g, '<br>');
        if (html.includes('<li>')) html = '<ul style="margin:4px 0;padding-left:1.5em">' + html + '</ul>';
        val.innerHTML = html;
        fixed++;
      }
    });

    // Fix terminal-output blocks that are just textContent
    step.querySelectorAll('.terminal-output:not(.lp-neon-code)').forEach(pre => {
      if (pre.textContent && pre.textContent.length > 80) {
        pre.classList.add('lp-neon-code');
        pre.style.lineHeight = '1.5';
        pre.style.fontSize = '0.78rem';
        fixed++;
      }
    });
  });

  console.log('[HOT_PATCH] Re-rendered ' + fixed + ' elements');
})();
"""


if __name__ == "__main__":
    hot_patch()
