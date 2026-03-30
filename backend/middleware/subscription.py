"""middleware/subscription.py — controle de acesso por assinatura"""
from fastapi import HTTPException
from datetime import datetime, timezone

async def verificar_acesso(db, user_id: str, allow_past_due: bool = False):
    user = await db.users.find_one({"user_id": user_id}, {"_id": 0})
    if not user:
        raise HTTPException(401, "Usuário não encontrado")
    if user.get("is_internal"):
        return user
    status = user.get("subscription_status", "none")
    if status == "trialing":
        trial_end = user.get("trial_ends_at")
        if trial_end:
            if isinstance(trial_end, str): trial_end = datetime.fromisoformat(trial_end)
            if trial_end.tzinfo is None:   trial_end = trial_end.replace(tzinfo=timezone.utc)
            if trial_end < datetime.now(timezone.utc):
                raise HTTPException(402, detail={"code":"trial_expired","message":"Período de teste expirado. Assine um plano para continuar.","redirect":"/planos"})
        return user
    if status == "active": return user
    if allow_past_due and status == "past_due": return user
    msgs = {"none":"Nenhum plano ativo. Escolha um plano para começar.","canceled":"Assinatura cancelada. Reative para continuar.","unpaid":"Pagamento não realizado. Atualize seu cartão.","past_due":"Pagamento falhou. Atualize seus dados de pagamento."}
    raise HTTPException(402, detail={"code":status or "no_subscription","message":msgs.get(status,"Assinatura necessária."),"redirect":"/planos"})

def plano_permite(user: dict, recurso: str):
    plano = user.get("subscription_plan","essencial")
    limites = {
        "essencial":    {"veiculos":30, "usuarios":1, "whatsapp":False,"api":False},
        "profissional": {"veiculos":999,"usuarios":3, "whatsapp":True, "api":False},
        "enterprise":   {"veiculos":999,"usuarios":999,"whatsapp":True,"api":True},
    }
    return limites.get(plano, limites["essencial"]).get(recurso, False)
