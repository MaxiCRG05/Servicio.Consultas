from fastapi import APIRouter, Depends, HTTPException, Query, Path
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime

from src.adapters.outbound.database import get_db
from src.adapters.outbound.repository import TransaccionSQLRepository
from src.application.consulta_service import TransaccionService
from src.domain.transacciones.exceptions import TransaccionNotFoundError
from src.adapters.inbound.api.v1.schemas import TransaccionResponse, TransferenciaResponse

router = APIRouter(prefix="/transacciones", tags=["Transacciones"])

def get_service(db: Session = Depends(get_db)):
    repo = TransaccionSQLRepository(db)
    return TransaccionService(repo)

@router.get("/", response_model=List[TransaccionResponse])
def listar_transacciones(
    pagina: int = Query(1, ge=1),
    limite: int = Query(100, ge=1, le=200),
    service: TransaccionService = Depends(get_service)
):
    transacciones = service.listar(pagina, limite)
    return [
        TransaccionResponse(
            Id=t.id,
            CuentaId=t.cuenta_id,
            Tipo=t.tipo,
            MontoCantidad=t.monto_cantidad,
            MontoMoneda=t.monto_moneda,
            Fecha=t.fecha,
            Concepto=t.concepto
        ) for t in transacciones
    ]

@router.get("/{transaccion_id}", response_model=TransaccionResponse)
def obtener_transaccion(
    transaccion_id: int,
    service: TransaccionService = Depends(get_service)
):
    try:
        t = service.obtener_por_id(transaccion_id)
        return TransaccionResponse(
            Id=t.id,
            CuentaId=t.cuenta_id,
            Tipo=t.tipo,
            MontoCantidad=t.monto_cantidad,
            MontoMoneda=t.monto_moneda,
            Fecha=t.fecha,
            Concepto=t.concepto
        )
    except TransaccionNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.get("/cuenta/{cuenta_id}", response_model=List[TransaccionResponse])
def listar_transacciones_por_cuenta(
    cuenta_id: int,
    pagina: int = Query(1, ge=1),
    limite: int = Query(100, ge=1, le=200),
    service: TransaccionService = Depends(get_service)
):
    transacciones = service.obtener_por_cuenta(cuenta_id, pagina, limite)
    return [
        TransaccionResponse(
            Id=t.id,
            CuentaId=t.cuenta_id,
            Tipo=t.tipo,
            MontoCantidad=t.monto_cantidad,
            MontoMoneda=t.monto_moneda,
            Fecha=t.fecha,
            Concepto=t.concepto
        ) for t in transacciones
    ]

@router.get("/fechas/", response_model=List[TransaccionResponse])
def listar_transacciones_por_fechas(
    desde: datetime,
    hasta: datetime,
    pagina: int = Query(1, ge=1),
    limite: int = Query(100, ge=1, le=200),
    service: TransaccionService = Depends(get_service)
):
    transacciones = service.obtener_por_fechas(desde, hasta, pagina, limite)
    return [
        TransaccionResponse(
            Id=t.id,
            CuentaId=t.cuenta_id,
            Tipo=t.tipo,
            MontoCantidad=t.monto_cantidad,
            MontoMoneda=t.monto_moneda,
            Fecha=t.fecha,
            Concepto=t.concepto
        ) for t in transacciones
    ]

@router.get("/cuenta/{cuenta_id}/tipo/{tipo}", response_model=List[TransaccionResponse])
def transacciones_por_tipo(
    cuenta_id: int,
    tipo: str = Path(..., regex="^(deposito|retiro|transferencia)$"),
    service: TransaccionService = Depends(get_service)
):
    transacciones = service.obtener_por_tipo(cuenta_id, tipo)
    return [
        TransaccionResponse(
            Id=t.id,
            CuentaId=t.cuenta_id,
            Tipo=t.tipo,
            MontoCantidad=t.monto_cantidad,
            MontoMoneda=t.monto_moneda,
            Fecha=t.fecha,
            Concepto=t.concepto
        ) for t in transacciones
    ]

@router.get("/cuenta/{cuenta_id}/buscar/", response_model=List[TransaccionResponse])
def buscar_transacciones_por_concepto(
    cuenta_id: int,
    termino: str = Query(..., min_length=1),
    service: TransaccionService = Depends(get_service)
):
    transacciones = service.buscar_por_concepto(cuenta_id, termino)
    return [
        TransaccionResponse(
            Id=t.id,
            CuentaId=t.cuenta_id,
            Tipo=t.tipo,
            MontoCantidad=t.monto_cantidad,
            MontoMoneda=t.monto_moneda,
            Fecha=t.fecha,
            Concepto=t.concepto
        ) for t in transacciones
    ]

@router.get("/transferencias/cuenta/{cuenta_id}", response_model=List[TransferenciaResponse])
def transferencias_por_cuenta(
    cuenta_id: int,
    como_origen: bool = True,
    service: TransaccionService = Depends(get_service)
):
    transferencias = service.obtener_transferencias(cuenta_id, como_origen)
    return [
        TransferenciaResponse(
            Id=t.id,
            TransaccionOrigenId=t.transaccion_origen_id,
            TransaccionDestinoId=t.transaccion_destino_id
        ) for t in transferencias
    ]

@router.get("/depositos/{deposito_id}", response_model=TransaccionResponse) 
def obtener_deposito(deposito_id: int, service: TransaccionService = Depends(get_service)):
    pass

@router.get("/retiros/{retiro_id}", response_model=TransaccionResponse)  
def obtener_retiro(retiro_id: int, service: TransaccionService = Depends(get_service)):
    pass

@router.get("/transferencias/{transferencia_id}", response_model=TransferenciaResponse)  
def obtener_transferencia(transferencia_id: int, service: TransaccionService = Depends(get_service)):
    pass