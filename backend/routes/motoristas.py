"""routes/motoristas.py"""
from fastapi import APIRouter, HTTPException, Cookie, Header
from datetime import datetime, timezone, date
import uuid
from models import MotoristaCreate, MotoristaUpdate
from deps import get_current_user

router = APIRouter(prefix="/motoristas", tags=["Motoristas"])
def _db(): from server import db; return db
async def _auth(st, auth, roles=None):
    u = await get_current_user(st, auth)
    if roles and u["role"] not in roles: raise HTTPException(403, "Acesso negado")
    return u

def _calc_risco(motorista: dict) -> str:
    pontos = (motorista.get("cnh") or {}).get("pontuacao", 0) or 0
    suspensao = (motorista.get("cnh") or {}).get("suspensao", False)
    multas = motorista.get("multas_count", 0)
    if suspensao or pontos >= 20:      return "critico"
    if pontos >= 15 or multas >= 5:    return "alto"
    if pontos >= 8  or multas >= 3:    return "medio"
    return "baixo"

def _serial(doc: dict) -> dict:
    for k in ("cnh_expiry", "validade"):
        if k in doc and isinstance(doc[k], date):
            doc[k] = doc[k].isoformat()
    if isinstance(doc.get("cnh"), dict):
        cnh = doc["cnh"]
        if isinstance(cnh.get("validade"), date):
            cnh["validade"] = cnh["validade"].isoformat()
    if isinstance(doc.get("toxicologico"), dict):
        tox = doc["toxicologico"]
        for k in ("ultimo_exame","proximo_exame","vencimento"):
            if isinstance(tox.get(k), date): tox[k] = tox[k].isoformat()
    return doc

@router.post("", status_code=201)
async def criar(b: MotoristaCreate, session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization, ["admin","operador"])
    db = _db()
    from middleware.subscription import verificar_acesso
    await verificar_acesso(db, u["user_id"])
    if await db.motoristas.find_one({"cpf": b.cpf, "user_id": u["user_id"]}):
        raise HTTPException(400, "CPF já cadastrado")
    mid = f"motorista_{uuid.uuid4().hex[:12]}"
    dados = b.model_dump()
    # serializar datas
    if dados.get("cnh") and isinstance(dados["cnh"].get("validade"), date):
        dados["cnh"]["validade"] = dados["cnh"]["validade"].isoformat()
    doc = {**dados, "motorista_id": mid, "user_id": u["user_id"],
           "status": "ativo", "nivel_risco": "baixo", "multas_count": 0,
           "created_at": datetime.now(timezone.utc)}
    await db.motoristas.insert_one(doc)
    doc.pop("_id", None)
    return _serial(doc)

@router.get("")
async def listar(session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization)
    docs = await _db().motoristas.find({"user_id": u["user_id"]}, {"_id": 0}).to_list(1000)
    for d in docs: d["nivel_risco"] = _calc_risco(d)
    return [_serial(d) for d in docs]

@router.get("/{mid}")
async def get(mid: str, session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization)
    d = await _db().motoristas.find_one({"motorista_id": mid, "user_id": u["user_id"]}, {"_id": 0})
    if not d: raise HTTPException(404, "Motorista não encontrado")
    d["nivel_risco"] = _calc_risco(d)
    return _serial(d)

@router.put("/{mid}")
async def atualizar(mid: str, b: MotoristaUpdate, session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization, ["admin","operador"])
    data = b.model_dump(exclude_unset=True)
    if data.get("cnh") and isinstance(data["cnh"].get("validade"), date):
        data["cnh"]["validade"] = data["cnh"]["validade"].isoformat()
    data["updated_at"] = datetime.now(timezone.utc)
    await _db().motoristas.update_one({"motorista_id": mid, "user_id": u["user_id"]}, {"$set": data})
    d = await _db().motoristas.find_one({"motorista_id": mid}, {"_id": 0})
    d["nivel_risco"] = _calc_risco(d)
    return _serial(d)

@router.delete("/{mid}")
async def deletar(mid: str, session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization, ["admin"])
    await _db().motoristas.delete_one({"motorista_id": mid, "user_id": u["user_id"]})
    return {"message": "Motorista excluído"}

@router.get("/{mid}/historico-multas")
async def historico(mid: str, session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization)
    multas = await _db().multas.find({"motorista_id": mid, "user_id": u["user_id"]}, {"_id": 0}).to_list(500)
    return multas
