import asyncio
from datetime import timedelta
import os
import secrets
import hashlib
import time
import socket
import struct
from functools import wraps
import threading
# import eventlet
# eventlet.monkey_patch()

from flask import Flask, request, Response, session, redirect, url_for, render_template_string
from werkzeug.wrappers.response import Response as BaseResponse
import initialize
from python.helpers import files, git, mcp_server, fasta2a_server
from python.helpers.files import get_abs_path
from python.helpers import runtime, dotenv, process, socket_handler
from python.helpers.extract_tools import load_classes_from_folder
from python.helpers.api import ApiHandler
from python.helpers.print_style import PrintStyle
from python.helpers import login

# disable logging
import logging
logging.getLogger().setLevel(logging.WARNING)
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

# Enable CORS for all routes and origins
from flask_cors import CORS
CORS(webapp, resources={r"/*": {"origins": "*"}})

# Enable gzip compression for JSON/text responses to reduce transfer size
import gzip as _gzip
@webapp.after_request
def compress_response(response):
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

# Import and Initialize AutomationAPI
from python.api.automation import AutomationAPI
AutomationAPI(webapp)

# Initialize SocketIO
# Use threading mode which supports WebSockets via simple-websocket if installed,
# and is compatible with Flask's async route handling (via asgiref)
socketio = socket_handler.init_socketio(
    webapp,
    async_mode='threading',
    cors_allowed_origins='*',
    ping_timeout=30,               # detect dead connections (generous to avoid false drops)
    ping_interval=10,              # keep-alive every 10s (was 5s — reduced overhead)
    max_http_buffer_size=50 * 1024 * 1024,  # 50 MB max message size (was 10GB — unreasonable)
    logger=False,
    engineio_logger=False,
    transports=['websocket', 'polling'],  # prefer websocket, fallback to polling
)

# Import socket_io module to register event handlers
import python.api.socket_io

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


def run():
    PrintStyle().print("Initializing framework...")

    # Suppress only request logs but keep the startup messages
    from werkzeug.serving import WSGIRequestHandler
    from werkzeug.middleware.dispatcher import DispatcherMiddleware
    from a2wsgi import ASGIMiddleware

    PrintStyle().print("Starting server...")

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

    # Start init_a0 in a background thread when server starts
    init_a0()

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


def init_a0():
    # initialize contexts and MCP
    init_chats = initialize.initialize_chats()
    # only wait for init chats, otherwise they would seem to disappear for a while on restart
    init_chats.result_sync()

    initialize.initialize_mcp()
    # register swarm MCP tools (Ollama + all provider adapters)
    initialize.initialize_swarm_mcp()
    # start job loop
    initialize.initialize_job_loop()
    # preload
    initialize.initialize_preload()

    # Ensure CLI Monitor daemon is running (insurance for when extension didn't fire)
    _ensure_cli_monitor()



# run the internal server
if __name__ == "__main__":
    runtime.initialize()
    dotenv.load_dotenv()
    run()