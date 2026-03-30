"""routes/configuracoes.py"""
from fastapi import APIRouter, HTTPException, Cookie, Header
from datetime import datetime, timezone
from models import ConfigUpdate
from deps import get_current_user

router = APIRouter(prefix="/configuracoes", tags=["Configurações"])
def _db(): from server import db; return db
async def _auth(st, auth):
    return await get_current_user(st, auth)

@router.get("")
async def get_config(session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization)
    cfg = await _db().configuracoes.find_one({"user_id": u["user_id"]}, {"_id":0})
    if not cfg:
        # Retorna padrões
        return {
            "user_id": u["user_id"],
            "whatsapp_numero": u.get("whatsapp",""),
            "zapi_instance": u.get("zapi_instance",""),
            "zapi_token": "",
            "intervalo_multas_horas": 6,
            "intervalo_antt_horas": 12,
            "intervalo_cnh_horas": 24,
            "intervalo_toxicologico_horas": 24,
            "intervalo_recursos_horas": 6,
            "automacao_ativa": True,
            "notificacoes_ativas": True,
            "indicacao_automatica": True,
        }
    cfg.pop("_id", None)
    return cfg

@router.put("")
async def salvar_config(b: ConfigUpdate, session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization)
    data = {k: v for k, v in b.model_dump(exclude_unset=True).items() if v is not None}
    data["user_id"] = u["user_id"]
    data["updated_at"] = datetime.now(timezone.utc)
    await _db().configuracoes.update_one(
        {"user_id": u["user_id"]},
        {"$set": data},
        upsert=True
    )
    # Atualiza também no documento do usuário para fácil acesso
    user_data = {}
    if "whatsapp_numero" in data: user_data["whatsapp"] = data["whatsapp_numero"]
    if "zapi_instance"   in data: user_data["zapi_instance"] = data["zapi_instance"]
    if "zapi_token"      in data: user_data["zapi_token"] = data["zapi_token"]
    if user_data:
        await _db().users.update_one({"user_id": u["user_id"]}, {"$set": user_data})
    return await get_config(session_token, authorization)

@router.post("/testar-whatsapp")
async def testar_whatsapp(session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization)
    from services.zapi_service import enviar_mensagem
    resultado = await enviar_mensagem(
        _db(), u["user_id"], u.get("whatsapp",""),
        "✅ *SemPendência* — Teste de WhatsApp realizado com sucesso!"
    )
    return resultado

@router.post("/reset")
async def reset_config(session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization)
    if u["role"] != "admin":
        raise HTTPException(403, "Apenas admin pode fazer reset")
    await _db().configuracoes.delete_one({"user_id": u["user_id"]})
    return {"message": "Configurações resetadas para padrão"}
