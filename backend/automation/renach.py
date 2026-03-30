"""
renach.py — Coleta dados de CNH/RENACH via GOV.BR
antt_scraper.py — Coleta multas ANTT por CNPJ
indicacao.py — Indicação automática de condutor no GOV.BR
"""
import logging, re
from datetime import datetime, timezone
from playwright.async_api import async_playwright
from automation.govbr_session import criar_contexto_autenticado

logger = logging.getLogger(__name__)

RENACH_URL  = "https://portalservicos.denatran.serpro.gov.br/cnh"
ANTT_URL    = "https://appweb.antt.gov.br/AppMultas/index.zul"
INDICACAO_URL = "https://portalservicos.senatran.serpro.gov.br/#/indicacaoCondutor"

# ── RENACH / CNH ──────────────────────────────────────────────────────────────
async def coletar_cnh_renach(db, user_id: str, cpf: str) -> dict:
    """Coleta situação da CNH e RENACH para um CPF."""
    async with async_playwright() as pw:
        context = await criar_contexto_autenticado(db, user_id, pw)
        if not context:
            return {}
        try:
            page = await context.new_page()
            await page.goto(RENACH_URL, wait_until="networkidle", timeout=30_000)
            await page.wait_for_timeout(2000)

            campo = await page.query_selector("input[id*='cpf'], input[name*='cpf']")
            if campo:
                await campo.fill(cpf.replace(".", "").replace("-", ""))
                btn = await page.query_selector("button[type='submit'], button:has-text('Consultar')")
                if btn:
                    await btn.click()
                    await page.wait_for_load_state("networkidle", timeout=15_000)

            dados = await _extrair_dados_cnh(page)
            dados["cpf"] = cpf
            dados["coletado_em"] = datetime.now(timezone.utc).isoformat()
            logger.info(f"RENACH coletado para CPF {cpf[:3]}***")
            await context.close()
            return dados
        except Exception as e:
            logger.error(f"Erro RENACH CPF {cpf}: {e}")
            await context.close()
            return {}

async def _extrair_dados_cnh(page) -> dict:
    dados = {}
    try:
        body = await page.inner_text("body")
        # Pontuação
        pts = re.search(r"(\d+)\s*ponto", body, re.IGNORECASE)
        if pts:
            dados["pontuacao"] = int(pts.group(1))
        # Validade
        val = re.search(r"validade[:\s]+(\d{2}/\d{2}/\d{4})", body, re.IGNORECASE)
        if val:
            dados["validade"] = val.group(1)
        # Situação
        for situacao in ["regular", "suspensa", "cassada", "bloqueada", "vencida"]:
            if situacao.lower() in body.lower():
                dados["situacao"] = situacao
                break
        # Categoria
        cat = re.search(r"categoria[:\s]+([A-E]{1,2})", body, re.IGNORECASE)
        if cat:
            dados["categoria"] = cat.group(1)
        # Bloqueios RENACH
        dados["bloqueios"] = []
        if "bloqueio" in body.lower() or "renach" in body.lower():
            bloq_matches = re.findall(r"bloqueio[^.\n]{0,80}", body, re.IGNORECASE)
            dados["bloqueios"] = bloq_matches[:5]
    except Exception as e:
        logger.warning(f"Erro extraindo dados CNH: {e}")
    return dados

# ── ANTT ──────────────────────────────────────────────────────────────────────
async def coletar_multas_antt(db, user_id: str, cnpj: str) -> list:
    """Coleta multas ANTT para um CNPJ."""
    async with async_playwright() as pw:
        context = await criar_contexto_autenticado(db, user_id, pw)
        if not context:
            return []
        try:
            page = await context.new_page()
            await page.goto(ANTT_URL, wait_until="networkidle", timeout=30_000)
            await page.wait_for_timeout(3000)

            campo = await page.query_selector("input[id*='cnpj'], input[name*='cnpj']")
            if campo:
                await campo.fill(cnpj.replace(".", "").replace("/", "").replace("-", ""))
                btn = await page.query_selector("button:has-text('Pesquisar'), button:has-text('Consultar'), input[type='submit']")
                if btn:
                    await btn.click()
                    await page.wait_for_load_state("networkidle", timeout=20_000)

            multas = await _extrair_antt(page)
            logger.info(f"ANTT: {len(multas)} multas para CNPJ {cnpj[:5]}***")
            await context.close()
            return multas
        except Exception as e:
            logger.error(f"Erro ANTT CNPJ {cnpj}: {e}")
            await context.close()
            return []

async def _extrair_antt(page) -> list:
    multas = []
    try:
        linhas = await page.query_selector_all("table tbody tr, .resultado-item, .multa-row")
        for linha in linhas:
            cels = await linha.query_selector_all("td, .campo")
            textos = [await c.inner_text() for c in cels]
            if len(textos) >= 3:
                multas.append({
                    "dados_brutos": textos,
                    "origem": "antt",
                    "coletado_em": datetime.now(timezone.utc).isoformat(),
                })
    except Exception as e:
        logger.warning(f"Erro extraindo ANTT: {e}")
    return multas

# ── Indicação automática de condutor ─────────────────────────────────────────
async def indicar_condutor(db, user_id: str, auto_infracao: str, cpf_motorista: str, placa: str) -> dict:
    """
    Acessa o portal GOV.BR e preenche a indicação de condutor automaticamente.
    Retorna o status e URL do comprovante se bem-sucedido.
    """
    async with async_playwright() as pw:
        context = await criar_contexto_autenticado(db, user_id, pw)
        if not context:
            return {"status": "erro", "mensagem": "Sessão GOV.BR não encontrada"}
        try:
            page = await context.new_page()
            await page.goto(INDICACAO_URL, wait_until="networkidle", timeout=30_000)
            await page.wait_for_timeout(2000)

            # Preenche auto de infração
            campo_auto = await page.query_selector("input[id*='auto'], input[name*='auto'], input[placeholder*='uto']")
            if campo_auto:
                await campo_auto.fill(auto_infracao)

            # Preenche placa
            campo_placa = await page.query_selector("input[id*='placa'], input[name*='placa']")
            if campo_placa:
                await campo_placa.fill(placa.replace("-", "").upper())
                await page.wait_for_timeout(1000)

            # Preenche CPF do condutor
            campo_cpf = await page.query_selector("input[id*='cpf'], input[name*='cpf']")
            if campo_cpf:
                await campo_cpf.fill(cpf_motorista.replace(".", "").replace("-", ""))

            # Confirma
            btn_confirmar = await page.query_selector("button:has-text('Confirmar'), button:has-text('Indicar'), button[type='submit']")
            if btn_confirmar:
                await btn_confirmar.click()
                await page.wait_for_load_state("networkidle", timeout=20_000)
                await page.wait_for_timeout(2000)

            # Captura comprovante
            comprovante = await _capturar_comprovante(page)
            await context.close()
            return {
                "status": "sucesso",
                "auto_infracao": auto_infracao,
                "placa": placa,
                "cpf_motorista": f"***{cpf_motorista[-4:]}",
                "comprovante": comprovante,
                "realizado_em": datetime.now(timezone.utc).isoformat(),
            }
        except Exception as e:
            logger.error(f"Erro indicação condutor auto {auto_infracao}: {e}")
            await context.close()
            return {"status": "erro", "mensagem": str(e)}

async def _capturar_comprovante(page) -> str:
    """Tira screenshot do comprovante e retorna como base64."""
    try:
        import base64
        screenshot = await page.screenshot(type="png", full_page=False)
        return "data:image/png;base64," + base64.b64encode(screenshot).decode()
    except Exception:
        return ""
