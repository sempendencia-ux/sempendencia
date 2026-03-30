"""
Script para criar o primeiro usuário admin.
Use uma vez após o deploy — o registro público cria apenas "consultor".
  python scripts/criar_admin.py --email admin@seusite.com --nome "Dra. Nome" --senha suasenha
"""
import asyncio, sys, os, uuid
from pathlib import Path
from datetime import datetime, timezone

sys.path.insert(0, str(Path(__file__).parent.parent))
from dotenv import load_dotenv
load_dotenv(Path(__file__).parent.parent / ".env")

async def main():
    from motor.motor_asyncio import AsyncIOMotorClient
    from services.auth_utils import hash_password
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--email", required=True)
    ap.add_argument("--nome",  required=True)
    ap.add_argument("--senha", required=True)
    args = ap.parse_args()

    client = AsyncIOMotorClient(os.environ["MONGO_URL"])
    db = client[os.environ.get("DB_NAME", "sempendencia_db")]

    if await db.users.find_one({"email": args.email}):
        print(f"✗ {args.email} já existe"); client.close(); return

    uid = f"user_{uuid.uuid4().hex[:12]}"
    await db.users.insert_one({
        "user_id": uid, "email": args.email, "nome": args.nome,
        "role": "admin",
        "password_hash": hash_password(args.senha),
        "ativo": True, "created_at": datetime.now(timezone.utc)
    })
    print(f"✓ Admin criado: {args.email}")
    client.close()

asyncio.run(main())
