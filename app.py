"""
Ei Workspace — Modern High-Performance Web Server (Starlette + Uvicorn).
Hosts two strictly separate standalone applications on the same port (default 8504):
  - App 1: Ei Ajwine (/Ajwine)          — Ticketing, Deadlines, Backlogs & Team Board
  - App 2: Ei Apps & Guides (/app&guide) — Enterprise Platform Directory & Operating Manuals
"""
import argparse
import asyncio
from contextlib import asynccontextmanager
from datetime import datetime
import os

import uvicorn
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import FileResponse, HTMLResponse, RedirectResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from api_routes import API_ROUTES
from config import ASSETS_DIR, BASE_DIR, TICKET_JSON, USERS_JSON
from storage import (
    dispatch_backlog_digest_emails,
    load_backlog_notify_config,
    load_data,
)

STATIC_DIR = os.path.join(BASE_DIR, "static")
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")
INDEX_HTML_PATH = os.path.join(TEMPLATES_DIR, "index.html")


async def _daily_backlog_mail_loop():
    """Checks every 15 minutes and dispatches daily Backlog digest emails when enabled."""
    while True:
        try:
            cfg = load_backlog_notify_config()
            now = datetime.now()
            today = now.strftime("%Y-%m-%d")
            if (
                cfg.get("auto_daily_enabled")
                and cfg.get("last_sent_date") != today
                and now.hour >= int(cfg.get("daily_hour", 9))
            ):
                tickets = load_data(TICKET_JSON)
                users = load_data(USERS_JSON)
                port = os.environ.get("PORT", "8504")
                await asyncio.to_thread(
                    dispatch_backlog_digest_emails,
                    tickets,
                    users,
                    cfg.get("scope", "backlog_only"),
                    bool(cfg.get("include_reporters", True)),
                    None,
                    f"http://localhost:{port}",
                )
        except Exception:
            pass
        await asyncio.sleep(900)


@asynccontextmanager
async def lifespan(_app):
    task = asyncio.create_task(_daily_backlog_mail_loop())
    try:
        yield
    finally:
        task.cancel()


class NoStaleCacheMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        response = await call_next(request)
        path = request.url.path
        if (
            path.startswith("/static/")
            or path.startswith("/ajwine/static/")
            or path.startswith("/Ajwine/static/")
            or path in ("/", "/Ajwine", "/ajwine", "/Ajwine/app&guide", "/ajwine/app&guide", "/app&guide", "/apps")
        ):
            response.headers["Cache-Control"] = "no-cache, must-revalidate"
        return response


def _render_shell(app_mode: str, title: str):
    with open(INDEX_HTML_PATH, "r", encoding="utf-8") as f:
        html = f.read()
    html = html.replace('data-app="ajwine"', f'data-app="{app_mode}"', 1)
    html = html.replace("<title>Ei Ajwine</title>", f"<title>{title}</title>", 1)
    return HTMLResponse(html)


async def redirect_root_to_ajwine(request):
    qs = request.url.query
    target = f"/Ajwine?{qs}" if qs else "/Ajwine"
    return RedirectResponse(url=target, status_code=302)


async def serve_ajwine(request):
    return _render_shell("ajwine", "Ei Ajwine — Ticketing, Deadlines & Backlogs")


async def serve_apps_guide(request):
    return _render_shell("apps", "Ei Apps & Guides — Enterprise Directory")


async def serve_favicon(request):
    fav = os.path.join(ASSETS_DIR, "ei_logo_icon.png")
    if os.path.exists(fav):
        return FileResponse(fav)
    return HTMLResponse("", status_code=204)


async def serve_stcore_gone(request):
    return HTMLResponse("", status_code=404)


os.makedirs(STATIC_DIR, exist_ok=True)
os.makedirs(TEMPLATES_DIR, exist_ok=True)

def _prefixed_api_routes(prefix: str):
    return [
        Route(f"{prefix}{r.path}", r.endpoint, methods=list(r.methods or ["GET"]))
        for r in API_ROUTES
    ]


routes = (
    _prefixed_api_routes("/ajwine")
    + _prefixed_api_routes("/Ajwine")
    + list(API_ROUTES)
    + [
        Route("/favicon.ico", serve_favicon, methods=["GET"]),
        Route("/ajwine/favicon.ico", serve_favicon, methods=["GET"]),
        Route("/_stcore/{rest:path}", serve_stcore_gone, methods=["GET"]),
        # Prefixed static & asset mounts (must come before /ajwine/{rest:path} catch-all)
        Mount("/ajwine/static", StaticFiles(directory=STATIC_DIR), name="ajwine_static"),
        Mount("/ajwine/assets", StaticFiles(directory=ASSETS_DIR), name="ajwine_assets"),
        Mount("/Ajwine/static", StaticFiles(directory=STATIC_DIR), name="ajwine_cap_static"),
        Mount("/Ajwine/assets", StaticFiles(directory=ASSETS_DIR), name="ajwine_cap_assets"),
        Mount("/static", StaticFiles(directory=STATIC_DIR), name="static"),
        Mount("/assets", StaticFiles(directory=ASSETS_DIR), name="assets"),
        # App 2: Ei Apps & Guides (must come before /Ajwine/{rest:path} catch-all)
        Route("/Ajwine/app&guide", serve_apps_guide, methods=["GET"]),
        Route("/ajwine/app&guide", serve_apps_guide, methods=["GET"]),
        Route("/Ajwine/apps", serve_apps_guide, methods=["GET"]),
        Route("/ajwine/apps", serve_apps_guide, methods=["GET"]),
        Route("/app&guide", serve_apps_guide, methods=["GET"]),
        Route("/apps", serve_apps_guide, methods=["GET"]),
        Route("/apps/{rest:path}", serve_apps_guide, methods=["GET"]),
        # App 1: Ei Ajwine
        Route("/Ajwine", serve_ajwine, methods=["GET"]),
        Route("/Ajwine/{rest:path}", serve_ajwine, methods=["GET"]),
        Route("/ajwine", serve_ajwine, methods=["GET"]),
        Route("/ajwine/{rest:path}", serve_ajwine, methods=["GET"]),
        Route("/", redirect_root_to_ajwine, methods=["GET"]),
        Route("/{full_path:path}", redirect_root_to_ajwine, methods=["GET"]),
    ]
)

app = Starlette(
    debug=False,
    routes=routes,
    lifespan=lifespan,
    middleware=[Middleware(NoStaleCacheMiddleware)],
)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Ei Workspace Server")
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.environ.get("PORT", "8504")),
        help="Port to bind (default: 8504)",
    )
    parser.add_argument(
        "--host",
        type=str,
        default=os.environ.get("HOST", "0.0.0.0"),
        help="Host to bind (default: 0.0.0.0)",
    )
    args = parser.parse_args()
    os.environ["PORT"] = str(args.port)
    uvicorn.run("app:app", host=args.host, port=args.port, reload=False)
