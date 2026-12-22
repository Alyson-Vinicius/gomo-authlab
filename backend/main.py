
from contextlib import asynccontextmanager
from fastapi import FastAPI
from sqlalchemy import text

from .database import engine, Base
from . import models
from .auth import router as auth_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)

    print("[INFO] Banco de dados inicializado.")

    yield

    engine.dispose()


app = FastAPI(
    title="AuthLab",
    description=(
        "Laboratorio educacional de seguranca "
        "de aplicacoes web - OWASP A07:2025"
    ),
    version="0.1.0",
    lifespan=lifespan
)

# Integracao das rotas de autenticacao
app.include_router(auth_router)


@app.get("/")
def home():
    return {
        "application": "AuthLab",
        "version": "0.1.0",
        "status": "online",
        "owasp": "A07:2025 - Authentication Failures"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "AuthLab API"
    }


@app.get("/health/database")
def database_health():
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))

    return {
        "status": "connected",
        "database": "SQLite"
    }
