import secrets
import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .schemas import Account, Login, Registration, Session
from .security import SESSION_SECONDS, hash_password, token_digest, verify_password
from .store import connection

router = APIRouter(prefix="/api/auth", tags=["authentication"])
bearer = HTTPBearer(auto_error=False)
# Unknown accounts still run the same password derivation as known accounts.
DUMMY_HASH = "00" * 16 + ":" + "00" * 64


def unauthorized(detail: str = "Sign in to continue.") -> HTTPException:
    return HTTPException(401, detail, headers={"WWW-Authenticate": "Bearer"})


def current_user(request: Request, credentials: Annotated[
    HTTPAuthorizationCredentials | None, Depends(bearer)
]) -> Account:
    if not credentials:
        raise unauthorized()
    with connection(request.app.state.database) as db:
        row = db.execute(
            """SELECT u.id, u.email, u.role FROM users AS u
               JOIN sessions AS s ON s.user_id = u.id
               WHERE s.token_hash = ? AND s.expires_at > ?""",
            (token_digest(credentials.credentials), int(request.app.state.clock().timestamp())),
        ).fetchone()
    if row is None:
        raise unauthorized("This session has ended. Sign in again.")
    return Account(**dict(row))


User = Annotated[Account, Depends(current_user)]


def require_admin(user: User) -> Account:
    if user.role != "admin":
        raise HTTPException(403, "Only admins can manage events.")
    return user


Admin = Annotated[Account, Depends(require_admin)]


@router.post("/register", status_code=201)
def register(body: Registration, request: Request) -> Account:
    encoded = hash_password(body.password)
    try:
        with connection(request.app.state.database, write=True) as db:
            row = db.execute(
                "INSERT INTO users (email, password_hash) VALUES (?, ?) RETURNING id, email, role",
                (body.email, encoded),
            ).fetchone()
    except sqlite3.IntegrityError as exc:
        raise HTTPException(409, "An account already exists for that email.") from exc
    return Account(**dict(row))


@router.post("/login")
def login(body: Login, request: Request, response: Response) -> Session:
    with connection(request.app.state.database) as db:
        row = db.execute("SELECT * FROM users WHERE email = ?", (body.email,)).fetchone()
    valid = verify_password(body.password, row["password_hash"] if row else DUMMY_HASH)
    if not valid or row is None:
        raise unauthorized("Email or password is incorrect.")
    token = secrets.token_urlsafe(32)
    now = int(request.app.state.clock().timestamp())
    with connection(request.app.state.database, write=True) as db:
        db.execute("DELETE FROM sessions WHERE expires_at <= ?", (now,))
        db.execute("INSERT INTO sessions VALUES (?, ?, ?)",
                   (token_digest(token), row["id"], now + SESSION_SECONDS))
    response.headers["Cache-Control"] = "no-store"
    return Session(access_token=token, user=Account(**dict(row)))


@router.get("/me")
def me(user: User) -> Account:
    return user


@router.post("/logout", status_code=204)
def logout(request: Request, user: User, credentials: Annotated[
    HTTPAuthorizationCredentials, Depends(bearer)
]) -> None:
    with connection(request.app.state.database, write=True) as db:
        db.execute("DELETE FROM sessions WHERE token_hash = ?", (token_digest(credentials.credentials),))
