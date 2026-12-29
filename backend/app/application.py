from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.agent.graph import build_generation_graph
from app.agent.provider import LLMProvider, create_provider
from app.api import (
    activities,
    admin,
    admin_resources,
    auth,
    classes,
    health,
    parent,
    parent_tasks,
)
from app.core.config import Settings, load_settings
from app.core.database import init_db, make_engine, make_session_factory
from app.gateway.errors import error_envelope
from app.gateway.setup import setup_gateway
from app.services.content import load_content


def create_app(
    settings: Settings | None = None,
    provider: LLMProvider | None = None,
) -> FastAPI:
    settings = settings or load_settings()
    engine = make_engine(settings.database_url)
    init_db(engine)
    session_factory = make_session_factory(engine)
    content_pack = load_content(settings.content_dir)
    active_provider = provider or create_provider(settings)
    generation_graph = build_generation_graph(
        content_pack=content_pack, provider=active_provider, settings=settings
    )

    app = FastAPI(title="LittleSprout API", version="0.1.0")
    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = session_factory
    app.state.content_pack = content_pack
    app.state.provider = active_provider
    app.state.generation_graph = generation_graph
    setup_gateway(app, settings)

    app.include_router(health.router, prefix="/api")
    app.include_router(auth.router, prefix="/api")
    app.include_router(classes.router, prefix="/api")
    app.include_router(activities.router, prefix="/api")
    app.include_router(parent_tasks.router, prefix="/api")
    app.include_router(parent.router, prefix="/api")
    app.include_router(admin.router, prefix="/api")
    app.include_router(admin_resources.router, prefix="/api")

    dist_dir = Path(settings.frontend_dist_dir)
    index_file = dist_dir / "index.html"
    if index_file.is_file():
        assets_dir = dist_dir / "assets"
        if assets_dir.is_dir():
            app.mount(
                "/assets",
                StaticFiles(directory=str(assets_dir)),
                name="frontend-assets",
            )
        dist_resolved = dist_dir.resolve()

        @app.get("/{full_path:path}", include_in_schema=False)
        async def spa_fallback(full_path: str, request: Request) -> Any:
            if full_path == "api" or full_path.startswith("api/"):
                request.state.error_code = "INVALID_INPUT"
                return JSONResponse(
                    status_code=404,
                    content=error_envelope(
                        request_id=getattr(request.state, "request_id", ""),
                        code="INVALID_INPUT",
                        message="接口不存在",
                    ),
                )
            if full_path:
                candidate = (dist_dir / full_path).resolve()
                try:
                    candidate.relative_to(dist_resolved)
                except ValueError:
                    return FileResponse(index_file)
                if candidate.is_file():
                    return FileResponse(candidate)
            return FileResponse(index_file)

    return app
