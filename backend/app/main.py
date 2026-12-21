"""Точка входу FastAPI-застосунку EduPlatform."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.routers import admin, auth, catalog, learning, student, teacher
from app.core.config import Settings
from app.core.database import Database
from app.core.exceptions import DomainError
from app.patterns.observer import register_default_observers

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
settings = Settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    Database().create_all()
    register_default_observers()
    yield


app = FastAPI(
    title="EduPlatform API",
    description="REST API системи онлайн-освіти (курсова робота, варіант 12)",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])


@app.exception_handler(DomainError)
async def domain_error_handler(_: Request, exc: DomainError):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})


for r in (auth, catalog, learning, student, teacher, admin):
    app.include_router(r.router, prefix="/api")


@app.get("/api/health", tags=["Сервіс"])
def health():
    return {"status": "ok"}


settings.media_dir.mkdir(exist_ok=True)
app.mount("/media", StaticFiles(directory=settings.media_dir), name="media")

# Якщо фронтенд зібрано (npm run build) — віддаємо його тим самим сервером
if settings.frontend_dist.exists():
    app.mount("/assets", StaticFiles(directory=settings.frontend_dist / "assets"), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str):
        candidate = settings.frontend_dist / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(settings.frontend_dist / "index.html")
