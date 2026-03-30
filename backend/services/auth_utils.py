"""services/auth_utils.py — FIX: JWT_SECRET_KEY obrigatória, sem fallback inseguro"""
import os
from passlib.context import CryptContext
from datetime import datetime, timedelta, timezone
from jose import jwt

pwd  = CryptContext(schemes=["bcrypt"], deprecated="auto")
ALG  = "HS256"
DAYS = int(os.environ.get("JWT_EXPIRATION_DAYS", 7))

def _secret() -> str:
    secret = os.environ.get("JWT_SECRET_KEY", "")
    if not secret or "troque" in secret or "sempendencia-secret" in secret:
        raise ValueError(
            "JWT_SECRET_KEY não definida ou insegura. "
            "Gere uma chave forte: openssl rand -hex 32"
        )
    return secret

def hash_password(p: str) -> str:  return pwd.hash(p)
def verify_password(p, h) -> bool: return pwd.verify(p, h)

def create_token(user_id: str) -> str:
    exp = datetime.now(timezone.utc) + timedelta(days=DAYS)
    return jwt.encode({"user_id": user_id, "exp": exp}, _secret(), algorithm=ALG)
