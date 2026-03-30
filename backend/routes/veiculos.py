"""routes/veiculos.py"""
from fastapi import APIRouter, HTTPException, Cookie, Header, UploadFile, File, Query
from datetime import datetime, timezone, date
from typing import Optional
import uuid
from models import VeiculoCreate, VeiculoUpdate, MultaCreate, MultaUpdate, RecursoCreate, RecursoUpdate, AnttCreate, AnttUpdate
from deps import get_current_user

# ── helpers ───────────────────────────────────────────────────────────────────
def _db(): from server import db; return db
def _ds(v): return v.isoformat() if isinstance(v, date) else v
def _do(v):
    if isinstance(v, str):
        try: return date.fromisoformat(v[:10])
        except: pass
    return v

async def _auth(st, auth, roles=None):
    u = await get_current_user(st, auth)
    if roles and u["role"] not in roles: raise HTTPException(403, "Acesso negado")
    return u

# ── VEÍCULOS ──────────────────────────────────────────────────────────────────
router = APIRouter(prefix="/veiculos", tags=["Veículos"])

@router.post("", status_code=201)
async def criar_veiculo(b: VeiculoCreate, session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization, ["admin","operador"])
    db = _db()
    from middleware.subscription import verificar_acesso
    await verificar_acesso(db, u["user_id"])
    placa = b.placa.upper().replace("-","")
    if await db.veiculos.find_one({"placa": placa, "user_id": u["user_id"]}):
        raise HTTPException(400, "Placa já cadastrada")
    vid = f"veiculo_{uuid.uuid4().hex[:12]}"
    doc = {**b.model_dump(), "placa": placa, "veiculo_id": vid,
           "user_id": u["user_id"], "multas_count": 0, "created_at": datetime.now(timezone.utc)}
    await db.veiculos.insert_one(doc); doc.pop("_id", None); return doc

@router.get("")
async def listar_veiculos(session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization)
    return await _db().veiculos.find({"user_id": u["user_id"]}, {"_id": 0}).to_list(1000)

@router.get("/{vid}")
async def get_veiculo(vid: str, session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization)
    v = await _db().veiculos.find_one({"veiculo_id": vid, "user_id": u["user_id"]}, {"_id": 0})
    if not v: raise HTTPException(404, "Veículo não encontrado")
    return v

@router.put("/{vid}")
async def atualizar_veiculo(vid: str, b: VeiculoUpdate, session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization, ["admin","operador"])
    data = {**b.model_dump(exclude_unset=True), "updated_at": datetime.now(timezone.utc)}
    await _db().veiculos.update_one({"veiculo_id": vid, "user_id": u["user_id"]}, {"$set": data})
    return await _db().veiculos.find_one({"veiculo_id": vid, "user_id": u["user_id"]}, {"_id": 0})

@router.delete("/{vid}")
async def deletar_veiculo(vid: str, session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization, ["admin"])
    await _db().veiculos.delete_one({"veiculo_id": vid, "user_id": u["user_id"]})
    return {"message": "Veículo excluído"}

# ── MULTAS ────────────────────────────────────────────────────────────────────
multas_router = APIRouter(prefix="/multas", tags=["Multas"])

@multas_router.post("", status_code=201)
async def criar_multa(b: MultaCreate, session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization, ["admin","operador"])
    db = _db()
    if await db.multas.find_one({"auto_infracao": b.auto_infracao, "user_id": u["user_id"]}):
        raise HTTPException(400, "Auto de infração já cadastrado")
    mid = f"multa_{uuid.uuid4().hex[:12]}"
    d = b.model_dump()
    d["data_infracao"] = _ds(d["data_infracao"])
    d["vencimento"] = _ds(d["vencimento"])
    doc = {**d, "multa_id": mid, "user_id": u["user_id"],
           "status": "pendente", "condutor_indicado": False,
           "pdf_url": None, "created_at": datetime.now(timezone.utc)}
    await db.multas.insert_one(doc)
    await db.empresas.update_one({"empresa_id": b.empresa_id}, {"$inc": {"multas_count": 1}})
    doc.pop("_id", None); return doc

@multas_router.get("")
async def listar_multas(
    session_token=Cookie(default=None), authorization=Header(default=None),
    status: Optional[str] = Query(default=None),
    empresa_id: Optional[str] = Query(default=None),
    origem: Optional[str] = Query(default=None),
):
    u = await _auth(session_token, authorization)
    q = {"user_id": u["user_id"]}
    if status:     q["status"] = status
    if empresa_id: q["empresa_id"] = empresa_id
    if origem:     q["origem"] = origem
    return await _db().multas.find(q, {"_id": 0}).sort("created_at", -1).to_list(1000)

@multas_router.get("/{mid}")
async def get_multa(mid: str, session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization)
    m = await _db().multas.find_one({"multa_id": mid, "user_id": u["user_id"]}, {"_id": 0})
    if not m: raise HTTPException(404, "Multa não encontrada")
    return m

@multas_router.put("/{mid}")
async def atualizar_multa(mid: str, b: MultaUpdate, session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization, ["admin","operador"])
    data = {k: _ds(v) if isinstance(v, date) else v for k, v in b.model_dump(exclude_unset=True).items()}
    data["updated_at"] = datetime.now(timezone.utc)
    await _db().multas.update_one({"multa_id": mid, "user_id": u["user_id"]}, {"$set": data})
    return await _db().multas.find_one({"multa_id": mid}, {"_id": 0})

@multas_router.delete("/{mid}")
async def deletar_multa(mid: str, session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization, ["admin"])
    await _db().multas.delete_one({"multa_id": mid, "user_id": u["user_id"]})
    return {"message": "Multa excluída"}

@multas_router.post("/{mid}/upload-pdf")
async def upload_pdf(mid: str, file: UploadFile = File(...),
                     session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization, ["admin","operador"])
    from services.arquivo_service import salvar_arquivo
    dados = await salvar_arquivo(file, subpasta="multas")
    await _db().multas.update_one({"multa_id": mid, "user_id": u["user_id"]}, {"$set": {"pdf_url": dados["url"]}})
    return dados

# ── RECURSOS ──────────────────────────────────────────────────────────────────
recursos_router = APIRouter(prefix="/recursos", tags=["Recursos"])

PRAZOS = {"defesa_previa": 30, "jari": 30, "cetran": 30}

@recursos_router.post("", status_code=201)
async def criar_recurso(b: RecursoCreate, session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization, ["admin","operador"])
    db = _db()
    multa = await db.multas.find_one({"multa_id": b.multa_id, "user_id": u["user_id"]}, {"_id": 0})
    if not multa: raise HTTPException(404, "Multa não encontrada")
    from datetime import timedelta
    rid = f"recurso_{uuid.uuid4().hex[:12]}"
    hoje = date.today()
    prazo = hoje + timedelta(days=PRAZOS.get(b.tipo, 30))
    doc = {**b.model_dump(), "recurso_id": rid, "user_id": u["user_id"],
           "status": "pendente", "data_protocolo": _ds(hoje), "prazo": _ds(prazo),
           "documentos": [], "created_at": datetime.now(timezone.utc)}
    await db.recursos.insert_one(doc)
    await db.multas.update_one({"multa_id": b.multa_id}, {"$set": {"status": "recurso"}})
    doc.pop("_id", None); return doc

@recursos_router.get("")
async def listar_recursos(session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization)
    return await _db().recursos.find({"user_id": u["user_id"]}, {"_id": 0}).sort("created_at", -1).to_list(500)

@recursos_router.put("/{rid}")
async def atualizar_recurso(rid: str, b: RecursoUpdate, session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization, ["admin","operador"])
    data = {k: _ds(v) if isinstance(v, date) else v for k, v in b.model_dump(exclude_unset=True).items()}
    data["updated_at"] = datetime.now(timezone.utc)
    await _db().recursos.update_one({"recurso_id": rid, "user_id": u["user_id"]}, {"$set": data})
    return await _db().recursos.find_one({"recurso_id": rid}, {"_id": 0})

@recursos_router.delete("/{rid}")
async def deletar_recurso(rid: str, session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization, ["admin"])
    await _db().recursos.delete_one({"recurso_id": rid, "user_id": u["user_id"]})
    return {"message": "Recurso excluído"}

# ── ANTT ──────────────────────────────────────────────────────────────────────
antt_router = APIRouter(prefix="/antt", tags=["ANTT"])

@antt_router.post("", status_code=201)
async def criar_antt(b: AnttCreate, session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization, ["admin","operador"])
    aid = f"antt_{uuid.uuid4().hex[:12]}"
    d = b.model_dump()
    if d.get("data_infracao"): d["data_infracao"] = _ds(d["data_infracao"])
    doc = {**d, "antt_id": aid, "user_id": u["user_id"], "created_at": datetime.now(timezone.utc)}
    await _db().antt.insert_one(doc); doc.pop("_id", None); return doc

@antt_router.get("")
async def listar_antt(session_token=Cookie(default=None), authorization=Header(default=None),
                      empresa_id: Optional[str] = Query(default=None)):
    u = await _auth(session_token, authorization)
    q = {"user_id": u["user_id"]}
    if empresa_id: q["empresa_id"] = empresa_id
    return await _db().antt.find(q, {"_id": 0}).to_list(500)

@antt_router.put("/{aid}")
async def atualizar_antt(aid: str, b: AnttUpdate, session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization, ["admin","operador"])
    data = {**b.model_dump(exclude_unset=True), "updated_at": datetime.now(timezone.utc)}
    await _db().antt.update_one({"antt_id": aid, "user_id": u["user_id"]}, {"$set": data})
    return await _db().antt.find_one({"antt_id": aid}, {"_id": 0})

@antt_router.delete("/{aid}")
async def deletar_antt(aid: str, session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization, ["admin"])
    await _db().antt.delete_one({"antt_id": aid, "user_id": u["user_id"]})
    return {"message": "Registro ANTT excluído"}

# ── CNH ───────────────────────────────────────────────────────────────────────
cnh_router = APIRouter(prefix="/cnh", tags=["CNH"])

@cnh_router.get("")
async def listar_cnh(session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization)
    motoristas = await _db().motoristas.find({"user_id": u["user_id"]}, {"_id": 0}).to_list(1000)
    return [{"motorista_id": m["motorista_id"], "nome": m["nome"],
             "empresa_id": m.get("empresa_id"), "cnh": m.get("cnh"),
             "toxicologico": m.get("toxicologico"), "nivel_risco": m.get("nivel_risco")}
            for m in motoristas]

@cnh_router.post("/atualizar/{motorista_id}")
async def atualizar_cnh_govbr(motorista_id: str, session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization, ["admin","operador"])
    db = _db()
    motorista = await db.motoristas.find_one({"motorista_id": motorista_id, "user_id": u["user_id"]}, {"_id": 0})
    if not motorista: raise HTTPException(404, "Motorista não encontrado")
    cpf = motorista.get("cpf", "")
    from automation.renach import coletar_cnh_renach
    dados = await coletar_cnh_renach(db, u["user_id"], cpf)
    if dados:
        cnh_atual = motorista.get("cnh") or {}
        cnh_atual.update({k: v for k, v in dados.items() if k not in ("cpf","coletado_em")})
        cnh_atual["ultima_atualizacao"] = datetime.now(timezone.utc).isoformat()
        await db.motoristas.update_one({"motorista_id": motorista_id}, {"$set": {"cnh": cnh_atual}})
    return {"status": "ok", "dados_coletados": dados}
