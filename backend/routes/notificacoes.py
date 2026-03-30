"""routes/notificacoes.py"""
from fastapi import APIRouter, Cookie, Header
from datetime import datetime, timezone
from typing import Optional
import uuid
from deps import get_current_user

router = APIRouter(prefix="/notificacoes", tags=["Notificações"])
def _db(): from server import db; return db
async def _auth(st, auth): return await get_current_user(st, auth)

@router.get("")
async def listar(session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization)
    return await _db().notificacoes.find(
        {"user_id": u["user_id"]}, {"_id":0}
    ).sort("created_at", -1).limit(50).to_list(50)

@router.get("/nao-lidas")
async def nao_lidas(session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization)
    count = await _db().notificacoes.count_documents({"user_id": u["user_id"], "lida": False})
    return {"total": count}

@router.put("/{nid}/ler")
async def marcar_lida(nid: str, session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization)
    await _db().notificacoes.update_one(
        {"notif_id": nid, "user_id": u["user_id"]},
        {"$set": {"lida": True}}
    )
    return {"message": "Marcada como lida"}

@router.put("/ler-todas")
async def ler_todas(session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization)
    await _db().notificacoes.update_many(
        {"user_id": u["user_id"], "lida": False},
        {"$set": {"lida": True}}
    )
    return {"message": "Todas marcadas como lidas"}

@router.delete("/{nid}")
async def deletar(nid: str, session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization)
    await _db().notificacoes.delete_one({"notif_id": nid, "user_id": u["user_id"]})
    return {"message": "Notificação excluída"}
