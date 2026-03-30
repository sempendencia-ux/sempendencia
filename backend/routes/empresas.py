"""routes/empresas.py"""
from fastapi import APIRouter, HTTPException, Cookie, Header
from datetime import datetime, timezone
from typing import Optional
import uuid
from models import EmpresaCreate, EmpresaUpdate
from deps import get_current_user

router = APIRouter(prefix="/empresas", tags=["Empresas"])
def _db():
    from server import db; return db
async def _auth(st, auth, roles=None):
    u = await get_current_user(st, auth)
    if roles and u["role"] not in roles: raise HTTPException(403, "Acesso negado")
    return u

@router.post("", status_code=201)
async def criar(b: EmpresaCreate, session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization, ["admin","operador"])
    db = _db()
    from middleware.subscription import verificar_acesso
    await verificar_acesso(db, u["user_id"])
    if await db.empresas.find_one({"cnpj": b.cnpj, "user_id": u["user_id"]}):
        raise HTTPException(400, "CNPJ já cadastrado")
    eid = f"empresa_{uuid.uuid4().hex[:12]}"
    doc = {**b.model_dump(), "empresa_id": eid, "user_id": u["user_id"],
           "status": "ativa", "govbr_linked": False,
           "veiculos_count": 0, "motoristas_count": 0, "multas_count": 0,
           "created_at": datetime.now(timezone.utc)}
    await db.empresas.insert_one(doc); doc.pop("_id", None); return doc

@router.get("")
async def listar(session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization)
    return await _db().empresas.find({"user_id": u["user_id"]}, {"_id": 0}).to_list(500)

@router.get("/{eid}")
async def get(eid: str, session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization)
    e = await _db().empresas.find_one({"empresa_id": eid, "user_id": u["user_id"]}, {"_id": 0})
    if not e: raise HTTPException(404, "Empresa não encontrada")
    return e

@router.put("/{eid}")
async def atualizar(eid: str, b: EmpresaUpdate, session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization, ["admin","operador"])
    data = {k: v for k, v in b.model_dump(exclude_unset=True).items()}
    data["updated_at"] = datetime.now(timezone.utc)
    await _db().empresas.update_one({"empresa_id": eid, "user_id": u["user_id"]}, {"$set": data})
    return await _db().empresas.find_one({"empresa_id": eid, "user_id": u["user_id"]}, {"_id": 0})

@router.delete("/{eid}")
async def deletar(eid: str, session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization, ["admin"])
    await _db().empresas.delete_one({"empresa_id": eid, "user_id": u["user_id"]})
    return {"message": "Empresa excluída"}
