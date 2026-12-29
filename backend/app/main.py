"""The web application: security headers, error messages, the API and the built interface."""
import logging
from urllib.parse import urlparse

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import DataError, IntegrityError

from .core.config import STATIC_DIR, get_settings
from .core.db import engine
from .routes import ROUTERS

log = logging.getLogger("campusly")
app = FastAPI(title="Campusly", version="1.0.0", docs_url="/api/docs", openapi_url="/api/openapi.json",
              redoc_url=None)

CSP = ("default-src 'self'; img-src 'self' data: https:; style-src 'self' 'unsafe-inline'; "
       "script-src 'self' https://checkout.razorpay.com; frame-src https://api.razorpay.com "
       "https://checkout.razorpay.com; connect-src 'self' https://lumberjack.razorpay.com; "
       "frame-ancestors 'none'; base-uri 'self'; form-action 'self'")


@app.middleware("http")
async def guard(request: Request, call_next):
    # The session is a cookie, so refuse writes that another website triggers.
    origin = request.headers.get("origin")
    if origin and request.method not in ("GET", "HEAD", "OPTIONS"):
        cfg = get_settings()
        if origin not in (cfg.site_url, cfg.frontend_url.rstrip("/")) \
                and urlparse(origin).netloc != request.headers.get("host"):
            return JSONResponse({"detail": "Request blocked: unexpected origin."}, 403)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "same-origin"
    if request.url.path.startswith("/api"):
        response.headers.setdefault("Cache-Control", "no-store")
    if request.url.path != "/api/docs":  # the docs page loads its script from a CDN
        response.headers["Content-Security-Policy"] = CSP
    if get_settings().secure_cookies:
        response.headers["Strict-Transport-Security"] = "max-age=31536000"
    return response


@app.exception_handler(IntegrityError)
async def conflict(_: Request, e: IntegrityError):
    state = getattr(e.orig, "sqlstate", "")
    message = {"23505": "A record with these details already exists.",
               "23503": "Other records still use this one, so it can't be deleted.",
               "23502": "A required field is missing."}.get(state)
    if message is None:
        log.exception("integrity error", exc_info=e)
    return JSONResponse({"detail": message or "That change conflicts with existing records."}, 409)


@app.exception_handler(DataError)
async def bad_value(_: Request, e: DataError):
    return JSONResponse({"detail": "One of the values has the wrong format."}, 422)


for router in ROUTERS:
    app.include_router(router, prefix="/api")


@app.get("/api/health", tags=["app"])
def health():
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"status": "ok"}


@app.get("/{path:path}", include_in_schema=False)
def interface(path: str):
    """Serve the built interface. Unknown paths get index.html, because routing happens in the browser."""
    if path.startswith("api/") or path == "api":
        return JSONResponse({"detail": "Not found."}, 404)
    root = STATIC_DIR.resolve()
    file = (root / path).resolve()
    if path and file.is_relative_to(root) and file.is_file():
        cache = "public, max-age=31536000, immutable" if path.startswith("assets/") else "no-cache"
        return FileResponse(file, headers={"Cache-Control": cache})
    index = root / "index.html"
    if not index.is_file():
        return JSONResponse({"detail": "The interface hasn't been built. Run npm run build in frontend."}, 404)
    return FileResponse(index, headers={"Cache-Control": "no-cache"})
