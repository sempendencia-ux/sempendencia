"""
scheduler/jobs.py — Define e executa todos os jobs agendados do SemPendência.
Roda como processo separado no Fly.io via: python -m scheduler.runner
"""
import asyncio, logging, os
from datetime import datetime, timezone, timedelta
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path(__file__).parent.parent / ".env")
logger = logging.getLogger(__name__)

async def get_db():
    client = AsyncIOMotorClient(os.environ.get("MONGO_URL", "mongodb://localhost:27017"))
    return client[os.environ.get("DB_NAME", "sempendencia_db")]

# ── Job: verificar multas novas para todos os veículos ────────────────────────
async def job_verificar_multas(db):
    logger.info("▶ Job: verificar multas")
    from automation.senatran import coletar_tudo_veiculo
    from services.zapi_service import notif_nova_multa

    usuarios = await db.users.find({"ativo": True}, {"_id": 0}).to_list(100)
    for user in usuarios:
        uid = user["user_id"]
        cfg = await db.configuracoes.find_one({"user_id": uid}, {"_id": 0}) or {}
        if not cfg.get("automacao_ativa", True):
            continue
        veiculos = await db.veiculos.find({"user_id": uid}, {"_id": 0}).to_list(500)
        for v in veiculos:
            resultado = await coletar_tudo_veiculo(db, uid, v["placa"], v.get("renavam", ""))
            for m in resultado.get("senatran", []) + resultado.get("renainf", []):
                dados = m.get("dados_brutos", [])
                auto  = dados[0] if dados else ""
                if auto and not await db.multas.find_one({"auto_infracao": auto, "user_id": uid}):
                    logger.info(f"Nova multa detectada: {auto} placa {v['placa']}")
                    if cfg.get("notificacoes_ativas", True):
                        await notif_nova_multa(db, uid, {"placa": v["placa"], "auto_infracao": auto, "valor": 0, "descricao": str(dados), "vencimento": ""})
    logger.info("✓ Job multas concluído")

# ── Job: verificar CNH vencendo ───────────────────────────────────────────────
async def job_verificar_cnh(db):
    logger.info("▶ Job: verificar CNH")
    from services.zapi_service import notif_cnh_vencendo
    hoje = datetime.now(timezone.utc).date()
    motoristas = await db.motoristas.find({}, {"_id": 0}).to_list(1000)
    for m in motoristas:
        cnh = m.get("cnh") or {}
        validade_str = cnh.get("validade")
        if not validade_str:
            continue
        try:
            if isinstance(validade_str, str):
                validade = datetime.strptime(validade_str[:10], "%Y-%m-%d").date()
            else:
                validade = validade_str
            dias = (validade - hoje).days
            if 0 < dias <= 30:
                logger.info(f"CNH vencendo em {dias}d — {m['nome']}")
                await notif_cnh_vencendo(db, m.get("user_id", ""), {
                    "nome": m["nome"],
                    "cnh_numero": cnh.get("numero", ""),
                    "validade": str(validade),
                    "dias_restantes": dias,
                })
        except Exception as e:
            logger.warning(f"Erro verificando CNH {m.get('nome')}: {e}")
    logger.info("✓ Job CNH concluído")

# ── Job: verificar toxicológico vencendo ──────────────────────────────────────
async def job_verificar_toxicologico(db):
    logger.info("▶ Job: verificar toxicológico")
    from services.zapi_service import notif_toxicologico
    hoje = datetime.now(timezone.utc).date()
    motoristas = await db.motoristas.find({}, {"_id": 0}).to_list(1000)
    for m in motoristas:
        tox = m.get("toxicologico") or {}
        proximo_str = tox.get("proximo_exame")
        if not proximo_str:
            continue
        try:
            if isinstance(proximo_str, str):
                proximo = datetime.strptime(proximo_str[:10], "%Y-%m-%d").date()
            else:
                proximo = proximo_str
            dias = (proximo - hoje).days
            if 0 < dias <= 30:
                await notif_toxicologico(db, m.get("user_id", ""), {
                    "nome": m["nome"],
                    "proximo_exame": str(proximo),
                    "dias_restantes": dias,
                })
        except Exception as e:
            logger.warning(f"Erro toxicológico {m.get('nome')}: {e}")
    logger.info("✓ Job toxicológico concluído")

# ── Job: indicação automática de condutor ─────────────────────────────────────
async def job_indicacao_automatica(db):
    logger.info("▶ Job: indicação automática de condutores")
    from automation.renach import indicar_condutor
    from services.zapi_service import notif_condutor_indicado

    multas_pendentes = await db.multas.find(
        {"condutor_indicado": False, "motorista_id": {"$exists": True, "$ne": None}},
        {"_id": 0}
    ).to_list(100)

    for multa in multas_pendentes:
        uid = multa.get("user_id", "")
        cfg = await db.configuracoes.find_one({"user_id": uid}, {"_id": 0}) or {}
        if not cfg.get("indicacao_automatica", True):
            continue
        motorista = await db.motoristas.find_one({"motorista_id": multa["motorista_id"]}, {"_id": 0})
        if not motorista:
            continue
        cpf = motorista.get("cpf", "")
        if not cpf:
            continue
        resultado = await indicar_condutor(db, uid, multa["auto_infracao"], cpf, multa["placa"])
        if resultado.get("status") == "sucesso":
            await db.multas.update_one(
                {"auto_infracao": multa["auto_infracao"], "user_id": uid},
                {"$set": {"condutor_indicado": True, "comprovante_indicacao": resultado.get("comprovante")}}
            )
            await notif_condutor_indicado(db, uid, {
                "placa": multa["placa"],
                "auto_infracao": multa["auto_infracao"],
                "motorista": motorista.get("nome", ""),
                "status": "Comprovante registrado",
            })
            logger.info(f"Condutor indicado: {multa['auto_infracao']}")
    logger.info("✓ Job indicação concluído")

# ── Job: verificar ANTT ───────────────────────────────────────────────────────
async def job_verificar_antt(db):
    logger.info("▶ Job: verificar ANTT")
    from automation.renach import coletar_multas_antt
    from services.zapi_service import notif_antt

    empresas = await db.empresas.find({}, {"_id": 0}).to_list(200)
    for empresa in empresas:
        uid  = empresa.get("user_id", "")
        cnpj = empresa.get("cnpj", "")
        if not cnpj:
            continue
        multas = await coletar_multas_antt(db, uid, cnpj)
        for m in multas:
            dados = m.get("dados_brutos", [])
            auto  = dados[0] if dados else ""
            if auto and not await db.antt.find_one({"auto_infracao": auto, "empresa_id": empresa["empresa_id"]}):
                await notif_antt(db, uid, {
                    "empresa": empresa["razao_social"],
                    "auto_infracao": auto,
                    "valor": 0,
                    "situacao": "Nova",
                })
    logger.info("✓ Job ANTT concluído")

# ── Loop principal do scheduler ───────────────────────────────────────────────
async def run_scheduler():
    db = await get_db()
    logger.info("🚀 SemPendência Scheduler iniciado")
    INTERVALO_PADRAO = 60  # segundos entre cada ciclo de verificação

    # Controle de quando cada job rodou pela última vez
    ultimo = {
        "multas": datetime.min.replace(tzinfo=timezone.utc),
        "cnh":    datetime.min.replace(tzinfo=timezone.utc),
        "toxico": datetime.min.replace(tzinfo=timezone.utc),
        "antt":   datetime.min.replace(tzinfo=timezone.utc),
        "indica": datetime.min.replace(tzinfo=timezone.utc),
    }

    while True:
        agora = datetime.now(timezone.utc)
        # Pega configurações globais (usa a do primeiro user admin se existir)
        cfg_global = await db.configuracoes.find_one({}, {"_id": 0}) or {}
        int_multas  = timedelta(hours=cfg_global.get("intervalo_multas_horas", 6))
        int_cnh     = timedelta(hours=cfg_global.get("intervalo_cnh_horas", 24))
        int_toxico  = timedelta(hours=cfg_global.get("intervalo_toxicologico_horas", 24))
        int_antt    = timedelta(hours=cfg_global.get("intervalo_antt_horas", 12))
        int_indica  = timedelta(hours=1)

        try:
            if agora - ultimo["multas"] >= int_multas:
                await job_verificar_multas(db)
                ultimo["multas"] = agora
            if agora - ultimo["cnh"] >= int_cnh:
                await job_verificar_cnh(db)
                ultimo["cnh"] = agora
            if agora - ultimo["toxico"] >= int_toxico:
                await job_verificar_toxicologico(db)
                ultimo["toxico"] = agora
            if agora - ultimo["antt"] >= int_antt:
                await job_verificar_antt(db)
                ultimo["antt"] = agora
            if agora - ultimo["indica"] >= int_indica:
                await job_indicacao_automatica(db)
                ultimo["indica"] = agora
        except Exception as e:
            logger.error(f"Erro no scheduler: {e}")

        await asyncio.sleep(INTERVALO_PADRAO)
