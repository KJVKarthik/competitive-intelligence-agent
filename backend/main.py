from contextlib import asynccontextmanager
from hmac import compare_digest
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.config.settings import get_settings
from backend.routes import dashboard, health, intelligence
from backend.services.collection import seed_catalog, seed_demo
from backend.services.storage import database, initialize_database

settings = get_settings()
@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.app_env == "production" and not settings.app_access_token:
        raise RuntimeError("Set APP_ACCESS_TOKEN for production workspace access")
    if settings.app_env == "public_demo" and (settings.data_mode != "demo" or settings.database_url or settings.llm_api_key or settings.brave_api_key or settings.permitted_feed_url or settings.app_access_token or settings.hindsight_api_key):
        raise RuntimeError("Public demo hosting requires isolated synthetic data and no external provider credentials")
    initialize_database()
    with database() as db:
        if settings.data_mode == "demo":
            seed_demo(db)
        else:
            seed_catalog(db)
    yield


app = FastAPI(title=settings.app_name, version="1.0.0", description="Evidence-grounded competitive intelligence API", lifespan=lifespan)


@app.middleware("http")
async def require_access_token(request: Request, call_next):
    token = settings.app_access_token
    if token and request.url.path.startswith(settings.api_prefix) and request.method != "OPTIONS":
        if not compare_digest(request.headers.get("Authorization", ""), f"Bearer {token}"):
            return JSONResponse({"detail": "Workspace access token required"}, status_code=401)
    if settings.app_env == "public_demo" and request.method not in ("GET", "HEAD", "OPTIONS"):
        path = request.url.path
        allowed = request.method == "POST" and path in {f"{settings.api_prefix}/scans", f"{settings.api_prefix}/ask", f"{settings.api_prefix}/reports"}
        allowed = allowed or (request.method == "PATCH" and path.startswith(f"{settings.api_prefix}/alerts/"))
        if path.startswith(settings.api_prefix) and not allowed:
            return JSONResponse({"detail": "Catalog editing and source imports are available in the local workspace. This public demo uses a fixed simulated catalog."}, status_code=403)
    return await call_next(request)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(health.router)
app.include_router(dashboard.router, prefix=settings.api_prefix)
app.include_router(intelligence.router, prefix=settings.api_prefix)


if settings.app_serve_frontend:
    app.mount("/", StaticFiles(directory=Path(__file__).resolve().parents[1] / "frontend/dist", html=True), name="frontend")
else:
    @app.get("/", tags=["System"])
    def root() -> dict[str, str]:
        return {"message": "MarketIntel AI API", "docs": "/docs"}
