"""server.py — FIX: CORS sem wildcard, índices MongoDB, uploads autenticados"""
from fastapi import FastAPI, Cookie, Header, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
from pathlib import Path
import os, logging

ROOT = Path(__file__).parent
load_dotenv(ROOT / ".env")

mongo_url = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
client    = AsyncIOMotorClient(mongo_url)
db        = client[os.environ.get("DB_NAME", "sempendencia_db")]

app = FastAPI(title="SemPendência", version="2.0.0")

from routes.auth          import router as auth_router
from routes.usuarios      import router as usuarios_router
from routes.empresas      import router as empresas_router
from routes.motoristas    import router as motoristas_router
from routes.veiculos      import router as veiculos_router
from routes.multas        import router as multas_router
from routes.recursos      import router as recursos_router
from routes.antt          import router as antt_router
from routes.cnh           import router as cnh_router
from routes.dashboard     import router as dashboard_router
from routes.govbr         import router as govbr_router
from routes.configuracoes import router as config_router
from routes.notificacoes  import router as notif_router
from routes.assinaturas   import router as assin_router

PREFIX = "/api"
for r in [auth_router, usuarios_router, empresas_router, motoristas_router,
          veiculos_router, multas_router, recursos_router, antt_router,
          cnh_router, dashboard_router, govbr_router, config_router, notif_router,
          assin_router]:
    app.include_router(r, prefix=PREFIX)

# FIX: sem StaticFiles público para uploads — rota autenticada abaixo
@app.get("/api/health")
async def health():
    return {"status": "ok"}

# FIX: uploads servidos com autenticação obrigatória
from deps import get_current_user

@app.get("/api/files/{filepath:path}")
async def serve_file(filepath: str,
                     session_token=Cookie(default=None),
                     authorization=Header(default=None)):
    await get_current_user(session_token, authorization)
    safe = Path(filepath).name  # strip path separators
    file_path = (ROOT / "uploads" / safe).resolve()
    upload_root = (ROOT / "uploads").resolve()
    # FIX: proteção contra path traversal
    if not str(file_path).startswith(str(upload_root)):
        raise HTTPException(403, "Acesso negado")
    if not file_path.exists():
        raise HTTPException(404, "Arquivo não encontrado")
    return FileResponse(str(file_path))

# FIX: CORS sem wildcard
_origins = [o.strip() for o in os.environ.get("CORS_ORIGINS", "").split(",") if o.strip()]
if not _origins:
    logging.warning("⚠ CORS_ORIGINS não definido — bloqueando origens externas")

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup():
    await _create_indexes()

@app.on_event("shutdown")
async def shutdown():
    client.close()

async def _create_indexes():
    """FIX: índices para performance e TTL automático de sessões."""
    from pymongo import ASCENDING
    from pymongo import IndexModel
    try:
        await db.users.create_indexes([
            IndexModel([("email", ASCENDING)], unique=True, name="email_unique"),
            IndexModel([("user_id", ASCENDING)], unique=True, name="user_id_unique"),
        ])
        await db.user_sessions.create_indexes([
            IndexModel([("session_token", ASCENDING)], unique=True, name="token_unique"),
            IndexModel([("expires_at", ASCENDING)], expireAfterSeconds=0, name="ttl"),
            IndexModel([("user_id", ASCENDING)], name="uid_idx"),
        ])
        for col in ["empresas","veiculos","motoristas","multas","recursos",
                    "antt","notificacoes","govbr_sessions","configuracoes"]:
            await db[col].create_index([("user_id", ASCENDING)], name="uid_idx")
        await db.veiculos.create_index([("placa", ASCENDING), ("user_id", ASCENDING)])
        logging.info("✓ Índices MongoDB OK")
    except Exception as e:
        logging.error(f"Erro índices: {e}")

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
