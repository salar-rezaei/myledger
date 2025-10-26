# src/ebcom/main.py

from fastapi import FastAPI
from starlette.responses import Response
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST

from .core.logging import configure_logging
from .api.routes import admin_routes, auth_routes, user_routes
from .core.config import settings
from .middleware.metrics import MetricsMiddleware

configure_logging()
app = FastAPI(title=settings.app_name)

# metrics
app.add_middleware(MetricsMiddleware)

app.include_router(user_routes.router, prefix="/v1")
app.include_router(admin_routes.router, prefix="/v1")
app.include_router(auth_routes.router, prefix="/v1")


@app.get("/metrics")
async def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
