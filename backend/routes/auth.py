"""routes/auth.py — FIX: role sempre "consultor" no registro público"""
from fastapi import APIRouter, HTTPException, Response, Cookie, Header
from datetime import datetime, timedelta, timezone
import uuid
from models import LoginIn, UsuarioCreate
from services.auth_utils import hash_password, verify_password, create_token
from deps import get_current_user

router = APIRouter(prefix="/auth", tags=["Auth"])
def _db(): from server import db; return db
def _ck(): return dict(httponly=True, secure=True, samesite="none", path="/", max_age=7*86400)

@router.post("/register", status_code=201)
async def register(b: UsuarioCreate, response: Response):
    db = _db()
    if await db.users.find_one({"email": b.email}):
        raise HTTPException(400, "E-mail já cadastrado")
    uid = f"user_{uuid.uuid4().hex[:12]}"
    # FIX CRÍTICO: role SEMPRE "consultor" — nunca aceitar do body
    doc = {"user_id": uid, "email": b.email, "nome": b.nome,
           "role": "consultor",
           "password_hash": hash_password(b.password), "ativo": True,
           "created_at": datetime.now(timezone.utc)}
    await db.users.insert_one(doc)
    token = await _sessao(db, uid, response)
    doc.pop("password_hash"); doc.pop("_id", None)
    return {"user": doc, "session_token": token}

@router.post("/login")
async def login(b: LoginIn, response: Response):
    db = _db()
    user = await db.users.find_one({"email": b.email}, {"_id": 0})
    if not user or not verify_password(b.password, user.get("password_hash", "")):
        raise HTTPException(401, "Credenciais inválidas")
    token = await _sessao(db, user["user_id"], response)
    user.pop("password_hash", None)
    return {"user": user, "session_token": token}

@router.get("/me")
async def me(session_token=Cookie(default=None), authorization=Header(default=None)):
    return await get_current_user(session_token, authorization)

@router.post("/logout")
async def logout(response: Response,
                 session_token=Cookie(default=None), authorization=Header(default=None)):
    db = _db()
    token = session_token or (authorization[7:] if authorization and authorization.startswith("Bearer ") else None)
    if token:
        await db.user_sessions.delete_one({"session_token": token})
    response.delete_cookie("session_token", path="/", secure=True, samesite="none")
    return {"message": "Logout realizado"}

async def _sessao(db, user_id, response):
    token = create_token(user_id)
    exp   = datetime.now(timezone.utc) + timedelta(days=7)
    await db.user_sessions.insert_one({"user_id": user_id, "session_token": token,
                                        "expires_at": exp, "created_at": datetime.now(timezone.utc)})
    response.set_cookie(key="session_token", value=token, **_ck())
    return token
