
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

    if request.session.get("authenticated") is not True:
        raise HTTPException(
            status_code=401,
            detail="Authentication required"
        )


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
