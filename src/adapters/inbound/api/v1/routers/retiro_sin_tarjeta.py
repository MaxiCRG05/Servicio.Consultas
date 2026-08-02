from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from decimal import Decimal
from typing import Optional

from src.adapters.outbound.database import get_db
from src.adapters.outbound.auth_client import AuthClient
from src.adapters.outbound.repository import (
    RetiroSinTarjetaSQLRepository,
    UsuarioSQLRepository,
    CuentaSQLRepository,
    TransaccionSQLRepository,
    RetiroSQLRepository
)
from src.application.consulta_service import RetiroSinTarjetaService
from src.domain.usuarios.exceptions import UsuarioNotFoundError
from src.domain.cuentas.exceptions import CuentaNotFoundError

router = APIRouter(prefix="/retiro-sin-tarjeta", tags=["Retiro sin tarjeta"])

class SolicitarRetiroRequest(BaseModel):
    monto: Decimal
    moneda: str = "MXN"
    cuentaId: int

@router.post("/solicitar/{usuario_id}")
def solicitar_retiro(usuario_id: int, request: SolicitarRetiroRequest, db: Session = Depends(get_db)):
    auth_client = AuthClient()
    solicitud_repo = RetiroSinTarjetaSQLRepository(db, auth_client)
    usuario_repo = UsuarioSQLRepository(db, auth_client)
    cuenta_repo = CuentaSQLRepository(db)
    trans_repo = TransaccionSQLRepository(db)
    retiro_repo = RetiroSQLRepository(db)

    service = RetiroSinTarjetaService(solicitud_repo, usuario_repo, cuenta_repo, trans_repo, retiro_repo)

    try:
        codigo, solicitud_id = service.generar_solicitud(
            usuario_id=usuario_id,
            cuenta_id=request.cuentaId,
            monto=request.monto,
            moneda=request.moneda
        )
        return {
            "exito": True,
            "codigo": codigo,
            "solicitudId": solicitud_id,
            "mensaje": "Código generado, válido por 15 minutos"
        }
    except (UsuarioNotFoundError, CuentaNotFoundError, ValueError) as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/validar/{codigo}")
def validar_codigo(codigo: str, db: Session = Depends(get_db)):
    auth_client = AuthClient()
    solicitud_repo = RetiroSinTarjetaSQLRepository(db, auth_client)
    usuario_repo = UsuarioSQLRepository(db, auth_client)
    cuenta_repo = CuentaSQLRepository(db)
    trans_repo = TransaccionSQLRepository(db)
    retiro_repo = RetiroSQLRepository(db)

    service = RetiroSinTarjetaService(solicitud_repo, usuario_repo, cuenta_repo, trans_repo, retiro_repo)

    data = service.validar_codigo(codigo)
    if not data:
        raise HTTPException(status_code=404, detail="Código inválido o expirado")
    return data

@router.post("/ejecutar/{solicitud_id}")
def ejecutar_retiro(solicitud_id: int, db: Session = Depends(get_db)):
    auth_client = AuthClient()
    solicitud_repo = RetiroSinTarjetaSQLRepository(db, auth_client)
    usuario_repo = UsuarioSQLRepository(db, auth_client)
    cuenta_repo = CuentaSQLRepository(db)
    trans_repo = TransaccionSQLRepository(db)
    retiro_repo = RetiroSQLRepository(db)

    service = RetiroSinTarjetaService(solicitud_repo, usuario_repo, cuenta_repo, trans_repo, retiro_repo)

    try:
        transaccion = service.ejecutar_retiro(solicitud_id)
        return {
            "exito": True,
            "mensaje": "Retiro sin tarjeta realizado exitosamente",
            "transaccionId": transaccion.id
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))