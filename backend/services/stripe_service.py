"""services/stripe_service.py — Stripe Billing completo"""
import os, stripe, logging
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

stripe.api_key = os.environ.get("STRIPE_SECRET_KEY", "")

PRICES = {
    "essencial":     os.environ.get("STRIPE_PRICE_ESSENCIAL", ""),
    "profissional":  os.environ.get("STRIPE_PRICE_PROFISSIONAL", ""),
    "enterprise":    os.environ.get("STRIPE_PRICE_ENTERPRISE", ""),
}
TRIAL_DAYS  = int(os.environ.get("STRIPE_TRIAL_DAYS", 7))
APP_URL     = os.environ.get("APP_URL", "http://localhost:3000")
WEBHOOK_SEC = os.environ.get("STRIPE_WEBHOOK_SECRET", "")

# ── Criar ou recuperar Customer ───────────────────────────────────────────────
async def get_or_create_customer(db, user_id: str) -> str:
    user = await db.users.find_one({"user_id": user_id}, {"_id": 0})
    if not user: raise ValueError("Usuário não encontrado")

    if user.get("stripe_customer_id"):
        return user["stripe_customer_id"]

    customer = stripe.Customer.create(
        email=user["email"],
        name=user.get("nome", ""),
        metadata={"user_id": user_id},
    )
    await db.users.update_one(
        {"user_id": user_id},
        {"$set": {"stripe_customer_id": customer.id}}
    )
    logger.info(f"Customer Stripe criado: {customer.id} para user {user_id}")
    return customer.id

# ── Criar sessão de Checkout (com trial) ─────────────────────────────────────
async def criar_checkout(db, user_id: str, plano: str) -> str:
    price_id = PRICES.get(plano)
    if not price_id:
        raise ValueError(f"Plano inválido ou não configurado: {plano}")

    customer_id = await get_or_create_customer(db, user_id)

    session = stripe.checkout.Session.create(
        customer=customer_id,
        mode="subscription",
        line_items=[{"price": price_id, "quantity": 1}],
        subscription_data={
            "trial_period_days": TRIAL_DAYS,
            "metadata": {"user_id": user_id, "plano": plano},
        },
        payment_method_collection="always",   # coleta cartão mesmo no trial
        allow_promotion_codes=True,
        success_url=f"{APP_URL}/app?checkout=sucesso&plano={plano}",
        cancel_url=f"{APP_URL}/planos?checkout=cancelado",
        metadata={"user_id": user_id, "plano": plano},
        locale="pt-BR",
    )
    return session.url

# ── Portal do cliente (trocar plano, cancelar, faturas) ───────────────────────
async def portal_cliente(db, user_id: str) -> str:
    customer_id = await get_or_create_customer(db, user_id)
    session = stripe.billing_portal.Session.create(
        customer=customer_id,
        return_url=f"{APP_URL}/app/configuracoes",
    )
    return session.url

# ── Verificar e processar webhook ─────────────────────────────────────────────
def verificar_webhook(payload: bytes, sig: str) -> stripe.Event:
    if not WEBHOOK_SEC:
        raise ValueError("STRIPE_WEBHOOK_SECRET não configurado")
    return stripe.Webhook.construct_event(payload, sig, WEBHOOK_SEC)

# ── Sincronizar assinatura no banco ──────────────────────────────────────────
async def sincronizar_assinatura(db, subscription: stripe.Subscription):
    user_id = subscription.metadata.get("user_id")
    if not user_id:
        # tenta pelo customer
        customer = stripe.Customer.retrieve(subscription.customer)
        user_id  = customer.metadata.get("user_id")
    if not user_id:
        logger.warning(f"Webhook sem user_id: sub {subscription.id}")
        return

    plano  = subscription.metadata.get("plano", "essencial")
    status = subscription.status  # trialing|active|past_due|canceled|unpaid

    trial_end = None
    if subscription.trial_end:
        trial_end = datetime.fromtimestamp(subscription.trial_end, tz=timezone.utc)

    period_end = None
    if subscription.current_period_end:
        period_end = datetime.fromtimestamp(subscription.current_period_end, tz=timezone.utc)

    await db.users.update_one(
        {"user_id": user_id},
        {"$set": {
            "stripe_subscription_id": subscription.id,
            "subscription_status":   status,
            "subscription_plan":     plano,
            "trial_ends_at":         trial_end,
            "current_period_end":    period_end,
            "updated_at":            datetime.now(timezone.utc),
        }}
    )
    logger.info(f"Assinatura sincronizada: user={user_id} status={status} plano={plano}")

    # Notifica por e-mail conforme o evento
    from services.email_service import enviar_email_assinatura
    email_status = status
    # Se trial vai terminar em 2 dias, manda aviso específico
    if hasattr(subscription, 'trial_end') and subscription.trial_end:
        import time
        days_left = (subscription.trial_end - int(time.time())) / 86400
        if 1 <= days_left <= 3:
            email_status = "trial_will_end"
    await enviar_email_assinatura(db, user_id, email_status, plano, trial_end)

# ── Cancelar assinatura imediatamente ────────────────────────────────────────
async def cancelar_assinatura(db, user_id: str):
    user = await db.users.find_one({"user_id": user_id}, {"_id": 0})
    sub_id = user.get("stripe_subscription_id")
    if not sub_id:
        raise ValueError("Nenhuma assinatura ativa")
    stripe.Subscription.cancel(sub_id)
    await db.users.update_one(
        {"user_id": user_id},
        {"$set": {"subscription_status": "canceled"}}
    )

# ── Reativar (ao atualizar cartão via portal) ─────────────────────────────────
async def status_assinatura(db, user_id: str) -> dict:
    user = await db.users.find_one({"user_id": user_id}, {"_id": 0})
    return {
        "status":       user.get("subscription_status", "none"),
        "plano":        user.get("subscription_plan"),
        "trial_ends":   user.get("trial_ends_at"),
        "period_end":   user.get("current_period_end"),
        "portal_url":   None,  # gerado sob demanda
    }
