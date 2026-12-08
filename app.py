"""
Ei Workspace — Modern High-Performance Web Application (Starlette + Uvicorn).
Serves Product 1: Ei Ajwine Workspace (/) & Product 2: Ei Apps & Guides (/app&guide).
Default Port: 8508 (matches active workspace port; override with PORT env var or --port).
"""
import argparse
import os

import uvicorn
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import FileResponse, HTMLResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from api_routes import API_ROUTES
from config import ASSETS_DIR, BASE_DIR

STATIC_DIR = os.path.join(BASE_DIR, "static")
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")
INDEX_HTML_PATH = os.path.join(TEMPLATES_DIR, "index.html")


class NoStaleCacheMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        response = await call_next(request)
        path = request.url.path
        if path.startswith("/static/") or path in ("/", "/app&guide", "/apps"):
            response.headers["Cache-Control"] = "no-cache, must-revalidate"
        return response


async def serve_spa(request):
    with open(INDEX_HTML_PATH, "r", encoding="utf-8") as f:
        html_content = f.read()
    return HTMLResponse(html_content)


async def serve_favicon(request):
    fav = os.path.join(ASSETS_DIR, "ei_logo_icon.png")
    if os.path.exists(fav):
        return FileResponse(fav)
    return HTMLResponse("", status_code=204)


async def serve_stcore_gone(request):
    return HTMLResponse("", status_code=404)


os.makedirs(STATIC_DIR, exist_ok=True)
os.makedirs(TEMPLATES_DIR, exist_ok=True)

routes = list(API_ROUTES) + [
    Route("/favicon.ico", serve_favicon, methods=["GET"]),
    Route("/_stcore/{rest:path}", serve_stcore_gone, methods=["GET"]),
    Mount("/static", StaticFiles(directory=STATIC_DIR), name="static"),
    Mount("/assets", StaticFiles(directory=ASSETS_DIR), name="assets"),
    Route("/", serve_spa, methods=["GET"]),
    Route("/app&guide", serve_spa, methods=["GET"]),
    Route("/apps", serve_spa, methods=["GET"]),
    Route("/{full_path:path}", serve_spa, methods=["GET"]),
]

app = Starlette(
    debug=False,
    routes=routes,
    middleware=[Middleware(NoStaleCacheMiddleware)],
)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Ei Workspace Web Server")
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.environ.get("PORT", "8508")),
        help="Port to bind (default: 8508)",
    )
    parser.add_argument(
        "--host",
        type=str,
        default=os.environ.get("HOST", "0.0.0.0"),
        help="Host to bind (default: 0.0.0.0)",
    )
    args = parser.parse_args()
    uvicorn.run("app:app", host=args.host, port=args.port, reload=False)
