from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel

from src.adapters.outbound.database import get_db
from src.adapters.outbound.repository import CuentaSQLRepository, TarjetaSQLRepository
from src.adapters.outbound.models import TarjetaModel, CuentaModel
from src.application.consulta_service import TarjetaService
from src.domain.cuentas.exceptions import CuentaNotFoundError, TarjetaInvalidaError
from src.adapters.inbound.api.v1.schemas import TarjetaCreate, TarjetaUpdate, TarjetaResponse
from src.adapters.outbound.auth_client import AuthClient

router = APIRouter(prefix="/tarjetas", tags=["Tarjetas"])

class ValidarTarjetaRequest(BaseModel):
    numeroTarjeta: str
    nip: str

def get_service(db: Session = Depends(get_db)):
    auth_client = AuthClient()  
    tarjeta_repo = TarjetaSQLRepository(db, auth_client)  
    cuenta_repo = CuentaSQLRepository(db)
    return TarjetaService(tarjeta_repo, cuenta_repo, auth_client)  

@router.get("/", response_model=List[TarjetaResponse])
def listar_tarjetas(
    pagina: int = Query(1, ge=1),
    limite: int = Query(100, ge=1, le=200),
    service: TarjetaService = Depends(get_service)
):
    tarjetas = service.listar(pagina, limite)
    return [
        TarjetaResponse(
            Id=t.id,
            Numero=t.numero,
            FechaExpiracion=t.fecha_expiracion,
            Estado=t.estado,
            CuentaId=t.cuenta_id,
            FechaCreacion=t.fecha_creacion,
            FechaActualizacion=t.fecha_actualizacion
        ) for t in tarjetas
    ]

@router.get("/{tarjeta_id}", response_model=TarjetaResponse)
def obtener_tarjeta(tarjeta_id: int, service: TarjetaService = Depends(get_service)):
    try:
        t = service.obtener_por_id(tarjeta_id)
        return TarjetaResponse(
            Id=t.id,
            Numero=t.numero,
            FechaExpiracion=t.fecha_expiracion,
            Estado=t.estado,
            CuentaId=t.cuenta_id,
            FechaCreacion=t.fecha_creacion,
            FechaActualizacion=t.fecha_actualizacion
        )
    except TarjetaInvalidaError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.get("/cuenta/{cuenta_id}", response_model=List[TarjetaResponse])
def listar_tarjetas_por_cuenta(
    cuenta_id: int,
    db: Session = Depends(get_db)
):
    auth_client = AuthClient()
    cuenta_repo = CuentaSQLRepository(db)
    cuenta = cuenta_repo.get_by_id(cuenta_id)
    if not cuenta:
        raise HTTPException(status_code=404, detail="Cuenta no encontrada")
    
    tarjeta_repo = TarjetaSQLRepository(db, auth_client)
    tarjetas = tarjeta_repo.get_by_cuenta(cuenta_id)
    
    result = []
    for t in tarjetas:
        numero_desencriptado = auth_client.desencriptar(t.numero) if t.numero else None
        nip_desencriptado = auth_client.desencriptar(t.nip) if t.nip else None
        
        result.append(TarjetaResponse(
            Id=t.id,
            Numero=numero_desencriptado,
            NIP=nip_desencriptado, 
            FechaExpiracion=t.fecha_expiracion,
            Estado=t.estado,
            CuentaId=t.cuenta_id,
            FechaCreacion=t.fecha_creacion,
            FechaActualizacion=t.fecha_actualizacion
        ))
    
    return result

@router.post("/", response_model=TarjetaResponse, status_code=status.HTTP_201_CREATED)
def crear_tarjeta(
    data: TarjetaCreate,
    service: TarjetaService = Depends(get_service)
):
    try:
        t = service.crear(data.dict())
        return TarjetaResponse(
            Id=t.id,
            Numero=t.numero,
            FechaExpiracion=t.fecha_expiracion,
            Estado=t.estado,
            CuentaId=t.cuenta_id,
            FechaCreacion=t.fecha_creacion,
            FechaActualizacion=t.fecha_actualizacion
        )
    except (CuentaNotFoundError, ValueError) as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/{tarjeta_id}", response_model=TarjetaResponse)
def actualizar_tarjeta(
    tarjeta_id: int,
    data: TarjetaUpdate,
    service: TarjetaService = Depends(get_service)
):
    update_data = {k: v for k, v in data.dict().items() if v is not None}
    try:
        t = service.actualizar(tarjeta_id, update_data)
        return TarjetaResponse(
            Id=t.id,
            Numero=t.numero,
            FechaExpiracion=t.fecha_expiracion,
            Estado=t.estado,
            CuentaId=t.cuenta_id,
            FechaCreacion=t.fecha_creacion,
            FechaActualizacion=t.fecha_actualizacion
        )
    except TarjetaInvalidaError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.post("/validar", response_model=dict)
def validar_tarjeta(request: ValidarTarjetaRequest, db: Session = Depends(get_db)):
    auth_client = AuthClient()
    
    numero_encriptado = auth_client.encriptar(request.numeroTarjeta)
    nip_encriptado = auth_client.encriptar(request.nip)
    
    tarjeta = db.query(TarjetaModel).filter(TarjetaModel.Numero == numero_encriptado).first()
    if not tarjeta:
        raise HTTPException(status_code=404, detail="Tarjeta no encontrada")
    
    if tarjeta.NIP != nip_encriptado:
        raise HTTPException(status_code=401, detail="NIP incorrecto")
    
    if tarjeta.Estado != "Activa":
        raise HTTPException(status_code=403, detail="Tarjeta bloqueada")
    
    cuenta = db.query(CuentaModel).filter(CuentaModel.Id == tarjeta.CuentaId).first()
    if not cuenta:
        raise HTTPException(status_code=404, detail="Cuenta no encontrada")
    
    usuario_id = cuenta.UsuarioId
    return {"usuarioId": usuario_id}

@router.delete("/{tarjeta_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_tarjeta(tarjeta_id: int, service: TarjetaService = Depends(get_service)):
    if not service.eliminar(tarjeta_id):
        raise HTTPException(status_code=404, detail="Tarjeta no encontrada")