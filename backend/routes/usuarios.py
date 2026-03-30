"""routes/usuarios.py"""
from fastapi import APIRouter, HTTPException, Cookie, Header
from datetime import datetime, timezone
import uuid
from models import UsuarioCreate, UsuarioUpdate
from deps import get_current_user
from services.auth_utils import hash_password

router = APIRouter(prefix="/usuarios", tags=["Usuários"])
def _db(): from server import db; return db
async def _admin(st, auth):
    u = await get_current_user(st, auth)
    if u["role"] != "admin": raise HTTPException(403, "Acesso negado")
    return u

@router.get("")
async def listar(session_token=Cookie(default=None), authorization=Header(default=None)):
    await _admin(session_token, authorization)
    return await _db().users.find({}, {"_id":0,"password_hash":0}).to_list(100)

@router.put("/{uid}")
async def atualizar(uid: str, b: UsuarioUpdate, session_token=Cookie(default=None), authorization=Header(default=None)):
    await _admin(session_token, authorization)
    data = b.model_dump(exclude_unset=True)
    if "password" in data: data["password_hash"] = hash_password(data.pop("password"))
    data["updated_at"] = datetime.now(timezone.utc)
    await _db().users.update_one({"user_id": uid}, {"$set": data})
    return await _db().users.find_one({"user_id": uid}, {"_id":0,"password_hash":0})

@router.delete("/{uid}")
async def deletar(uid: str, session_token=Cookie(default=None), authorization=Header(default=None)):
    me = await _admin(session_token, authorization)
    if me["user_id"] == uid: raise HTTPException(400, "Não pode excluir sua própria conta")
    await _db().users.delete_one({"user_id": uid})
    await _db().user_sessions.delete_many({"user_id": uid})
    return {"message": "Usuário excluído"}
