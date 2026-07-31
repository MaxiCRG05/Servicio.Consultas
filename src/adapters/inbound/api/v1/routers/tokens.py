from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from typing import List
from src.adapters.outbound.database import get_db
from src.adapters.outbound.repository import TokenSQLRepository, UsuarioSQLRepository
from src.application.consulta_service import TokenService
from src.domain.usuarios.exceptions import UsuarioNotFoundError, TokenInvalidoError, TokenExpiradoError
from src.adapters.inbound.api.v1.schemas import TokenResponse, TokenRevocarRequest

router = APIRouter(prefix="/tokens", tags=["Tokens"])

def get_service(db: Session = Depends(get_db)):
    token_repo = TokenSQLRepository(db)
    usuario_repo = UsuarioSQLRepository(db)
    return TokenService(token_repo, usuario_repo)

@router.get("/usuario/{usuario_id}", response_model=List[TokenResponse])
def listar_tokens_por_usuario(
    usuario_id: int,
    service: TokenService = Depends(get_service)
):
    try:
        tokens = service.obtener_por_usuario(usuario_id)
        return [
            TokenResponse(
                Id=t.id,
                TokenActivo=t.token_activo,
                RefreshToken=t.refresh_token,
                Expiracion=t.expiracion,
                Revocado=t.revocado,
                FechaCreacion=t.fecha_creacion,
                Dispositivo=t.dispositivo,
                UsuarioId=t.usuario_id
            ) for t in tokens
        ]
    except UsuarioNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.post("/revocar", status_code=status.HTTP_200_OK)
def revocar_token(request: TokenRevocarRequest, service: TokenService = Depends(get_service)):
    try:
        service.revocar(request.Token)
        return {"mensaje": "Token revocado exitosamente"}
    except TokenInvalidoError as e:
        raise HTTPException(status_code=404, detail=str(e))