import asyncio
import python.security.network_guard  # ACTIVE DEFENSE
python.security.network_guard.patch_all()     # ENGAGE FIREWALL
from datetime import timedelta
import datetime
import json
import os
import sys
import secrets
import hashlib
import time
import socket
import struct
from functools import wraps
import threading

# ══════════════════════════════════════════════════════════════════════
# ██  FAISS PERMANENTLY DISABLED — DO NOT CHANGE WITHOUT CREATOR PERMISSION  ██
# ══════════════════════════════════════════════════════════════════════
# FAISS caused SIGSEGV crashes from MKL threading conflicts.
# Rust memory system (SQLite + FTS5, port 37778) is the SOLE memory backend.
# All memory persistence flows through archivist.py → Rust API.
# FAISS code paths are dead code — db.insert_text() and
# db.delete_documents_by_query() are no-ops when this is set.
#
# DO NOT set this to "0". DO NOT remove this line.
# Authorized by: Creator — 2026-02-07
# ══════════════════════════════════════════════════════════════════════
os.environ["FAISS_DISABLED"] = "1"  # LOCKED — Creator authorization required to change
os.environ["MKL_THREADING_LAYER"] = "SEQUENTIAL"
os.environ["MKL_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["NUMEXPR_NUM_THREADS"] = "1"
os.environ["VECLIB_MAXIMUM_THREADS"] = "1"
os.environ["KMP_INIT_AT_FORK"] = "FALSE"

# ── Faulthandler: dump Python traceback on SIGSEGV ──────────────────
# This writes the Python-level call stack to a file on crash.
import faulthandler as _fh
_crash_file = open("/tmp/server_crash_traceback.txt", "w")
_fh.enable(file=_crash_file, all_threads=True)
_fh.dump_traceback_later(timeout=300, repeat=True, file=_crash_file)  # also dump every 5m
print("[DIAG] faulthandler enabled → /tmp/server_crash_traceback.txt", flush=True)

# import eventlet
# eventlet.monkey_patch()

from flask import Flask, request, Response, session, redirect, url_for, render_template_string, jsonify
from werkzeug.wrappers.response import Response as BaseResponse
import initialize
from python.helpers import files, git, mcp_server, fasta2a_server
from python.helpers.files import get_abs_path
from python.helpers import runtime, dotenv, process, socket_handler
from python.helpers.extract_tools import load_classes_from_folder
from python.helpers.api import ApiHandler
from python.helpers.print_style import PrintStyle
from python.helpers import login

# ── Force torch single-threaded to prevent MKL SIGSEGV ─────────────
try:
    import torch
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    print(f"[DIAG] torch threads: intra={torch.get_num_threads()}, inter={torch.get_num_interop_threads()}, MKL={torch.backends.mkl.is_available()}", flush=True)
except ImportError:
    pass

# disable logging
import logging
logging.getLogger().setLevel(logging.WARNING)

# ── Crash diagnostics ─────────────────────────────────────────────
# Catch unhandled signals and thread exceptions to diagnose crashes.
import signal as _signal
import atexit as _atexit

def _signal_handler(signum, frame):
    sig_name = _signal.Signals(signum).name if hasattr(_signal, 'Signals') else str(signum)
    print(f"\n[CRASH DIAG] Received signal {sig_name} ({signum})", flush=True)
    import traceback
    traceback.print_stack(frame)
    sys.exit(128 + signum)

for _sig in (_signal.SIGTERM, _signal.SIGINT, _signal.SIGHUP):
    try:
        _signal.signal(_sig, _signal_handler)
    except (OSError, ValueError):
        pass

def _exit_handler():
    print("[CRASH DIAG] Python process exiting (atexit)", flush=True)

_atexit.register(_exit_handler)

def _thread_exception_handler(args):
    print(f"[CRASH DIAG] Unhandled exception in thread '{args.thread.name}': {args.exc_type.__name__}: {args.exc_value}", flush=True)
    import traceback
    traceback.print_exception(args.exc_type, args.exc_value, args.exc_tb)

threading.excepthook = _thread_exception_handler
# logging.getLogger('socketio').setLevel(logging.ERROR)
# logging.getLogger('engineio').setLevel(logging.ERROR)


# Set the new timezone to 'UTC'
os.environ["TZ"] = "UTC"
os.environ["TOKENIZERS_PARALLELISM"] = "false"
# Apply the timezone change
if hasattr(time, 'tzset'):
    time.tzset()

# initialize the internal Flask server
webapp = Flask("app", static_folder=get_abs_path("./webui"), static_url_path="/")
webapp.secret_key = os.getenv("FLASK_SECRET_KEY") or secrets.token_hex(32)
webapp.config.update(
    JSON_SORT_KEYS=False,
    SESSION_COOKIE_NAME="session_" + runtime.get_runtime_id(),  # bind the session cookie name to runtime id to prevent session collision on same host
    SESSION_COOKIE_SAMESITE="Strict",
    SESSION_PERMANENT=True,
    PERMANENT_SESSION_LIFETIME=timedelta(days=1),
    MAX_CONTENT_LENGTH=10 * 1024 * 1024 * 1024,  # 10 GB max request body
)

# ── 404 error handler ─────────────────────────────────────────────
# Without this, missing static files (like deleted splash PNGs still cached
# in the browser) throw unhandled werkzeug.exceptions.NotFound that crash
# Flask-SocketIO's event loop. This returns a clean JSON 404 instead.
@webapp.errorhandler(404)
def handle_404(e):
    from flask import jsonify
    return jsonify({"error": "not_found", "path": request.path}), 404

@webapp.errorhandler(500)
def handle_500(e):
    from flask import jsonify
    return jsonify({"error": "internal_error"}), 500

# Enable CORS — restricted to localhost origins (not wildcard)
from flask_cors import CORS

def _get_allowed_origins():
    """Build allowed origins list from env or default to localhost."""
    custom = dotenv.get_dotenv_value("ALLOWED_ORIGINS")
    if custom:
        return [o.strip() for o in custom.split(",") if o.strip()]
    # Default: localhost on common dev ports
    return [
        "http://localhost:*",
        "http://127.0.0.1:*",
        "https://localhost:*",
        "https://127.0.0.1:*",
    ]

def _get_socketio_origins():
    """Socket.IO doesn't support wildcard patterns — expand to exact origins."""
    custom = dotenv.get_dotenv_value("ALLOWED_ORIGINS")
    if custom:
        return [o.strip() for o in custom.split(",") if o.strip()]
    port = dotenv.get_dotenv_value("WEB_UI_PORT") or "9009"
    return [
        f"http://localhost:{port}",
        f"http://127.0.0.1:{port}",
        f"https://localhost:{port}",
        f"https://127.0.0.1:{port}",
    ]

CORS(webapp, resources={r"/*": {"origins": _get_allowed_origins()}}, supports_credentials=True)

# Enable gzip compression for JSON/text responses to reduce transfer size
import gzip as _gzip
@webapp.after_request
def compress_response(response):
    # Logo video + splash images: aggressive immutable cache (1 year).
    # The logo animation is a single WebM video (Video/Logo/logo-animation.webm).
    # Original PNG frames kept in webui/splash_images/ as backup.
    # See welcome-screen.html comments for full replacement/conversion guide.
    if request.path.startswith('/Video/Logo/') or request.path.startswith('/splash_images/'):
        response.headers['Cache-Control'] = 'public, max-age=31536000, immutable'
        return response
    # Never compress WebSocket upgrade responses — gzipping the raw frames
    # corrupts the frame header and causes "Invalid frame header" errors.
    if request.headers.get('Upgrade', '').lower() == 'websocket':
        return response
    # Skip Socket.IO / Engine.IO transport paths — engine.io handles its own encoding
    # Must check BEFORE content-length or accept-encoding to prevent any compression
    if request.path.startswith('/socket.io') or 'EIO=' in (request.query_string.decode('utf-8', errors='ignore')):
        return response
    if (response.content_length and response.content_length < 1024):
        return response
    if 'gzip' not in (request.headers.get('Accept-Encoding', '')):
        return response
    if 'gzip' in (response.headers.get('Content-Encoding') or ''):
        return response
    content_type = response.content_type or ''
    if any(t in content_type for t in ['json', 'text', 'javascript', 'css', 'html', 'xml']):
        try:
            data = response.get_data()
            if len(data) > 500:
                compressed = _gzip.compress(data, compresslevel=1)  # fast compression
                response.set_data(compressed)
                response.headers['Content-Encoding'] = 'gzip'
                response.headers['Content-Length'] = len(compressed)
                response.headers['Vary'] = 'Accept-Encoding'
        except Exception:
            pass
    return response

# Serve Video/Logo/ directory for the logo animation WebM file.
# This is outside the webui/ static folder so it needs its own route.
# See welcome-screen.html for full documentation on replacing the logo.
from flask import send_from_directory as _send_from_dir
@webapp.route('/Video/Logo/<path:filename>')
def serve_logo_video(filename):
    video_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'Video', 'Logo')
    return _send_from_dir(video_dir, filename)

# Import and Initialize AutomationAPI
from python.api.automation import AutomationAPI
AutomationAPI(webapp)

# Initialize SocketIO
# Use threading mode which supports WebSockets via simple-websocket if installed,
# and is compatible with Flask's async route handling (via asgiref)
socketio = socket_handler.init_socketio(
    webapp,
    async_mode='threading',
    cors_allowed_origins=_get_socketio_origins(),
    ping_timeout=30,               # detect dead connections (generous to avoid false drops)
    ping_interval=10,              # keep-alive every 10s (was 5s — reduced overhead)
    max_http_buffer_size=50 * 1024 * 1024,  # 50 MB max message size (was 10GB — unreasonable)
    logger=False,
    engineio_logger=False,
    transports=['websocket', 'polling'],  # prefer websocket, fallback to polling
)

# Import socket_io module to register event handlers
import python.api.socket_io

# --- ADVERSARIAL DASHBOARD REGISTRATION ---
try:
    from python.api.dashboard_v1 import dashboard_bp
    webapp.register_blueprint(dashboard_bp)
    print("✓ Adversarial Dashboard registered at /dashboard/adversarial")
except Exception as e:
    print(f"Failed to register Adversarial Dashboard: {e}")
# ------------------------------------------

lock = threading.Lock()

# Set up basic authentication for UI and API but not MCP
# basic_auth = BasicAuth(webapp)


def is_loopback_address(address):
    loopback_checker = {
        socket.AF_INET: lambda x: struct.unpack("!I", socket.inet_aton(x))[0]
        >> (32 - 8)
        == 127,
        socket.AF_INET6: lambda x: x == "::1",
    }
    address_type = "hostname"
    try:
        socket.inet_pton(socket.AF_INET6, address)
        address_type = "ipv6"
    except socket.error:
        try:
            socket.inet_pton(socket.AF_INET, address)
            address_type = "ipv4"
        except socket.error:
            address_type = "hostname"

    if address_type == "ipv4":
        return loopback_checker[socket.AF_INET](address)
    elif address_type == "ipv6":
        return loopback_checker[socket.AF_INET6](address)
    else:
        for family in (socket.AF_INET, socket.AF_INET6):
            try:
                r = socket.getaddrinfo(address, None, family, socket.SOCK_STREAM)
            except socket.gaierror:
                return False
            for family, _, _, _, sockaddr in r:
                if not loopback_checker[family](sockaddr[0]):
                    return False
        return True

def requires_api_key(f):
    @wraps(f)
    async def decorated(*args, **kwargs):
        # Use the auth token from settings (same as MCP server)
        from python.helpers.settings import get_settings
        valid_api_key = get_settings()["mcp_server_token"]

        if api_key := request.headers.get("X-API-KEY"):
            if api_key != valid_api_key:
                return Response("Invalid API key", 401)
        elif request.json and request.json.get("api_key"):
            api_key = request.json.get("api_key")
            if api_key != valid_api_key:
                return Response("Invalid API key", 401)
        else:
            return Response("API key required", 401)
        return await f(*args, **kwargs)

    return decorated


# allow only loopback addresses
def requires_loopback(f):
    @wraps(f)
    async def decorated(*args, **kwargs):
        if not is_loopback_address(request.remote_addr):
            return Response(
                "Access denied.",
                403,
                {},
            )
        return await f(*args, **kwargs)

    return decorated


# require authentication for handlers
def requires_auth(f):
    @wraps(f)
    async def decorated(*args, **kwargs):
        user_pass_hash = login.get_credentials_hash()
        # If no auth is configured, just proceed
        if not user_pass_hash:
            return await f(*args, **kwargs)

        if session.get('authentication') != user_pass_hash:
            return redirect(url_for('login_handler'))
        
        return await f(*args, **kwargs)

    return decorated

def csrf_protect(f):
    @wraps(f)
    async def decorated(*args, **kwargs):
        token = session.get("csrf_token")
        header = request.headers.get("X-CSRF-Token")
        cookie = request.cookies.get("csrf_token_" + runtime.get_runtime_id())
        sent = header or cookie
        if not token or not sent or token != sent:
            return Response("CSRF token missing or invalid", 403)
        return await f(*args, **kwargs)

    return decorated

@webapp.route("/login", methods=["GET", "POST"])
async def login_handler():
    error = None
    if request.method == 'POST':
        user = dotenv.get_dotenv_value("AUTH_LOGIN")
        password = dotenv.get_dotenv_value("AUTH_PASSWORD")
        
        if request.form['username'] == user and request.form['password'] == password:
            session['authentication'] = login.get_credentials_hash()
            return redirect(url_for('serve_index'))
        else:
            error = 'Invalid Credentials. Please try again.'
            
    login_page_content = files.read_file("webui/login.html")
    return render_template_string(login_page_content, error=error)

@webapp.route("/logout")
async def logout_handler():
    session.pop('authentication', None)
    return redirect(url_for('login_handler'))

# Global error handler to log unhandled 500 errors with full traceback
@webapp.errorhandler(500)
def handle_500_error(e):
    import traceback
    tb = traceback.format_exc()
    PrintStyle.error(f"Unhandled 500 error: {e}\n{tb}")
    logging.getLogger("flask.500").error("Unhandled 500: %s\n%s", e, tb)
    return Response(
        response=f"Internal Server Error: {e}",
        status=500,
        mimetype="text/plain",
    )

@webapp.errorhandler(Exception)
def handle_exception(e):
    import traceback
    tb = traceback.format_exc()
    PrintStyle.error(f"Unhandled exception: {e}\n{tb}")
    logging.getLogger("flask.error").error("Unhandled exception: %s\n%s", e, tb)
    return Response(
        response=f"Internal Server Error: {e}",
        status=500,
        mimetype="text/plain",
    )

# HTML Extractor API endpoint
@webapp.route("/api/extract/html", methods=["POST"])
def extract_html():
    """Extract structured data from HTML using Fusion HTML Extractor + Ollama LLM"""
    import asyncio
    try:
        from fusion_core import HtmlExtractor
        
        data = request.get_json() or {}
        html = data.get("html", "")
        schema = data.get("schema", "{}")
        model = data.get("model", None)
        
        if not html:
            return jsonify({"error": "No HTML provided"}), 400
        
        # Clean HTML first (optional but recommended)
        clean_html = HtmlExtractor.clean_html(html) if data.get("clean", True) else html
        
        # Get provider config
        config = HtmlExtractor.get_provider_config()
        
        # If no schema provided or just testing, return cleaning results
        if not schema or schema == "{}" or data.get("mode") == "clean":
            return jsonify({
                "success": True,
                "mode": "clean",
                "cleaned_html": clean_html[:2000] + "..." if len(clean_html) > 2000 else clean_html,
                "original_length": len(html),
                "cleaned_length": len(clean_html),
                "config": config
            }), 200
        
        # Perform real extraction with Ollama
        async def do_extraction():
            extractor = HtmlExtractor(model)
            return await extractor.extract(clean_html, schema)
        
        # Run async extraction
        try:
            loop = asyncio.get_event_loop()
            result = loop.run_until_complete(do_extraction())
            
            return jsonify({
                "success": True,
                "mode": "extract",
                "data": result,
                "cleaned_length": len(clean_html),
                "config": config
            }), 200
        except Exception as e:
            return jsonify({
                "success": False,
                "error": str(e),
                "note": "Make sure Ollama is running and model is available"
            }), 500
        
    except ImportError as e:
        return jsonify({"error": f"Fusion Core not available: {str(e)}"}), 503
    except Exception as e:
        logging.getLogger("html_extractor").error("Extraction failed: %s", e)
        return jsonify({"error": str(e)}), 500

# HTML Extractor Demo Page
@webapp.route("/html-extractor-demo", methods=["GET"])
async def html_extractor_demo():
    """Demo page for Fusion HTML Extractor"""
    html = '''<!DOCTYPE html>
<html>
<head>
    <title>Fusion HTML Extractor - Demo</title>
    <meta charset="UTF-8">
    <style>
        body { font-family: system-ui, sans-serif; background: #0f0f0f; color: #e0e0e0; padding: 20px; max-width: 1200px; margin: 0 auto; }
        h1 { color: #00ff88; border-bottom: 2px solid #00ff88; padding-bottom: 10px; }
        h2 { color: #00ccff; margin-top: 30px; }
        .section { background: #1a1a1a; padding: 20px; border-radius: 8px; margin: 20px 0; border: 1px solid #333; }
        textarea { width: 100%; height: 150px; background: #0a0a0a; color: #0f0; border: 1px solid #333; padding: 10px; font-family: monospace; font-size: 12px; resize: vertical; }
        button { background: #00ff88; color: #000; border: none; padding: 12px 24px; font-size: 16px; font-weight: bold; cursor: pointer; border-radius: 4px; margin: 10px 5px; }
        button:hover { background: #00cc66; }
        pre { background: #0a0a0a; padding: 15px; border-radius: 4px; overflow-x: auto; border: 1px solid #333; font-size: 12px; }
        .status { padding: 10px; margin: 10px 0; border-radius: 4px; }
        .status.success { background: #004411; color: #0f0; border: 1px solid #0f0; }
        .status.error { background: #440011; color: #f55; border: 1px solid #f55; }
        .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
        label { display: block; margin: 10px 0 5px; color: #888; }
        .info { color: #888; font-size: 14px; }
        code { background: #333; padding: 2px 6px; border-radius: 3px; font-family: monospace; }
    </style>
</head>
<body>
    <h1>🔍 Fusion HTML Extractor Demo</h1>
    <p class="info">Powered by Rust + PyO3 | Ollama Integration | Schema-Guided Extraction</p>
    
    <div class="section">
        <h2>Step 1: Provider Config</h2>
        <button onclick="loadConfig()">Load Config</button>
        <pre id="config-output">Click "Load Config" to see provider settings...</pre>
    </div>
    
    <div class="section">
        <h2>Step 2: Paste Your HTML</h2>
        <label>Input HTML to clean/extract:</label>
        <textarea id="html-input" placeholder="Paste HTML content here..."></textarea>
        <button onclick="cleanHTML()">1. Clean HTML</button>
        <div id="clean-status"></div>
        <pre id="clean-output">Cleaned HTML will appear here...</pre>
    </div>
    
    <div class="section">
        <h2>Step 3: Define Extraction Schema</h2>
        <label>JSON Schema (what fields to extract from HTML):</label>
        <textarea id="schema-input" placeholder='{
  "type": "object",
  "properties": {
    "title": {"type": "string"},
    "author": {"type": "string"},
    "date": {"type": "string"}
  }
}'></textarea>
    </div>
    
    <div class="section">
        <h2>Step 4: Extract Data</h2>
        <button onclick="extractData()">Extract Structured Data</button>
        <div id="extract-status"></div>
        <pre id="extract-output">Extraction results will appear here...</pre>
    </div>
    
    <script>
        async function loadConfig() {
            const output = document.getElementById("config-output");
            output.textContent = "Loading...";
            try {
                const response = await fetch("/api/extract/html", {
                    method: "POST",
                    headers: {"Content-Type": "application/json"},
                    body: JSON.stringify({html: "", get_config: true})
                });
                const data = await response.json();
                output.textContent = JSON.stringify(data.config || data, null, 2);
            } catch (e) {
                output.textContent = "Error: " + e.message;
            }
        }
        
        async function cleanHTML() {
            const html = document.getElementById("html-input").value.trim();
            const status = document.getElementById("clean-status");
            const output = document.getElementById("clean-output");
            
            if (!html) {
                status.innerHTML = `<div class="status error">✗ Error: Please paste HTML content first</div>`;
                return;
            }
            
            status.innerHTML = "<div class=\'status\'>Processing...</div>";
            
            try {
                const response = await fetch("/api/extract/html", {
                    method: "POST",
                    headers: {"Content-Type": "application/json"},
                    body: JSON.stringify({html: html, clean: true, schema: "{}", mode: "clean"})
                });
                const data = await response.json();
                
                if (data.success) {
                    status.innerHTML = `<div class="status success">✓ Cleaned: ${data.original_length} → ${data.cleaned_length} chars</div>`;
                    output.textContent = data.cleaned_html;
                } else {
                    status.innerHTML = `<div class="status error">✗ Error: ${data.error}</div>`;
                }
            } catch (e) {
                status.innerHTML = `<div class="status error">✗ Error: ${e.message}</div>`;
            }
        }
        
        async function extractData() {
            const html = document.getElementById("html-input").value.trim();
            const schema = document.getElementById("schema-input").value.trim();
            const status = document.getElementById("extract-status");
            const output = document.getElementById("extract-output");
            
            if (!html) {
                status.innerHTML = `<div class="status error">✗ Error: Please paste HTML content first</div>`;
                return;
            }
            if (!schema) {
                status.innerHTML = `<div class="status error">✗ Error: Please define a JSON schema first</div>`;
                return;
            }
            
            status.innerHTML = "<div class=\'status\'>Connecting to Ollama LLM... This may take 10-30 seconds...</div>";
            output.textContent = "Waiting for LLM response...";
            
            try {
                const response = await fetch("/api/extract/html", {
                    method: "POST",
                    headers: {"Content-Type": "application/json"},
                    body: JSON.stringify({html: html, schema: schema, clean: true})
                });
                const data = await response.json();
                
                if (data.success) {
                    status.innerHTML = `<div class="status success">✓ Extraction Complete!</div>`;
                    output.textContent = JSON.stringify(data.data, null, 2);
                } else {
                    status.innerHTML = `<div class="status error">✗ Error: ${data.error}</div>`;
                    output.textContent = JSON.stringify(data, null, 2);
                }
            } catch (e) {
                status.innerHTML = `<div class="status error">✗ Error: ${e.message}</div>`;
            }
        }
    </script>
</body>
</html>'''
    return html

# handle default address, load index
@webapp.route("/", methods=["GET"])
@requires_auth
async def serve_index():
    gitinfo = None
    try:
        gitinfo = git.get_git_info()
    except Exception:
        gitinfo = {
            "version": "unknown",
            "commit_time": "unknown",
        }
    index = files.read_file("webui/index.html")
    index = files.replace_placeholders_text(
        _content=index,
        version_no=gitinfo["version"],
        version_time=gitinfo["commit_time"]
    )
    return index

# Client-side diagnostic error logging endpoint
@webapp.route("/client_diag", methods=["POST"])
def client_diag():
    """Receive client-side error reports and write to logs/client_diag.log"""
    try:
        data = request.get_json() or {}
        timestamp = datetime.datetime.now().isoformat()
        log_entry = {
            "timestamp": timestamp,
            "url": data.get("url", "unknown"),
            "user_agent": data.get("user_agent", "unknown"),
            "errors": data.get("errors", []),
            "logs": data.get("logs", [])
        }
        
        # Write to client_diag.log
        log_path = get_abs_path("logs/client_diag.log")
        os.makedirs(os.path.dirname(log_path), exist_ok=True)
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(log_entry) + "\n")
        
        return jsonify({"status": "ok"}), 200
    except Exception as e:
        logging.getLogger("client_diag").error("Failed to log client diag: %s", e)
        return jsonify({"status": "error", "message": str(e)}), 500

# Lightweight diagnostics page (safe mode)
@webapp.route("/diag", methods=["GET"])
async def serve_diag():
    """Serve a lightweight diagnostic page"""
    html = '''<!DOCTYPE html>
<html>
<head>
    <title>Fusion Swarms - Diagnostics</title>
    <meta charset="UTF-8">
    <style>
        body { font-family: monospace; background: #1a1a1a; color: #0f0; padding: 20px; }
        h1 { color: #0f0; }
        .status { margin: 10px 0; padding: 10px; background: #222; border-left: 4px solid #0f0; }
        .error { border-left-color: #f00; color: #f00; }
        button { background: #333; color: #0f0; border: 1px solid #0f0; padding: 10px; cursor: pointer; }
        button:hover { background: #0f0; color: #000; }
        pre { background: #222; padding: 10px; overflow-x: auto; }
    </style>
</head>
<body>
    <h1>🔧 Fusion Swarms Diagnostics</h1>
    <div class="status">Server Time: <span id="time"></span></div>
    <div class="status">Status: <span id="status">Checking...</span></div>
    <div id="errors"></div>
    <button onclick="location.href=\'/?safe=1\'">Open Safe Mode</button>
    <button onclick="location.reload()">Reload</button>
    <hr>
    <h2>Client-Side Errors</h2>
    <pre id="logs">Waiting for errors...</pre>
    <script>
        document.getElementById("time").textContent = new Date().toISOString();
        
        // Capture errors
        const errors = [];
        window.onerror = function(msg, url, line, col, err) {
            errors.push({msg, url, line, col, time: new Date().toISOString()});
            document.getElementById("status").textContent = "Errors Detected";
            document.getElementById("status").className = "error";
            document.getElementById("logs").textContent = JSON.stringify(errors, null, 2);
            
            // Send to server
            fetch("/client_diag", {
                method: "POST",
                headers: {"Content-Type": "application/json"},
                body: JSON.stringify({
                    url: location.href,
                    user_agent: navigator.userAgent,
                    errors: errors
                })
            }).catch(e => console.error("Failed to send diag:", e));
        };
        
        // Check connection
        fetch("/api/cli/agents").then(r => {
            document.getElementById("status").textContent = r.ok ? "Connected" : "API Error";
        }).catch(e => {
            document.getElementById("status").textContent = "Disconnected: " + e.message;
            document.getElementById("status").className = "error";
        });
    </script>
</body>
</html>'''
    return html

def _register_v1_routes(app):
    """Auto-discover and register all v1 API route modules.

    Scans python/api/*_v1.py for register_*_routes(app) functions
    and calls each one to attach the routes to the Flask app.
    """
    import importlib
    import glob as _glob

    v1_dir = get_abs_path("python/api")
    pattern = os.path.join(v1_dir, "*_v1.py")
    registered = []

    for filepath in sorted(_glob.glob(pattern)):
        basename = os.path.basename(filepath)
        module_name = "python.api." + basename[:-3]  # strip .py
        try:
            mod = importlib.import_module(module_name)
        except Exception as exc:
            logging.getLogger("v1_routes").warning(
                "Failed to import %s: %s", module_name, exc
            )
            continue

        # Find any register_*_routes callable in the module
        for attr_name in dir(mod):
            if attr_name.startswith("register_") and attr_name.endswith("_routes"):
                fn = getattr(mod, attr_name)
                if callable(fn):
                    try:
                        fn(app)
                        registered.append(f"{module_name}.{attr_name}")
                    except Exception as exc:
                        logging.getLogger("v1_routes").warning(
                            "Failed to register %s.%s: %s",
                            module_name, attr_name, exc,
                        )

    if registered:
        PrintStyle().debug(f"Registered {len(registered)} v1 route modules")


def _server_watchdog():
    """In-process watchdog — monitors Rust memory and restarts if dead."""
    import urllib.request
    time.sleep(15)  # Wait for server to fully start
    rust_restart_count = 0
    while True:
        try:
            time.sleep(30)
            port = int(os.environ.get("MEMORY_API_PORT", "37778"))
            try:
                req = urllib.request.Request(f"http://127.0.0.1:{port}/api/memory/health")
                with urllib.request.urlopen(req, timeout=2) as resp:
                    if resp.status == 200:
                        rust_restart_count = 0
            except Exception:
                if rust_restart_count < 5:
                    rust_restart_count += 1
                    PrintStyle(font_color="#FF8800", bold=True, padding=False).print(
                        f"[Watchdog] Rust memory down — restarting ({rust_restart_count}/5)"
                    )
                    try:
                        _ensure_rust_memory()
                    except Exception as e:
                        PrintStyle(font_color="#FF0000", padding=False).print(
                            f"[Watchdog] Rust restart failed: {e}"
                        )
        except Exception:
            pass


def run():
    PrintStyle().print("Initializing framework...")

    # Suppress only request logs but keep the startup messages
    from werkzeug.serving import WSGIRequestHandler
    from werkzeug.middleware.dispatcher import DispatcherMiddleware
    from a2wsgi import ASGIMiddleware

    PrintStyle().print("Starting server...")

    # Global exception handler for asyncio tasks — prevents silent crashes
    def _handle_task_exception(loop, context):
        exc = context.get("exception")
        msg = context.get("message", "")
        if exc:
            import traceback
            tb = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
            PrintStyle(font_color="#FF4444", padding=False).print(
                f"[AsyncIO] Unhandled task exception: {type(exc).__name__}: {exc}\n{tb[:500]}"
            )
        elif msg:
            PrintStyle(font_color="#FF8800", padding=False).print(f"[AsyncIO] Task error: {msg}")

    try:
        loop = asyncio.get_event_loop()
        loop.set_exception_handler(_handle_task_exception)
    except Exception:
        pass

    class NoRequestLoggingWSGIRequestHandler(WSGIRequestHandler):
        def log_request(self, code="-", size="-"):
            pass  # Override to suppress request logging

    # Get configuration from environment
    port = runtime.get_web_ui_port()
    host = (
        runtime.get_arg("host") or dotenv.get_dotenv_value("WEB_UI_HOST") or "localhost"
    )

    def register_api_handler(app, handler: type[ApiHandler]):
        name = handler.__module__.split(".")[-1]
        instance = handler(app, lock)

        async def handler_wrap() -> BaseResponse:
            return await instance.handle_request(request=request)

        if handler.requires_loopback():
            handler_wrap = requires_loopback(handler_wrap)
        if handler.requires_auth():
            handler_wrap = requires_auth(handler_wrap)
        if handler.requires_api_key():
            handler_wrap = requires_api_key(handler_wrap)
        if handler.requires_csrf():
            handler_wrap = csrf_protect(handler_wrap)

        app.add_url_rule(
            f"/{name}",
            f"/{name}",
            handler_wrap,
            methods=handler.get_methods(),
        )

    # initialize and register API handlers
    handlers = load_classes_from_folder("python/api", "*.py", ApiHandler)
    for handler in handlers:
        register_api_handler(webapp, handler)

    # Register v1 API route modules (register_*_routes pattern)
    _register_v1_routes(webapp)

    # add the webapp, mcp, and a2a to the app
    middleware_routes = {
        "/mcp": ASGIMiddleware(app=mcp_server.DynamicMcpProxy.get_instance()),  # type: ignore
        "/a2a": ASGIMiddleware(app=fasta2a_server.DynamicA2AProxy.get_instance()),  # type: ignore
    }

    # Save the SocketIO middleware that was set by init_socketio
    socketio_mw = webapp.wsgi_app  # This is _SocketIOMiddleware wrapping Flask
    # Get the inner Flask WSGI app that SocketIO wraps
    inner_wsgi = socketio_mw.wsgi_app if hasattr(socketio_mw, 'wsgi_app') else socketio_mw
    # Apply DispatcherMiddleware to the inner app (for /mcp and /a2a routes)
    dispatcher = DispatcherMiddleware(inner_wsgi, middleware_routes)  # type: ignore
    # Put SocketIO middleware back on the outside so it catches WebSocket upgrades first
    socketio_mw.wsgi_app = dispatcher
    webapp.wsgi_app = socketio_mw

    PrintStyle().debug(f"Starting server at http://{host}:{port} ...")

    # ── Synchronous initialization ──────────────────────────────────────
    # Runs in main thread. FAISS forced to 1 OMP thread at top of file.
    try:
        _ensure_rust_memory()
        _seed_capability_knowledge()
        init_chats = initialize.initialize_chats()
        init_chats.result_sync()
        initialize.initialize_mcp()
        initialize.initialize_swarm_mcp()
        initialize.initialize_job_loop()
        # initialize_preload skipped — it spawns background FAISS threads
        # that cause SIGSEGV with MKL. Re-enable after server stability confirmed.
        # initialize.initialize_preload()
        _ensure_cli_monitor()
        PrintStyle(font_color="#00FF00", bold=True, padding=False).print(
            "[init] All systems initialized — server starting"
        )
    except Exception as e:
        PrintStyle(font_color="#FF0000", bold=True, padding=False).print(
            f"[init] Initialization failed (server will start anyway): {e}"
        )
        import traceback
        traceback.print_exc()

    # Auto-launch server_failsafe.py — DISABLED until server stability confirmed.
    # The failsafe was causing port conflicts by restarting the server during init.
    # To re-enable: uncomment the block below or run `python server_failsafe.py` manually.
    # failsafe_script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "server_failsafe.py")
    # if os.path.isfile(failsafe_script):
    #     try:
    #         import subprocess as _sp
    #         _check = _sp.run(["pgrep", "-f", "server_failsafe.py"], capture_output=True, text=True, timeout=3)
    #         if not _check.stdout.strip():
    #             _sp.Popen(
    #                 [sys.executable, failsafe_script, "--startup-delay", "60"],
    #                 start_new_session=True, stdout=_sp.DEVNULL, stderr=_sp.DEVNULL,
    #             )
    #     except Exception:
    #         pass

    # Start in-process watchdog thread (monitors Rust memory, restarts if dead)
    threading.Thread(target=_server_watchdog, daemon=True, name="server-watchdog").start()
    PrintStyle(font_color="#00FFCC", bold=True, padding=False).print("[Watchdog] In-process health monitor started")

    # run the server using socketio.run() so WebSocket upgrades work
    socketio.run(webapp, host=host, port=port, use_reloader=False, allow_unsafe_werkzeug=True)


def _ensure_cli_monitor():
    """Start CLI Monitor daemon if not already running."""
    try:
        from python.helpers import settings as settings_module
        cfg = settings_module.get_settings()
        if not cfg.get("cli_monitor_enabled", True):
            return

        from python.cli_monitor.daemon import CLIMonitorDaemon
        if CLIMonitorDaemon.get_instance() and CLIMonitorDaemon.get_instance().running:
            return  # Already running

        from agent import AgentContext
        ctx = AgentContext.first()
        if ctx and ctx.root_agent:
            daemon = CLIMonitorDaemon.start_instance(ctx.root_agent)
            ctx.root_agent.set_data("_cli_monitor_daemon", daemon)
            PrintStyle(font_color="#00BFFF", bold=True, padding=False).print(
                "[CLI Monitor] Daemon started via init_a0 insurance"
            )
    except Exception as e:
        PrintStyle().error(f"[CLI Monitor] Insurance start failed: {e}")


def _seed_capability_knowledge():
    """Seed knowledge MD files into Rust memory DB for agent recall.

    Reads 13 files from knowledge/custom/main/ and POSTs them to the Rust
    memory API (port 37778) with obs_type="system". Idempotent — skips if
    already seeded. Non-blocking: failures are logged but don't stop startup.
    """
    try:
        from python.helpers.seed_capabilities import seed_knowledge_to_rust
        result = asyncio.run(seed_knowledge_to_rust())
        seeded = result.get("seeded", 0)
        if result.get("already_seeded"):
            PrintStyle(font_color="#FFD700", bold=True, padding=False).print(
                "[init] Capability knowledge already seeded — skipping"
            )
        elif seeded > 0:
            PrintStyle(font_color="#00FF00", bold=True, padding=False).print(
                f"[init] Seeded {seeded} capability knowledge files to Rust memory"
            )
        elif result.get("errors"):
            PrintStyle(font_color="#FF8800", bold=True, padding=False).print(
                f"[init] Capability seeding had issues: {result['errors'][:2]}"
            )
    except Exception as e:
        PrintStyle(font_color="#FF8800", bold=True, padding=False).print(
            f"[init] Capability seeding skipped: {str(e)[:80]}"
        )


def _ensure_rust_memory():
    """Start Rust memory binary (fusion_core) if not already running.

    The Rust memory system provides instant FTS5 search (<100ms) vs FAISS
    which blocks the event loop with native C calls (15-60s).
    """
    import subprocess, shutil
    try:
        port = int(os.environ.get("MEMORY_API_PORT", "37778"))
        # Check if already running
        try:
            import urllib.request
            req = urllib.request.Request(f"http://127.0.0.1:{port}/api/memory/health")
            with urllib.request.urlopen(req, timeout=1) as resp:
                if resp.status == 200:
                    PrintStyle(font_color="#00FFCC", bold=True, padding=False).print(
                        f"[Rust Memory] Already running on port {port}"
                    )
                    return
        except Exception:
            pass

        # Find the binary
        binary = files.get_abs_path("rust_core/target/release/fusion_core")
        if not os.path.isfile(binary):
            # Try debug build
            binary = files.get_abs_path("rust_core/target/debug/fusion_core")
        if not os.path.isfile(binary):
            PrintStyle(font_color="#888", padding=False).print(
                "[Rust Memory] Binary not found — FAISS fallback will be used"
            )
            return

        # Ensure data directory exists
        data_home = os.environ.get("XDG_DATA_HOME", os.path.expanduser("~/.local/share"))
        mem_dir = os.path.join(data_home, "fusion-swarms", "memory")
        os.makedirs(mem_dir, exist_ok=True)

        # Start in background with log file for debugging
        env = os.environ.copy()
        env["MEMORY_API_PORT"] = str(port)
        env["RUST_LOG"] = "info"
        log_path = os.path.join(mem_dir, "fusion_core.log")
        log_file = open(log_path, "a")
        proc = subprocess.Popen(
            [binary],
            stdout=log_file,
            stderr=log_file,
            start_new_session=True,
            env=env,
        )
        # Wait briefly for the API to come up
        import time
        for _ in range(10):
            time.sleep(0.3)
            try:
                req = urllib.request.Request(f"http://127.0.0.1:{port}/api/memory/health")
                with urllib.request.urlopen(req, timeout=1) as resp:
                    if resp.status == 200:
                        break
            except Exception:
                pass
        PrintStyle(font_color="#00FFCC", bold=True, padding=False).print(
            f"[Rust Memory] Started fusion_core (PID {proc.pid}) on port {port} — log: {log_path}"
        )
    except Exception as e:
        PrintStyle(font_color="#888", padding=False).print(
            f"[Rust Memory] Failed to start: {e}"
        )


def init_a0():
    # Legacy entry point — initialization is now split into Phase 1 (synchronous,
    # FAISS-safe in main thread) and Phase 2 (background, thread-safe) in run().
    # This function is kept for backward compatibility but should not be called directly.
    pass



# run the internal server
if __name__ == "__main__":
    runtime.initialize()
    dotenv.load_dotenv()
    run()