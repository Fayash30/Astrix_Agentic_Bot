
import secrets

from fastapi import HTTPException, Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.config import get_settings


settings = get_settings()

limiter = Limiter(
    key_func=get_remote_address
)


def require_session(request: Request):

    session = request.session

    if (
        session.get("authenticated") is not True
        or session.get("role") not in {"owner", "guest"}
        or not session.get("owner_id")
    ):
        raise HTTPException(
            status_code=401,
            detail="Authentication required"
        )

    if (
        session["role"] == "guest"
        and not settings.guest_access_enabled
    ):
        raise HTTPException(
            status_code=403,
            detail="Guest access is disabled"
        )


def require_owner(request: Request):

    require_session(request)

    if request.session["role"] != "owner":
        raise HTTPException(
            status_code=403,
            detail="Owner access required"
        )


def current_owner(request: Request) -> str:

    require_session(request)

    return request.session["owner_id"]


def verify_demo_password(password: str) -> bool:

    expected = settings.demo_password

    if not expected:
        return False

    return secrets.compare_digest(
        password.encode("utf-8"),
        expected.encode("utf-8")
    )


def verify_admin_key(key: str):

    expected = settings.admin_api_key

    if (
        not expected
        or expected == "change-me"
        or not secrets.compare_digest(
            key.encode("utf-8"),
            expected.encode("utf-8")
        )
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid admin key"
        )
