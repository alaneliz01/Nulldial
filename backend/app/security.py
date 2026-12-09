import secrets

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .config import get_settings

_bearer = HTTPBearer(auto_error=False)


def token_is_valid(token: str | None) -> bool:
    expected = get_settings().admin_token
    return bool(token) and secrets.compare_digest(token, expected)


def require_admin(creds: HTTPAuthorizationCredentials | None = Depends(_bearer)) -> None:
    if creds is None or not token_is_valid(creds.credentials):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "token inválido", headers={"WWW-Authenticate": "Bearer"})
