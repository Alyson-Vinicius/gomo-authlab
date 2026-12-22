from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from .auth import router as auth_router
from .database import Base, engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    try:
        yield
    finally:
        engine.dispose()


app = FastAPI(title="AuthLab", version="2.0.0", lifespan=lifespan,
              docs_url=None, redoc_url=None, openapi_url=None)


@app.middleware("http")
async def protections(request: Request, call_next):
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        origin = request.headers.get("origin")
        expected = str(request.base_url).rstrip("/")
        site = request.headers.get("sec-fetch-site")
        if (origin is not None and origin != expected) or site not in (None, "same-origin"):
            return JSONResponse({"detail": "Origem não autorizada."}, status_code=403)
        if not origin and request.headers.get("cookie"):
            return JSONResponse({"detail": "Origem necessária."}, status_code=403)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data:; object-src 'none'; base-uri 'none'; "
        "form-action 'self'; frame-ancestors 'none'"
    )
    return response


@app.exception_handler(RequestValidationError)
async def safe_validation(request, exc):
    details = {
        "username": "Usuário de 3 a 50 caracteres, com letras sem acentos, números, ponto, traço ou sublinhado.",
        "email": "Informe um e-mail válido.",
        "password": "Use de 15 a 128 caracteres e pelo menos 4 caracteres diferentes. Evite senhas comuns.",
        "code": "Informe o código de recuperação.",
    }
    err = exc.errors()[0]
    msg = details.get(err["loc"][-1], "Confira os campos enviados.")
    if request.url.path == "/auth/login":
        msg = "Confira o usuário e a senha."
    return JSONResponse({"detail": msg}, status_code=422)


app.include_router(auth_router)


@app.get("/health")
def health():
    return {"status": "healthy", "service": "AuthLab API"}


@app.get("/health/database")
def database_health():
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"status": "connected", "database": "SQLite"}


app.mount("/", StaticFiles(directory=Path(__file__).resolve().parent.parent / "web",
                          html=True, check_dir=False), name="web")
