import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .deps import engine
from .model import Clipart
from .routes import clipart, search

# route function names become the OpenAPI operation ids -> method names in frontend/src/api/api.ts
app = FastAPI(generate_unique_id_function=lambda route: route.name)

# dev only: the Vite dev server (VITE_API_URL in frontend/.env.development) calls the API cross-origin.
# prod serves the frontend itself, same origin, so leave it unset there.
if cors_origins := os.getenv("CORS_ORIGINS"):
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins.split(","),
        allow_methods=["*"],
        allow_headers=["*"],
    )

with Session(engine) as session:
    cliparts = session.scalars(select(Clipart)).all()
    print(f"Loaded {len(cliparts)} cliparts from the database.")

clipart_dir = os.getenv("CLIPART_DIR", "/data/cliparts")
static_dir = Path(__file__).parent / "static"

app.mount("/cliparts", StaticFiles(directory=clipart_dir), name="cliparts")

# API under /api so it can't collide with frontend routes like /clipart/<id>
app.include_router(search.router, prefix="/api")
app.include_router(clipart.router, prefix="/api")


class SPAStaticFiles(StaticFiles):
    """Serves index.html for unknown paths, so vue-router history routes survive a reload."""

    async def get_response(self, path, scope):
        try:
            return await super().get_response(path, scope)
        except HTTPException as e:
            if e.status_code != 404:
                raise
            return await super().get_response("index.html", scope)


# must stay last: catch-all static mount shadows anything registered after it
app.mount("/", SPAStaticFiles(directory=static_dir, html=True), name="static")
