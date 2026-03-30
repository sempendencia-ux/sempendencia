"""routes/assinaturas.py — checkout, webhook, portal, status"""
from fastapi import APIRouter, HTTPException, Request, Cookie, Header, Body
from fastapi.responses import JSONResponse
import logging, stripe as stripe_lib

from deps import get_current_user
from services.stripe_service import (
    criar_checkout, portal_cliente, verificar_webhook,
    sincronizar_assinatura, cancelar_assinatura, status_assinatura
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/assinaturas", tags=["Assinaturas"])

def _db():
    from server import db; return db

async def _auth(st, auth):
    return await get_current_user(st, auth)

PLANOS_VALIDOS = {"essencial", "profissional", "enterprise"}

# ── Status da assinatura do usuário logado ────────────────────────────────────
@router.get("/status")
async def get_status(session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization)
    return await status_assinatura(_db(), u["user_id"])

# ── Iniciar checkout (redireciona para Stripe) ────────────────────────────────
@router.post("/checkout/{plano}")
async def checkout(plano: str,
                   session_token=Cookie(default=None),
                   authorization=Header(default=None)):
    if plano not in PLANOS_VALIDOS:
        raise HTTPException(400, f"Plano inválido: {plano}")
    u = await _auth(session_token, authorization)

    # Se já tem assinatura ativa, manda para o portal
    db = _db()
    user = await db.users.find_one({"user_id": u["user_id"]}, {"_id": 0})
    if user.get("subscription_status") in ("active", "trialing"):
        url = await portal_cliente(db, u["user_id"])
        return {"redirect_url": url}

    try:
        url = await criar_checkout(db, u["user_id"], plano)
        return {"redirect_url": url}
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        logger.error(f"Erro checkout: {e}")
        raise HTTPException(500, "Erro ao iniciar checkout")

# ── Portal do cliente ─────────────────────────────────────────────────────────
@router.get("/portal")
async def portal(session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization)
    try:
        url = await portal_cliente(_db(), u["user_id"])
        return {"redirect_url": url}
    except Exception as e:
        logger.error(f"Erro portal: {e}")
        raise HTTPException(500, "Erro ao abrir portal")

# ── Cancelar assinatura ───────────────────────────────────────────────────────
@router.delete("/cancelar")
async def cancelar(session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization)
    try:
        await cancelar_assinatura(_db(), u["user_id"])
        return {"message": "Assinatura cancelada"}
    except ValueError as e:
        raise HTTPException(400, str(e))

# ── Webhook Stripe ────────────────────────────────────────────────────────────
@router.post("/webhook", include_in_schema=False)
async def webhook(request: Request):
    payload   = await request.body()
    sig       = request.headers.get("stripe-signature", "")

    try:
        event = verificar_webhook(payload, sig)
    except stripe_lib.error.SignatureVerificationError:
        logger.warning("Webhook: assinatura inválida")
        raise HTTPException(400, "Assinatura inválida")
    except ValueError as e:
        raise HTTPException(400, str(e))

    db = _db()
    et = event["type"]
    logger.info(f"Webhook recebido: {et}")

    # Eventos que interessam
    if et in (
        "customer.subscription.created",
        "customer.subscription.updated",
        "customer.subscription.deleted",
        "customer.subscription.trial_will_end",
    ):
        sub = event["data"]["object"]
        await sincronizar_assinatura(db, sub)

    elif et == "invoice.payment_failed":
        inv    = event["data"]["object"]
        sub_id = inv.get("subscription")
        if sub_id:
            sub = stripe_lib.Subscription.retrieve(sub_id)
            await sincronizar_assinatura(db, sub)

    elif et == "invoice.payment_succeeded":
        inv    = event["data"]["object"]
        sub_id = inv.get("subscription")
        if sub_id:
            sub = stripe_lib.Subscription.retrieve(sub_id)
            await sincronizar_assinatura(db, sub)

    elif et == "checkout.session.completed":
        sess   = event["data"]["object"]
        sub_id = sess.get("subscription")
        if sub_id:
            sub = stripe_lib.Subscription.retrieve(sub_id)
            # injeta plano nos metadados caso não tenha
            plano = sess.get("metadata", {}).get("plano", "essencial")
            if not sub.metadata.get("plano"):
                stripe_lib.Subscription.modify(sub_id, metadata={"plano": plano, **dict(sub.metadata)})
                sub = stripe_lib.Subscription.retrieve(sub_id)
            await sincronizar_assinatura(db, sub)

    return JSONResponse({"received": True})
