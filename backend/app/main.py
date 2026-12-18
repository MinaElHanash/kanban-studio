import os
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.staticfiles import StaticFiles

from app.ai import OpenRouterError, chat_with_board
from app.auth import (
    SESSION_COOKIE_NAME,
    create_session_token,
    parse_session_token,
    verify_password,
)
from app.db import (
    create_user,
    database_url,
    get_board_for_user,
    get_db_path,
    get_user_by_id,
    get_user_by_username,
    init_db,
    save_board_for_user,
)
from app.models import (
    BoardData,
    ChatRequest,
    ChatResponse,
    LoginRequest,
    RegisterRequest,
    UserResponse,
)

load_dotenv()

BACKEND_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = Path(os.environ.get("STATIC_DIR", str(BACKEND_DIR / "static")))


_initialized_db_target: tuple[str | None, str] | None = None


def ensure_db_initialized() -> None:
    global _initialized_db_target
    target = (database_url() or None, str(get_db_path()))
    if _initialized_db_target != target:
        init_db()
        _initialized_db_target = target


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ensure_db_initialized()
    yield


app = FastAPI(title="Project Management MVP", lifespan=lifespan)


@app.middleware("http")
async def add_cache_control_headers(request: Request, call_next):
    if request.url.path.startswith("/api/") and request.url.path != "/api/health":
        ensure_db_initialized()
    response = await call_next(request)
    path = request.url.path
    if path.startswith("/_next/static/"):
        response.headers.setdefault("Cache-Control", "public, max-age=31536000, immutable")
    elif path.startswith("/api/") or path == "/" or path.endswith(".html"):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate"
        response.headers["Pragma"] = "no-cache"
    return response


def get_current_user(request: Request) -> UserResponse:
    token = request.cookies.get(SESSION_COOKIE_NAME)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated.",
        )
    parsed = parse_session_token(token)
    if not parsed:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid session.",
        )
    user_id, username = parsed
    user = get_user_by_id(user_id)
    if not user or user["username"] != username:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found.",
        )
    return UserResponse(id=user["id"], username=user["username"])


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def _set_session_cookie(
    request: Request, response: Response, user_id: int, username: str
) -> None:
    token = create_session_token(user_id, username)
    is_https = (
        request.url.scheme == "https"
        or request.headers.get("x-forwarded-proto") == "https"
    )
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        secure=is_https,
        samesite="lax",
        path="/",
    )


@app.post(
    "/api/auth/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    payload: RegisterRequest, request: Request, response: Response
) -> UserResponse:
    existing = get_user_by_username(payload.username)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username is already taken.",
        )
    try:
        user_id = create_user(payload.username, payload.password)
    except Exception as exc:
        if "unique" in str(exc).lower():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Username is already taken.",
            ) from exc
        raise
    get_board_for_user(user_id)
    _set_session_cookie(request, response, user_id, payload.username)
    return UserResponse(id=user_id, username=payload.username)


@app.post("/api/auth/login", response_model=UserResponse)
def login(payload: LoginRequest, request: Request, response: Response) -> UserResponse:
    user = get_user_by_username(payload.username.strip())
    if not user or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )
    _set_session_cookie(request, response, user["id"], user["username"])
    return UserResponse(id=user["id"], username=user["username"])


@app.post("/api/auth/logout")
def logout(response: Response) -> dict[str, str]:
    response.delete_cookie(key=SESSION_COOKIE_NAME, path="/")
    return {"status": "ok"}


@app.get("/api/auth/me", response_model=UserResponse)
def me(current_user: UserResponse = Depends(get_current_user)) -> UserResponse:
    return current_user


@app.get("/api/board", response_model=BoardData)
def read_board(current_user: UserResponse = Depends(get_current_user)) -> BoardData:
    return get_board_for_user(current_user.id)


@app.put("/api/board", response_model=BoardData)
def update_board(
    board: BoardData, current_user: UserResponse = Depends(get_current_user)
) -> BoardData:
    return save_board_for_user(current_user.id, board)


@app.post("/api/chat", response_model=ChatResponse)
def chat(
    payload: ChatRequest, current_user: UserResponse = Depends(get_current_user)
) -> ChatResponse:
    current_board = get_board_for_user(current_user.id)
    try:
        result = chat_with_board(current_board, payload.message, payload.history)
    except OpenRouterError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    if result.updated_board is not None:
        saved_board = save_board_for_user(current_user.id, result.updated_board)
        return ChatResponse(reply=result.reply, board=saved_board, board_updated=True)

    return ChatResponse(reply=result.reply, board=current_board, board_updated=False)


if STATIC_DIR.is_dir():
    app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")
