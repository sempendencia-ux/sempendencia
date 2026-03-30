import os, httpx, logging
logger = logging.getLogger(__name__)

async def _get_config(db, user_id: str) -> dict:
    u = await db.users.find_one({"user_id": user_id}, {"_id": 0})
    return {
        "instance": u.get("zapi_instance") or os.environ.get("ZAPI_INSTANCE", ""),
        "token":    u.get("zapi_token")    or os.environ.get("ZAPI_TOKEN", ""),
        "numero":   u.get("whatsapp")      or os.environ.get("WHATSAPP_NUMERO", ""),
    }

async def enviar_mensagem(db, user_id: str, numero: str, mensagem: str) -> dict:
    cfg = await _get_config(db, user_id)
    if not cfg["instance"] or not cfg["token"]:
        logger.info(f"[MOCK ZAPI] Para {numero}: {mensagem}")
        return {"status": "mock", "mensagem": mensagem}
    url = f"https://api.z-api.io/instances/{cfg['instance']}/token/{cfg['token']}/send-text"
    try:
        async with httpx.AsyncClient(timeout=10) as cli:
            r = await cli.post(url, json={"phone": numero, "message": mensagem})
            r.raise_for_status()
            return {"status": "enviado", "response": r.json()}
    except Exception as e:
        logger.error(f"Z-API erro: {e}")
        return {"status": "erro", "mensagem": str(e)}

# ── Templates de mensagem ─────────────────────────────────────────────────────
async def notif_nova_multa(db, user_id: str, dados: dict):
    msg = (f"🚨 *Nova Multa Detectada*\n"
           f"Placa: *{dados.get('placa','')}*\n"
           f"Auto: {dados.get('auto_infracao','')}\n"
           f"Valor: R$ {dados.get('valor',0):.2f}\n"
           f"Vencimento: {dados.get('vencimento','')}\n"
           f"Infração: {dados.get('descricao','')}")
    cfg = await _get_config(db, user_id)
    return await enviar_mensagem(db, user_id, cfg["numero"], msg)

async def notif_cnh_vencendo(db, user_id: str, dados: dict):
    msg = (f"⚠️ *CNH Vencendo*\n"
           f"Motorista: *{dados.get('nome','')}*\n"
           f"CNH: {dados.get('cnh_numero','')}\n"
           f"Validade: {dados.get('validade','')}\n"
           f"Dias restantes: {dados.get('dias_restantes','')}")
    cfg = await _get_config(db, user_id)
    return await enviar_mensagem(db, user_id, cfg["numero"], msg)

async def notif_toxicologico(db, user_id: str, dados: dict):
    msg = (f"🧪 *Exame Toxicológico Vencendo*\n"
           f"Motorista: *{dados.get('nome','')}*\n"
           f"Próximo exame: {dados.get('proximo_exame','')}\n"
           f"Dias restantes: {dados.get('dias_restantes','')}")
    cfg = await _get_config(db, user_id)
    return await enviar_mensagem(db, user_id, cfg["numero"], msg)

async def notif_recurso_julgado(db, user_id: str, dados: dict):
    emoji = "✅" if dados.get("resultado") == "deferido" else "❌"
    msg = (f"{emoji} *Recurso Julgado*\n"
           f"Auto: {dados.get('auto_infracao','')}\n"
           f"Resultado: *{dados.get('resultado','').upper()}*\n"
           f"Placa: {dados.get('placa','')}")
    cfg = await _get_config(db, user_id)
    return await enviar_mensagem(db, user_id, cfg["numero"], msg)

async def notif_antt(db, user_id: str, dados: dict):
    msg = (f"🚛 *Nova Multa ANTT*\n"
           f"Empresa: *{dados.get('empresa','')}*\n"
           f"Auto: {dados.get('auto_infracao','')}\n"
           f"Valor: R$ {dados.get('valor',0):.2f}\n"
           f"Situação: {dados.get('situacao','')}")
    cfg = await _get_config(db, user_id)
    return await enviar_mensagem(db, user_id, cfg["numero"], msg)

async def notif_condutor_indicado(db, user_id: str, dados: dict):
    msg = (f"✅ *Condutor Indicado*\n"
           f"Placa: {dados.get('placa','')}\n"
           f"Auto: {dados.get('auto_infracao','')}\n"
           f"Motorista: *{dados.get('motorista','')}*\n"
           f"Status: {dados.get('status','Comprovante registrado')}")
    cfg = await _get_config(db, user_id)
    return await enviar_mensagem(db, user_id, cfg["numero"], msg)
