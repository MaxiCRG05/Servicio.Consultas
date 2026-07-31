from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from decimal import Decimal

from src.adapters.outbound.database import get_db
from src.adapters.outbound.repository import (
    CuentaSQLRepository, TransaccionSQLRepository,
    DepositoSQLRepository, RetiroSQLRepository, TransferenciaSQLRepository
)
from src.application.consulta_service import CuentaService
from src.domain.cuentas.exceptions import CuentaNotFoundError
from src.domain.common.enums import EstadoCuenta
from src.adapters.inbound.api.v1.schemas import (
    CuentaCreate, CuentaUpdate, CuentaResponse,
    DepositoCreate, RetiroCreate, TransferenciaCreate,
    TransaccionResponse, TransferenciaResponse,
    SaldoResponse, ResumenCuentaResponse
)

router = APIRouter(prefix="/cuentas", tags=["Cuentas"])

def get_service(db: Session = Depends(get_db)):
    cuenta_repo = CuentaSQLRepository(db)
    transaccion_repo = TransaccionSQLRepository(db)
    deposito_repo = DepositoSQLRepository(db)
    retiro_repo = RetiroSQLRepository(db)
    transferencia_repo = TransferenciaSQLRepository(db)
    return CuentaService(cuenta_repo, transaccion_repo, deposito_repo, retiro_repo, transferencia_repo)

@router.get("/", response_model=List[CuentaResponse])
def listar_cuentas(
    pagina: int = Query(1, ge=1),
    limite: int = Query(100, ge=1, le=200),
    service: CuentaService = Depends(get_service)
):
    cuentas = service.listar(pagina, limite)
    return [
        CuentaResponse(
            Id=c.id,
            CLABE=c.clabe,
            SaldoCantidad=c.saldo_cantidad,
            SaldoMoneda=c.saldo_moneda,
            Estado=c.estado,
            UsuarioId=c.usuario_id,
            FechaCreacion=c.fecha_creacion,
            FechaActualizacion=c.fecha_actualizacion
        ) for c in cuentas
    ]

@router.get("/{cuenta_id}", response_model=CuentaResponse)
def obtener_cuenta(
    cuenta_id: int,
    service: CuentaService = Depends(get_service)
):
    try:
        c = service.obtener_por_id(cuenta_id)
        return CuentaResponse(
            Id=c.id,
            CLABE=c.clabe,
            SaldoCantidad=c.saldo_cantidad,
            SaldoMoneda=c.saldo_moneda,
            Estado=c.estado,
            UsuarioId=c.usuario_id,
            FechaCreacion=c.fecha_creacion,
            FechaActualizacion=c.fecha_actualizacion
        )
    except CuentaNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.get("/usuario/{usuario_id}", response_model=List[CuentaResponse])
def listar_cuentas_por_usuario(
    usuario_id: int,
    service: CuentaService = Depends(get_service)
):
    cuentas = service.obtener_por_usuario(usuario_id)
    return [
        CuentaResponse(
            Id=c.id,
            CLABE=c.clabe,
            SaldoCantidad=c.saldo_cantidad,
            SaldoMoneda=c.saldo_moneda,
            Estado=c.estado,
            UsuarioId=c.usuario_id,
            FechaCreacion=c.fecha_creacion,
            FechaActualizacion=c.fecha_actualizacion
        ) for c in cuentas
    ]

@router.get("/clabe/{clabe}", response_model=CuentaResponse)
def obtener_cuenta_por_clabe(
    clabe: str,
    service: CuentaService = Depends(get_service)
):
    try:
        c = service.obtener_por_clabe(clabe)
        return CuentaResponse(
            Id=c.id,
            CLABE=c.clabe,
            SaldoCantidad=c.saldo_cantidad,
            SaldoMoneda=c.saldo_moneda,
            Estado=c.estado,
            UsuarioId=c.usuario_id,
            FechaCreacion=c.fecha_creacion,
            FechaActualizacion=c.fecha_actualizacion
        )
    except CuentaNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.post("/", response_model=CuentaResponse, status_code=status.HTTP_201_CREATED)
def crear_cuenta(
    data: CuentaCreate,
    service: CuentaService = Depends(get_service)
):
    cuenta_data = {
        "clabe": data.CLABE,
        "saldo_cantidad": data.SaldoCantidad,
        "saldo_moneda": data.SaldoMoneda,
        "usuario_id": data.UsuarioId
    }
    c = service.crear(cuenta_data)
    return CuentaResponse(
        Id=c.id,
        CLABE=c.clabe,
        SaldoCantidad=c.saldo_cantidad,
        SaldoMoneda=c.saldo_moneda,
        Estado=c.estado,
        UsuarioId=c.usuario_id,
        FechaCreacion=c.fecha_creacion,
        FechaActualizacion=c.fecha_actualizacion
    )

@router.put("/{cuenta_id}", response_model=CuentaResponse)
def actualizar_cuenta(
    cuenta_id: int,
    data: CuentaUpdate,
    service: CuentaService = Depends(get_service)
):
    update_data = {}
    if data.CLABE is not None:
        update_data["clabe"] = data.CLABE
    if data.SaldoCantidad is not None:
        update_data["saldo_cantidad"] = data.SaldoCantidad
    if data.SaldoMoneda is not None:
        update_data["saldo_moneda"] = data.SaldoMoneda
    if data.Estado is not None:
        update_data["estado"] = data.Estado

    try:
        c = service.actualizar(cuenta_id, update_data)
        return CuentaResponse(
            Id=c.id,
            CLABE=c.clabe,
            SaldoCantidad=c.saldo_cantidad,
            SaldoMoneda=c.saldo_moneda,
            Estado=c.estado,
            UsuarioId=c.usuario_id,
            FechaCreacion=c.fecha_creacion,
            FechaActualizacion=c.fecha_actualizacion
        )
    except CuentaNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.delete("/{cuenta_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_cuenta(
    cuenta_id: int,
    service: CuentaService = Depends(get_service)
):
    if not service.eliminar(cuenta_id):
        raise HTTPException(status_code=404, detail="Cuenta no encontrada")

@router.get("/{cuenta_id}/saldo", response_model=SaldoResponse)
def obtener_saldo(
    cuenta_id: int,
    service: CuentaService = Depends(get_service)
):
    try:
        saldo = service.obtener_saldo(cuenta_id)
        cuenta = service.obtener_por_id(cuenta_id)
        return SaldoResponse(
            CuentaId=cuenta_id,
            Saldo=saldo,
            Moneda=cuenta.saldo_moneda
        )
    except CuentaNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.post("/deposito", response_model=TransaccionResponse, status_code=status.HTTP_201_CREATED)
def crear_deposito(
    data: DepositoCreate,
    service: CuentaService = Depends(get_service)
):
    try:
        transaccion = service.crear_deposito(
            cuenta_id=data.cuenta_id,
            monto=data.monto,
            metodo=data.metodo,
            referencia=data.referencia,
            moneda=data.moneda
        )
        return TransaccionResponse(
            Id=transaccion.id,
            CuentaId=transaccion.cuenta_id,
            Tipo=transaccion.tipo,
            MontoCantidad=transaccion.monto_cantidad,
            MontoMoneda=transaccion.monto_moneda,
            Fecha=transaccion.fecha,
            Concepto=transaccion.concepto
        )
    except CuentaNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.post("/retiro", response_model=TransaccionResponse, status_code=status.HTTP_201_CREATED)
def crear_retiro(
    data: RetiroCreate,
    service: CuentaService = Depends(get_service)
):
    try:
        transaccion = service.crear_retiro(
            cuenta_id=data.cuenta_id,
            monto=data.monto,
            tipo=data.tipo,
            moneda=data.moneda
        )
        return TransaccionResponse(
            Id=transaccion.id,
            CuentaId=transaccion.cuenta_id,
            Tipo=transaccion.tipo,
            MontoCantidad=transaccion.monto_cantidad,
            MontoMoneda=transaccion.monto_moneda,
            Fecha=transaccion.fecha,
            Concepto=transaccion.concepto
        )
    except (CuentaNotFoundError, ValueError) as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/transferencia", response_model=TransferenciaResponse, status_code=status.HTTP_201_CREATED)
def crear_transferencia(
    data: TransferenciaCreate,
    service: CuentaService = Depends(get_service)
):
    try:
        transferencia = service.crear_transferencia(
            cuenta_origen_id=data.cuenta_origen_id,
            cuenta_destino_id=data.cuenta_destino_id,
            monto=data.monto,
            concepto=data.concepto,
            moneda=data.moneda
        )
        return TransferenciaResponse(
            Id=transferencia.id,
            TransaccionOrigenId=transferencia.transaccion_origen_id,
            TransaccionDestinoId=transferencia.transaccion_destino_id
        )
    except (CuentaNotFoundError, ValueError) as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/saldo/filtro/", response_model=List[CuentaResponse])
def filtrar_cuentas_por_saldo(
    min_saldo: Optional[Decimal] = None,
    max_saldo: Optional[Decimal] = None,
    service: CuentaService = Depends(get_service)
):
    cuentas = service.filtrar_por_saldo(min_saldo, max_saldo)
    return [
        CuentaResponse(
            Id=c.id,
            CLABE=c.clabe,
            SaldoCantidad=c.saldo_cantidad,
            SaldoMoneda=c.saldo_moneda,
            Estado=c.estado,
            UsuarioId=c.usuario_id,
            FechaCreacion=c.fecha_creacion,
            FechaActualizacion=c.fecha_actualizacion
        ) for c in cuentas
    ]

@router.get("/top/", response_model=List[CuentaResponse])
def top_cuentas_saldo(
    n: int = Query(10, ge=1, le=100),
    service: CuentaService = Depends(get_service)
):
    cuentas = service.obtener_top_saldo(n)
    return [
        CuentaResponse(
            Id=c.id,
            CLABE=c.clabe,
            SaldoCantidad=c.saldo_cantidad,
            SaldoMoneda=c.saldo_moneda,
            Estado=c.estado,
            UsuarioId=c.usuario_id,
            FechaCreacion=c.fecha_creacion,
            FechaActualizacion=c.fecha_actualizacion
        ) for c in cuentas
    ]

@router.get("/inactivas/", response_model=List[CuentaResponse])
def cuentas_inactivas(
    dias: int = Query(30, ge=1),
    service: CuentaService = Depends(get_service)
):
    cuentas = service.obtener_inactivas(dias)
    return [
        CuentaResponse(
            Id=c.id,
            CLABE=c.clabe,
            SaldoCantidad=c.saldo_cantidad,
            SaldoMoneda=c.saldo_moneda,
            Estado=c.estado,
            UsuarioId=c.usuario_id,
            FechaCreacion=c.fecha_creacion,
            FechaActualizacion=c.fecha_actualizacion
        ) for c in cuentas
    ]

@router.get("/{cuenta_id}/resumen", response_model=ResumenCuentaResponse)
def resumen_cuenta(
    cuenta_id: int,
    desde: datetime,
    hasta: datetime,
    service: CuentaService = Depends(get_service)
):
    data = service.resumen_transacciones(cuenta_id, desde, hasta)
    return ResumenCuentaResponse(
        CuentaId=cuenta_id,
        Ingresos=data["ingresos"],
        Egresos=data["egresos"],
        SaldoNeto=data["saldo_neto"]
    )