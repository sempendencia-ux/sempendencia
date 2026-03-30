"""
senatran.py + renainf.py — Coleta de multas via GOV.BR (SENATRAN e RENAINF)
"""
import logging, asyncio
from datetime import datetime, timezone
from playwright.async_api import async_playwright
from automation.govbr_session import criar_contexto_autenticado

logger = logging.getLogger(__name__)

SENATRAN_CONSULTA = "https://portalservicos.senatran.serpro.gov.br/#/consultaMultas"
RENAINF_CONSULTA  = "https://www.renainf.serpro.gov.br/renainf/pages/consultaMultas/consultarMultas.jsf"

# ── SENATRAN ──────────────────────────────────────────────────────────────────
async def coletar_multas_senatran(db, user_id: str, placa: str, renavam: str = "") -> list:
    """Coleta multas SENATRAN para uma placa."""
    async with async_playwright() as pw:
        context = await criar_contexto_autenticado(db, user_id, pw)
        if not context:
            return []
        try:
            page = await context.new_page()
            await page.goto(SENATRAN_CONSULTA, wait_until="networkidle", timeout=30_000)
            await page.wait_for_timeout(2000)

            # Preencher placa
            campo_placa = await page.query_selector("input[name*='placa'], input[id*='placa'], input[placeholder*='laca']")
            if campo_placa:
                await campo_placa.fill(placa.replace("-", "").upper())
            if renavam:
                campo_renavam = await page.query_selector("input[name*='renavam'], input[id*='renavam']")
                if campo_renavam:
                    await campo_renavam.fill(renavam)

            # Submeter
            btn = await page.query_selector("button[type='submit'], input[type='submit'], button:has-text('Consultar')")
            if btn:
                await btn.click()
                await page.wait_for_load_state("networkidle", timeout=15_000)

            multas = await _extrair_tabela_multas(page, origem="senatran")
            logger.info(f"SENATRAN: {len(multas)} multas para placa {placa}")
            await context.close()
            return multas
        except Exception as e:
            logger.error(f"Erro SENATRAN placa {placa}: {e}")
            await context.close()
            return []

async def _extrair_tabela_multas(page, origem: str) -> list:
    """Extrai linhas de uma tabela de multas genérica."""
    multas = []
    try:
        linhas = await page.query_selector_all("table tbody tr")
        for linha in linhas:
            cels = await linha.query_selector_all("td")
            textos = [await c.inner_text() for c in cels]
            if len(textos) >= 4:
                multas.append({
                    "origem": origem,
                    "dados_brutos": textos,
                    "coletado_em": datetime.now(timezone.utc).isoformat(),
                })
    except Exception as e:
        logger.warning(f"Erro ao extrair tabela: {e}")
    return multas

# ── RENAINF ───────────────────────────────────────────────────────────────────
async def coletar_multas_renainf(db, user_id: str, placa: str, cpf: str = "") -> list:
    """Coleta multas RENAINF para uma placa."""
    async with async_playwright() as pw:
        context = await criar_contexto_autenticado(db, user_id, pw)
        if not context:
            return []
        try:
            page = await context.new_page()
            await page.goto(RENAINF_CONSULTA, wait_until="networkidle", timeout=30_000)
            await page.wait_for_timeout(2000)

            campo = await page.query_selector("input[id*='placa'], input[name*='placa']")
            if campo:
                await campo.fill(placa.replace("-", "").upper())

            btn = await page.query_selector("input[value*='Consultar'], button:has-text('Consultar')")
            if btn:
                await btn.click()
                await page.wait_for_load_state("networkidle", timeout=15_000)

            multas = await _extrair_tabela_multas(page, origem="renainf")
            logger.info(f"RENAINF: {len(multas)} multas para placa {placa}")
            await context.close()
            return multas
        except Exception as e:
            logger.error(f"Erro RENAINF placa {placa}: {e}")
            await context.close()
            return []

# ── Função combinada: coleta tudo para um veículo ─────────────────────────────
async def coletar_tudo_veiculo(db, user_id: str, placa: str, renavam: str = "", cpf_motorista: str = "") -> dict:
    """Coleta SENATRAN + RENAINF para um veículo e retorna consolidado."""
    senatran, renainf = await asyncio.gather(
        coletar_multas_senatran(db, user_id, placa, renavam),
        coletar_multas_renainf(db, user_id, placa, cpf_motorista),
    )
    return {
        "placa": placa,
        "senatran": senatran,
        "renainf": renainf,
        "total": len(senatran) + len(renainf),
        "coletado_em": datetime.now(timezone.utc).isoformat(),
    }
