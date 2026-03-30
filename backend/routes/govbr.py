"""routes/govbr.py"""
from fastapi import APIRouter, HTTPException, Cookie, Header, BackgroundTasks
from deps import get_current_user

router = APIRouter(prefix="/govbr", tags=["GOV.BR"])
def _db(): from server import db; return db
async def _auth(st, auth, roles=None):
    u = await get_current_user(st, auth)
    if roles and u["role"] not in roles: raise HTTPException(403, "Acesso negado")
    return u

@router.get("/status")
async def status_sessao(session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization)
    from automation.govbr_session import status_sessao as _status
    return await _status(_db(), u["user_id"])

@router.post("/iniciar-login")
async def iniciar_login(background_tasks: BackgroundTasks,
                        session_token=Cookie(default=None), authorization=Header(default=None)):
    """
    Inicia o processo de login manual no GOV.BR.
    Abre o browser headed, aguarda o login da advogada e captura os cookies.
    O processo roda em background — o frontend deve fazer polling em /govbr/status.
    """
    u = await _auth(session_token, authorization, ["admin","operador"])
    db = _db()

    async def _tarefa():
        from automation.govbr_session import iniciar_login_manual
        resultado = await iniciar_login_manual(db, u["user_id"])
        import logging
        logging.getLogger(__name__).info(f"Login GOV.BR resultado: {resultado}")

    background_tasks.add_task(_tarefa)
    return {"message": "Janela de login GOV.BR sendo aberta. Faça login e aguarde a confirmação.", "status": "aguardando"}

@router.post("/invalidar")
async def invalidar(session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization, ["admin"])
    from automation.govbr_session import invalidar_sessao
    await invalidar_sessao(_db(), u["user_id"])
    return {"message": "Sessão GOV.BR invalidada"}

@router.post("/coletar-veiculo/{veiculo_id}")
async def coletar_veiculo(veiculo_id: str, background_tasks: BackgroundTasks,
                          session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization, ["admin","operador"])
    db = _db()
    veiculo = await db.veiculos.find_one({"veiculo_id": veiculo_id, "user_id": u["user_id"]}, {"_id":0})
    if not veiculo: raise HTTPException(404, "Veículo não encontrado")

    async def _coletar():
        from automation.senatran import coletar_tudo_veiculo
        resultado = await coletar_tudo_veiculo(db, u["user_id"], veiculo["placa"], veiculo.get("renavam",""))
        import logging
        logging.getLogger(__name__).info(f"Coleta veículo {veiculo['placa']}: {resultado['total']} multas")

    background_tasks.add_task(_coletar)
    return {"message": f"Coleta iniciada para placa {veiculo['placa']}", "placa": veiculo["placa"]}

@router.post("/coletar-motorista/{motorista_id}")
async def coletar_motorista(motorista_id: str, background_tasks: BackgroundTasks,
                             session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization, ["admin","operador"])
    db = _db()
    motorista = await db.motoristas.find_one({"motorista_id": motorista_id, "user_id": u["user_id"]}, {"_id":0})
    if not motorista: raise HTTPException(404, "Motorista não encontrado")

    async def _coletar():
        from automation.renach import coletar_cnh_renach
        dados = await coletar_cnh_renach(db, u["user_id"], motorista["cpf"])
        if dados:
            cnh = motorista.get("cnh") or {}
            cnh.update({k: v for k, v in dados.items() if k not in ("cpf","coletado_em")})
            from datetime import datetime, timezone
            cnh["ultima_atualizacao"] = datetime.now(timezone.utc).isoformat()
            await db.motoristas.update_one({"motorista_id": motorista_id}, {"$set": {"cnh": cnh}})

    background_tasks.add_task(_coletar)
    return {"message": f"Coleta CNH/RENACH iniciada para {motorista['nome']}"}

@router.post("/coletar-antt/{empresa_id}")
async def coletar_antt(empresa_id: str, background_tasks: BackgroundTasks,
                       session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization, ["admin","operador"])
    db = _db()
    empresa = await db.empresas.find_one({"empresa_id": empresa_id, "user_id": u["user_id"]}, {"_id":0})
    if not empresa: raise HTTPException(404, "Empresa não encontrada")

    async def _coletar():
        from automation.renach import coletar_multas_antt
        multas = await coletar_multas_antt(db, u["user_id"], empresa["cnpj"])
        import logging
        logging.getLogger(__name__).info(f"ANTT empresa {empresa['razao_social']}: {len(multas)} multas")

    background_tasks.add_task(_coletar)
    return {"message": f"Coleta ANTT iniciada para {empresa['razao_social']}"}

@router.post("/indicar-condutor/{multa_id}")
async def indicar_condutor(multa_id: str, background_tasks: BackgroundTasks,
                           session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization, ["admin","operador"])
    db = _db()
    multa = await db.multas.find_one({"multa_id": multa_id, "user_id": u["user_id"]}, {"_id":0})
    if not multa: raise HTTPException(404, "Multa não encontrada")
    if not multa.get("motorista_id"): raise HTTPException(400, "Multa sem motorista vinculado")
    motorista = await db.motoristas.find_one({"motorista_id": multa["motorista_id"]}, {"_id":0})
    if not motorista: raise HTTPException(404, "Motorista não encontrado")

    async def _indicar():
        from automation.renach import indicar_condutor as _ind
        resultado = await _ind(db, u["user_id"], multa["auto_infracao"], motorista["cpf"], multa["placa"])
        if resultado.get("status") == "sucesso":
            from datetime import datetime, timezone
            await db.multas.update_one({"multa_id": multa_id}, {"$set": {
                "condutor_indicado": True,
                "comprovante_indicacao": resultado.get("comprovante"),
                "updated_at": datetime.now(timezone.utc),
            }})

    background_tasks.add_task(_indicar)
    return {"message": "Indicação de condutor iniciada", "auto_infracao": multa["auto_infracao"]}


# ── Rota extra: importar cookies capturados pelo script local ─────────────────
from fastapi import Body
from datetime import timezone

@router.post("/importar-cookies")
async def importar_cookies(
    dados: dict = Body(...),
    session_token=Cookie(default=None),
    authorization=Header(default=None)
):
    """
    Recebe cookies capturados pelo script govbr_local.py rodando no computador
    e os salva no banco de dados, ativando a sessão GOV.BR.
    """
    u = await _auth(session_token, authorization, ["admin", "operador"])
    db = _db()

    cookies  = dados.get("cookies", [])
    cpf      = dados.get("cpf_govbr", "")
    cap_em   = dados.get("capturado_em", "")

    if not cookies:
        raise HTTPException(400, "Nenhum cookie enviado")

    from automation.govbr_session import salvar_sessao
    await salvar_sessao(db, u["user_id"], cookies, cpf)

    import logging
    logging.getLogger(__name__).info(
        f"Cookies GOV.BR importados para user {u['user_id']} — CPF: {cpf or 'não identificado'}"
    )

    return {
        "status": "sucesso",
        "mensagem": "Sessão GOV.BR ativada com sucesso!",
        "cpf_govbr": cpf,
        "cookies_count": len(cookies),
        "capturado_em": cap_em,
    }


# ── Detectar sessão ativa do GOV.BR após login manual ─────────────────────────
@router.post("/detectar-sessao")
async def detectar_sessao(
    session_token=Cookie(default=None),
    authorization=Header(default=None)
):
    """
    Chamada quando o usuário clica 'Já fiz login no GOV.BR'.
    Usa Playwright headless para verificar se há uma sessão GOV.BR ativa
    acessível via cookies do sistema ou verifica se o login foi detectado
    pelo processo iniciado anteriormente.
    """
    u = await _auth(session_token, authorization, ["admin", "operador"])
    db = _db()

    # Verifica se já existe sessão ativa (capturada pelo processo anterior)
    from automation.govbr_session import status_sessao
    st = await status_sessao(db, u["user_id"])

    if st.get("ativa"):
        return {"detectado": True, "sessao": st}

    # Tenta capturar via Playwright headless (acessa GOV.BR e verifica)
    try:
        from playwright.async_api import async_playwright
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(headless=True)
            context = await browser.new_page()
            # Acessa uma página protegida do GOV.BR para ver se há sessão
            page = await browser.new_page()
            await page.goto("https://sso.acesso.gov.br/authorize", timeout=10_000)
            url = page.url
            await browser.close()

            # Se não redirecionou para login, há sessão ativa
            if "login" not in url and "acesso.gov.br" not in url:
                return {"detectado": True, "sessao": st}
    except Exception as e:
        import logging
        logging.getLogger(__name__).warning(f"Playwright check falhou: {e}")

    return {"detectado": False, "sessao": st}
