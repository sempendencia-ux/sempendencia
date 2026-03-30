"""
govbr_session.py — Gerencia a sessão autenticada do GOV.BR.

Fluxo:
  1. O frontend chama GET /api/govbr/session-url
  2. O backend abre o GOV.BR numa janela Playwright visível (headed)
     e devolve uma URL de proxy para o frontend exibir num iframe.
  3. A advogada faz login normalmente.
  4. O Playwright detecta o login bem-sucedido, captura os cookies,
     criptografa e salva no MongoDB.
  5. A partir daí, todas as coletas usam esses cookies em modo headless.
"""
import asyncio, json, os, logging
from datetime import datetime, timedelta, timezone
from cryptography.fernet import Fernet
from playwright.async_api import async_playwright, BrowserContext, Page

logger = logging.getLogger(__name__)

GOVBR_URL       = "https://sso.acesso.gov.br/login"
SENATRAN_URL    = "https://portalservicos.senatran.serpro.gov.br"
RENAINF_URL     = "https://www.renainf.serpro.gov.br"
RENACH_URL      = "https://portalservicos.denatran.serpro.gov.br/cnh"
ANTT_URL        = "https://appweb.antt.gov.br/AppMultas"

def _fernet() -> Fernet:
    key = os.environ.get("COOKIE_ENCRYPT_KEY", "")
    if not key:
        # gera uma chave se não existir — em produção defina no .env
        key = Fernet.generate_key().decode()
        logger.warning("COOKIE_ENCRYPT_KEY não definida — usando chave temporária!")
    return Fernet(key.encode() if isinstance(key, str) else key)

def _encrypt(data: dict) -> str:
    return _fernet().encrypt(json.dumps(data).encode()).decode()

def _decrypt(token: str) -> dict:
    return json.loads(_fernet().decrypt(token.encode()).decode())

# ── Salvar / carregar sessão no MongoDB ───────────────────────────────────────
async def salvar_sessao(db, user_id: str, cookies: list, cpf: str = ""):
    enc = _encrypt(cookies)
    exp = datetime.now(timezone.utc) + timedelta(hours=8)
    await db.govbr_sessions.update_one(
        {"user_id": user_id},
        {"$set": {
            "user_id": user_id,
            "cookies_enc": enc,
            "cpf_govbr": cpf,
            "ultimo_login": datetime.now(timezone.utc),
            "expira_em": exp,
            "ativa": True,
        }},
        upsert=True,
    )
    logger.info(f"Sessão GOV.BR salva para user {user_id}")

async def carregar_sessao(db, user_id: str) -> list | None:
    doc = await db.govbr_sessions.find_one({"user_id": user_id, "ativa": True}, {"_id": 0})
    if not doc:
        return None
    exp = doc.get("expira_em")
    if isinstance(exp, str):
        exp = datetime.fromisoformat(exp)
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        await db.govbr_sessions.update_one({"user_id": user_id}, {"$set": {"ativa": False}})
        return None
    return _decrypt(doc["cookies_enc"])

async def status_sessao(db, user_id: str) -> dict:
    doc = await db.govbr_sessions.find_one({"user_id": user_id}, {"_id": 0, "cookies_enc": 0})
    if not doc:
        return {"ativa": False, "cpf_govbr": None, "ultimo_login": None}
    return {
        "ativa": doc.get("ativa", False),
        "cpf_govbr": doc.get("cpf_govbr"),
        "ultimo_login": doc.get("ultimo_login"),
        "expira_em": doc.get("expira_em"),
    }

async def invalidar_sessao(db, user_id: str):
    await db.govbr_sessions.update_one({"user_id": user_id}, {"$set": {"ativa": False}})

# ── Abrir janela de login GOV.BR e capturar cookies ────────────────────────────
async def iniciar_login_manual(db, user_id: str) -> str:
    """
    Abre um browser headed (visível) e aguarda o login da advogada.
    Quando detectar login bem-sucedido, salva os cookies e fecha o browser.
    Retorna uma mensagem de status.
    """
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            headless=False,
            args=["--no-sandbox", "--disable-setuid-sandbox"],
        )
        context = await browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
        )
        page = await context.new_page()
        await page.goto(GOVBR_URL, wait_until="networkidle")

        logger.info(f"Aguardando login manual do user {user_id}...")

        # Aguarda até 5 minutos pela conclusão do login
        # Detecta login bem-sucedido pela mudança de URL ou presença de elemento pós-login
        try:
            await page.wait_for_url(
                lambda url: "acesso.gov.br" not in url or "token" in url or "authorized" in url,
                timeout=300_000,  # 5 minutos
            )
        except Exception:
            logger.warning("Timeout aguardando login GOV.BR")
            await browser.close()
            return "timeout"

        # Captura cookies da sessão
        cookies = await context.cookies()
        cpf = await _extrair_cpf(page)
        await salvar_sessao(db, user_id, cookies, cpf)
        await browser.close()
        logger.info(f"Login GOV.BR capturado com sucesso para user {user_id}")
        return "success"

async def _extrair_cpf(page: Page) -> str:
    """Tenta extrair o CPF/nome da sessão GOV.BR."""
    try:
        txt = await page.inner_text("body")
        import re
        cpf_match = re.search(r"\d{3}\.\d{3}\.\d{3}-\d{2}", txt)
        return cpf_match.group(0) if cpf_match else ""
    except Exception:
        return ""

# ── Criar contexto Playwright com cookies salvos ──────────────────────────────
async def criar_contexto_autenticado(db, user_id: str, pw) -> BrowserContext | None:
    cookies = await carregar_sessao(db, user_id)
    if not cookies:
        logger.warning(f"Sem sessão GOV.BR ativa para user {user_id}")
        return None
    browser = await pw.chromium.launch(
        headless=True,
        args=["--no-sandbox", "--disable-setuid-sandbox", "--disable-gpu"],
    )
    context = await browser.new_context(
        user_agent=(
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
    )
    await context.add_cookies(cookies)
    return context
