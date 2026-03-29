from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import init_db
from app.routers import health, scan


@asynccontextmanager
async def lifespan(app: FastAPI):
    import app.models  # noqa: F401 — register metadata

    await init_db()
    yield


app = FastAPI(
    title="Secret diff scanner",
    description="REST-сервис проверки diff на захардкоженные секреты (git-hooks, CI/CD).",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(health.router)
app.include_router(scan.router)


@app.get("/")
async def root():
    return {
        "service": "secret-diff-scanner",
        "docs": "/docs",
        "scan": "POST /api/v1/diff/scan",
    }
