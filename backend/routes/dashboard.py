"""routes/dashboard.py"""
from fastapi import APIRouter, Cookie, Header
from datetime import datetime, timezone, date, timedelta
from deps import get_current_user

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])
def _db(): from server import db; return db
async def _auth(st, auth):
    return await get_current_user(st, auth)

def _do(v):
    if isinstance(v, str):
        try: return date.fromisoformat(v[:10])
        except: pass
    return v

@router.get("/stats")
async def stats(session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization)
    db  = _db()
    uid = u["user_id"]
    hoje = date.today()

    empresas   = await db.empresas.count_documents({"user_id": uid, "status": "ativa"})
    veiculos   = await db.veiculos.count_documents({"user_id": uid})
    motoristas = await db.motoristas.count_documents({"user_id": uid, "status": "ativo"})

    multas_pendentes = await db.multas.count_documents({"user_id": uid, "status": "pendente"})
    multas_vencidas  = await db.multas.count_documents({"user_id": uid, "status": "vencida"})
    multas_recurso   = await db.multas.count_documents({"user_id": uid, "status": "recurso"})
    multas_pend_list = await db.multas.find({"user_id": uid, "status": {"$in": ["pendente","vencida"]}}, {"_id":0,"valor":1}).to_list(5000)
    valor_total = sum(m.get("valor", 0) for m in multas_pend_list)

    antt_count = await db.antt.count_documents({"user_id": uid})

    # Multas por mês (12 meses)
    por_mes = []
    for i in range(11, -1, -1):
        d = hoje.replace(day=1) - timedelta(days=i*30)
        y, m = d.year, d.month
        mn = m+1 if m < 12 else 1; yn = y if m < 12 else y+1
        cnt = await db.multas.count_documents({"user_id": uid, "created_at": {
            "$gte": datetime(y, m, 1, tzinfo=timezone.utc),
            "$lt":  datetime(yn, mn, 1, tzinfo=timezone.utc),
        }})
        por_mes.append({"mes": f"{y}-{m:02d}", "total": cnt})

    # Motoristas em risco crítico/alto
    todos_motoristas = await db.motoristas.find({"user_id": uid}, {"_id":0}).to_list(1000)
    risco_alto = sum(1 for m in todos_motoristas
                     if (m.get("cnh") or {}).get("pontuacao", 0) >= 15
                     or (m.get("cnh") or {}).get("suspensao"))

    # CNH vencendo em 30 dias
    cnh_vencendo = 0
    for m in todos_motoristas:
        val = _do((m.get("cnh") or {}).get("validade"))
        if isinstance(val, date) and hoje <= val <= hoje + timedelta(days=30):
            cnh_vencendo += 1

    # Toxicológico vencendo em 30 dias
    toxico_vencendo = 0
    for m in todos_motoristas:
        prox = _do((m.get("toxicologico") or {}).get("proximo_exame"))
        if isinstance(prox, date) and hoje <= prox <= hoje + timedelta(days=30):
            toxico_vencendo += 1

    # Sem condutor indicado
    sem_condutor = await db.multas.count_documents({"user_id": uid, "condutor_indicado": False, "status": "pendente"})

    # Recursos expirando em 5 dias
    recursos_expirando = 0
    recursos = await db.recursos.find({"user_id": uid, "status": {"$in": ["pendente","protocolado"]}}, {"_id":0}).to_list(500)
    for r in recursos:
        prazo = _do(r.get("prazo"))
        if isinstance(prazo, date) and hoje <= prazo <= hoje + timedelta(days=5):
            recursos_expirando += 1

    # Multas recentes
    recentes = await db.multas.find({"user_id": uid}, {"_id":0}).sort("created_at", -1).limit(10).to_list(10)

    # GOV.BR status
    govbr = await db.govbr_sessions.find_one({"user_id": uid}, {"_id":0,"cookies_enc":0}) or {}

    return {
        "entidades": {"empresas": empresas, "veiculos": veiculos, "motoristas": motoristas},
        "multas": {
            "pendentes": multas_pendentes, "vencidas": multas_vencidas,
            "recurso": multas_recurso, "valor_total": valor_total,
        },
        "antt": {"total": antt_count},
        "alertas": {
            "risco_alto": risco_alto, "cnh_vencendo": cnh_vencendo,
            "toxico_vencendo": toxico_vencendo, "sem_condutor": sem_condutor,
            "recursos_expirando": recursos_expirando,
        },
        "multas_por_mes": por_mes,
        "multas_recentes": recentes,
        "govbr": {"ativa": govbr.get("ativa", False), "cpf": govbr.get("cpf_govbr"), "expira_em": govbr.get("expira_em")},
    }

@router.get("/painel-juridico")
async def painel_juridico(session_token=Cookie(default=None), authorization=Header(default=None)):
    u = await _auth(session_token, authorization)
    db  = _db()
    uid = u["user_id"]
    hoje = date.today()

    # Prazos críticos de recursos
    recursos = await db.recursos.find({"user_id": uid, "status": {"$in": ["pendente","protocolado","em_analise"]}}, {"_id":0}).to_list(500)
    prazos_criticos = []
    for r in recursos:
        prazo = _do(r.get("prazo"))
        if isinstance(prazo, date):
            dias = (prazo - hoje).days
            if dias <= 15:
                multa = await db.multas.find_one({"multa_id": r["multa_id"]}, {"_id":0,"placa":1,"auto_infracao":1})
                prazos_criticos.append({**r, "dias_restantes": dias, "multa": multa})

    # Motoristas com risco alto/crítico
    todos = await db.motoristas.find({"user_id": uid}, {"_id":0}).to_list(1000)
    risco_critico = []
    for m in todos:
        pontos = (m.get("cnh") or {}).get("pontuacao", 0) or 0
        suspensao = (m.get("cnh") or {}).get("suspensao", False)
        if pontos >= 15 or suspensao:
            risco_critico.append({
                "motorista_id": m["motorista_id"],
                "nome": m["nome"],
                "pontuacao": pontos,
                "suspensao": suspensao,
                "empresa_id": m.get("empresa_id"),
            })

    # Multas sem condutor
    sem_condutor = await db.multas.find(
        {"user_id": uid, "condutor_indicado": False, "status": "pendente"},
        {"_id":0}
    ).limit(50).to_list(50)

    # CNH vencidas ou vencendo
    cnh_criticas = []
    for m in todos:
        val = _do((m.get("cnh") or {}).get("validade"))
        if isinstance(val, date) and val <= hoje + timedelta(days=60):
            dias = (val - hoje).days
            cnh_criticas.append({"motorista_id": m["motorista_id"], "nome": m["nome"], "validade": str(val), "dias_restantes": dias})

    return {
        "prazos_criticos": sorted(prazos_criticos, key=lambda x: x.get("dias_restantes", 0)),
        "risco_critico": risco_critico,
        "sem_condutor": sem_condutor,
        "cnh_criticas": sorted(cnh_criticas, key=lambda x: x.get("dias_restantes", 0)),
    }
