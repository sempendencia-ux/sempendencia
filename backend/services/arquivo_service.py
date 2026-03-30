import os, uuid
from pathlib import Path
from fastapi import UploadFile, HTTPException

UPLOAD_DIR = Path(os.environ.get("UPLOAD_DIR", "./uploads"))
MAX_MB     = int(os.environ.get("MAX_UPLOAD_MB", 20))
ALLOWED_MIME = {"application/pdf", "image/jpeg", "image/png", "image/webp"}
ALLOWED_EXT  = {".pdf", ".jpg", ".jpeg", ".png", ".webp"}  # FIX: whitelist de extensões
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

async def salvar_arquivo(file: UploadFile, subpasta: str = "") -> dict:
    if file.content_type not in ALLOWED_MIME:
        raise HTTPException(400, f"Tipo não permitido: {file.content_type}")
    # FIX: validar extensão independente do content-type
    ext = Path(file.filename or "file").suffix.lower()
    if ext not in ALLOWED_EXT:
        raise HTTPException(400, f"Extensão não permitida: {ext}")
    content = await file.read()
    if len(content) > MAX_MB * 1024 * 1024:
        raise HTTPException(400, f"Arquivo muito grande (máx {MAX_MB}MB)")
    # FIX: subpasta não pode conter path traversal
    safe_sub = Path(subpasta).name if subpasta else ""
    dest = UPLOAD_DIR / safe_sub if safe_sub else UPLOAD_DIR
    dest.mkdir(parents=True, exist_ok=True)
    nome = f"{uuid.uuid4().hex}{ext}"
    (dest / nome).write_bytes(content)
    url = f"/api/files/{safe_sub}/{nome}" if safe_sub else f"/api/files/{nome}"
    return {"filename": nome, "url": url, "size": len(content), "mimetype": file.content_type}

def deletar_arquivo(filename: str, subpasta: str = "") -> bool:
    safe = Path(filename).name
    safe_sub = Path(subpasta).name if subpasta else ""
    p = UPLOAD_DIR / safe_sub / safe if safe_sub else UPLOAD_DIR / safe
    if p.exists():
        p.unlink()
        return True
    return False
