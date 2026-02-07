"""
Hot-patch API endpoint: reloads CSS and re-renders content in all connected browsers.
GET /api/v1/hot-patch — triggers CSS reload + JS re-render via SocketIO broadcast.
"""
from flask import Flask, jsonify
from python.helpers.socket_handler import get_socketio


def register_hot_patch_routes(app: Flask):
    @app.route("/api/v1/hot-patch", methods=["GET", "POST"])
    def hot_patch():
        sio = get_socketio()
        if not sio:
            return jsonify({"error": "SocketIO not available"}), 503

        sio.emit("hot_patch", {
            "css": True,
            "js": _RE_RENDER_JS,
        })
        return jsonify({"status": "ok", "message": "Hot patch broadcast sent"})


_RE_RENDER_JS = r"""
(function() {
  var fixed = 0;
  var steps = document.querySelectorAll('.process-step-detail-content');

  steps.forEach(function(step) {
    // Fix tool-arg-values with code content rendered as plain text
    step.querySelectorAll('.tool-arg-value:not(.tool-arg-code-block)').forEach(function(val) {
      var text = val.textContent || '';
      if (text.indexOf('\n') !== -1 && text.length > 200) {
        val.classList.add('tool-arg-code-block');
        val.style.gridColumn = '1 / -1';
        val.style.marginTop = '4px';
        val.style.opacity = '1';
        var pre = document.createElement('pre');
        pre.classList.add('lp-neon-code', 'tool-args-code');
        pre.style.maxHeight = '70vh';
        pre.style.overflowY = 'auto';
        pre.style.borderRadius = '6px';
        pre.style.fontSize = '0.78rem';
        pre.style.lineHeight = '1.5';
        var code = document.createElement('code');
        code.textContent = text;
        pre.appendChild(code);
        val.textContent = '';
        val.appendChild(pre);
        fixed++;
      }
    });

    // Fix step-kvp-values with multi-line text (render with line breaks and structure)
    step.querySelectorAll('.step-kvp-value').forEach(function(val) {
      var text = val.textContent || '';
      if (text.indexOf('\n') !== -1 && text.length > 120 && !val.querySelector('pre') && !val.classList.contains('step-kvp-value-rich')) {
        val.classList.add('step-kvp-value-rich');
        val.style.gridColumn = '1 / -1';
        val.style.whiteSpace = 'normal';
        val.style.opacity = '1';
        val.style.fontSize = '0.8rem';
        val.style.lineHeight = '1.6';
        var html = text
          .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
          .replace(/```([\s\S]*?)```/g, '<pre class="lp-neon-code" style="margin:6px 0;border-radius:6px;max-height:60vh;overflow-y:auto"><code>$1</code></pre>')
          .replace(/`([^`]+)`/g, '<code style="background:rgba(255,255,255,0.06);padding:1px 5px;border-radius:3px;font-size:0.78rem">$1</code>')
          .replace(/^- (.+)$/gm, '<li>$1</li>')
          .replace(/^(#{1,3}) (.+)$/gm, function(m, h, t) {
            return '<h' + h.length + ' style="margin:4px 0;font-size:0.85rem">' + t + '</h' + h.length + '>';
          })
          .replace(/\n/g, '<br>');
        if (html.indexOf('<li>') !== -1) {
          html = html.replace(/(<li>.*?<\/li>)+/g, '<ul style="margin:4px 0;padding-left:1.5em">$&</ul>');
        }
        val.innerHTML = html;
        fixed++;
      }
    });

    // Fix terminal-output blocks — add neon styling
    step.querySelectorAll('.terminal-output:not(.lp-neon-code)').forEach(function(pre) {
      if (pre.textContent && pre.textContent.length > 80) {
        pre.classList.add('lp-neon-code');
        pre.style.lineHeight = '1.5';
        pre.style.fontSize = '0.78rem';
        fixed++;
      }
    });
  });

  console.log('[HOT_PATCH] Re-rendered ' + fixed + ' elements in existing messages');
})();
"""
