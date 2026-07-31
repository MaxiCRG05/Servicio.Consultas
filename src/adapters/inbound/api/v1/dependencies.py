from fastapi import HTTPException, Request, Depends
from src.core.config import settings

def require_internal_api_key(request: Request):
    api_key = request.headers.get("X-Internal-Key")
    if not api_key or api_key != settings.INTERNAL_API_KEY:
        raise HTTPException(status_code=401, detail="API Key inválida o faltante")