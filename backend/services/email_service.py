"""services/email_service.py — envio de e-mails transacionais via Resend"""
import os, httpx, logging
logger = logging.getLogger(__name__)

RESEND_KEY    = os.environ.get("RESEND_API_KEY","")
SENDER_EMAIL  = os.environ.get("SENDER_EMAIL","noreply@sempendencia.com.br")
APP_URL       = os.environ.get("APP_URL","http://localhost:3000")

async def _send(to: str, subject: str, html: str):
    if not RESEND_KEY:
        logger.info(f"[MOCK EMAIL] Para: {to} | Assunto: {subject}")
        return
    try:
        async with httpx.AsyncClient(timeout=10) as cli:
            r = await cli.post(
                "https://api.resend.com/emails",
                headers={"Authorization": f"Bearer {RESEND_KEY}","Content-Type":"application/json"},
                json={"from": SENDER_EMAIL,"to": [to],"subject": subject,"html": html}
            )
            r.raise_for_status()
    except Exception as e:
        logger.error(f"Erro ao enviar e-mail: {e}")

async def enviar_email_assinatura(db, user_id: str, status: str, plano: str, trial_end=None):
    user = await db.users.find_one({"user_id": user_id}, {"_id": 0})
    if not user: return
    email = user.get("email","")
    nome  = (user.get("nome","") or "").split()[0] or "usuária"
    templates = {
        "trialing": {
            "subject": "Bem-vinda ao SemPendência! Seu trial de 7 dias começou",
            "html": f"<h2>Olá, {nome}!</h2><p>Seu período de teste de <strong>7 dias grátis</strong> está ativo no plano <strong>{plano}</strong>.</p><p>Seu cartão só será cobrado ao final do período.</p>"
        },
        "active": {
            "subject": "Pagamento confirmado — SemPendência",
            "html": f"<h2>Pagamento confirmado, {nome}!</h2><p>Sua assinatura do plano <strong>{plano}</strong> está ativa.</p>"
        },
        "past_due": {
            "subject": "⚠ Pagamento falhou — Atualize seu cartão",
            "html": f"<h2>Oi {nome}, precisamos da sua atenção</h2><p>O pagamento não foi processado. <a href='{APP_URL}/app/assinatura'>Atualize seu cartão aqui</a>.</p>"
        },
        "canceled": {
            "subject": "Assinatura cancelada — SemPendência",
            "html": f"<h2>Assinatura cancelada</h2><p>Sentimos muito, {nome}. Seus dados ficam por 30 dias. <a href='{APP_URL}/planos'>Reativar</a></p>"
        },
        "trial_will_end": {
            "subject": "⏰ Seu trial termina em 2 dias",
            "html": f"<h2>Oi {nome}!</h2><p>Seu período de teste termina em breve. Seu cartão será cobrado automaticamente.</p><p>Para cancelar: <a href='{APP_URL}/app/assinatura'>gerenciar assinatura</a>.</p>"
        },
    }
    t = templates.get(status)
    if t:
        await _send(email, t["subject"], t["html"])
