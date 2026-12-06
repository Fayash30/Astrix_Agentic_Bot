from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from app.api.routes import router
from app.core.config import get_settings, BASE_DIR
from app.core.logging import configure_logging
from app.services.audit import init_db
from starlette.middleware.sessions import SessionMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from app.core.security import limiter


configure_logging()
settings = get_settings()
init_db()


app = FastAPI(title=settings.app_name, version="1.0.0")


if len(settings.session_secret) < 32:
    raise RuntimeError(
        "SESSION_SECRET must contain at least 32 characters"
    )

if not settings.demo_password:
    raise RuntimeError(
        "DEMO_PASSWORD must be configured"
    )

if (
    not settings.admin_api_key
    or settings.admin_api_key == "change-me"
):
    raise RuntimeError(
        "A secure ADMIN_API_KEY must be configured"
    )


app.add_middleware(
    SessionMiddleware,
    secret_key=settings.session_secret,
    session_cookie="astrix_session",
    max_age=60 * 60 * 8,
    same_site="strict",
    https_only=settings.session_https_only,
)

app.state.limiter = limiter

app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler
)


app.include_router(router)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse(
    request=request,
    name="index.html",
    context={"request": request, "app_name": settings.app_name},
)