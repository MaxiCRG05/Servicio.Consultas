from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from typing import List
import random
from sqlalchemy.exc import IntegrityError
from src.adapters.outbound.database import get_db
from src.adapters.outbound.repository import UsuarioSQLRepository
from src.adapters.outbound.auth_client import AuthClient
from src.application.consulta_service import UsuarioService
from src.domain.usuarios.exceptions import UsuarioNotFoundError
from src.adapters.inbound.api.v1.schemas import UsuarioCreate, UsuarioUpdate, UsuarioResponse, UsuarioConCuentasResponse

router = APIRouter(prefix="/usuarios", tags=["Usuarios"])

def get_service(db: Session = Depends(get_db)):
    auth_client = AuthClient()
    repo = UsuarioSQLRepository(db, auth_client)
    return UsuarioService(repo, auth_client)

@router.get("/", response_model=List[UsuarioResponse])
def listar_usuarios(
    pagina: int = Query(1, ge=1),
    limite: int = Query(100, ge=1, le=200),
    service: UsuarioService = Depends(get_service)
):
    usuarios = service.listar(pagina, limite)
    return [
        UsuarioResponse(
            Id=u.id,
            Nombres=u.nombres,
            ApellidoPaterno=u.primer_apellido,
            ApellidoMaterno=u.segundo_apellido,
            Correo=u.correo,
            Telefono=u.telefono,
            FotoPerfil=u.foto_perfil,
            Activo=u.activo,
            FechaCreacion=u.fecha_creacion,
            FechaActualizacion=u.fecha_actualizacion
        ) for u in usuarios
    ]

@router.get("/{usuario_id}", response_model=UsuarioResponse)
def obtener_usuario(
    usuario_id: int,
    service: UsuarioService = Depends(get_service)
):
    try:
        u = service.obtener_por_id(usuario_id)
        return UsuarioResponse(
            Id=u.id,
            Nombres=u.nombres,
            ApellidoPaterno=u.primer_apellido,
            ApellidoMaterno=u.segundo_apellido,
            Correo=u.correo,
            Telefono=u.telefono,
            FotoPerfil=u.foto_perfil,
            Activo=u.activo,
            FechaCreacion=u.fecha_creacion,
            FechaActualizacion=u.fecha_actualizacion
        )
    except UsuarioNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.get("/correo/{correo}", response_model=UsuarioResponse)
def obtener_usuario_por_correo(
    correo: str,
    service: UsuarioService = Depends(get_service)
):
    try:
        u = service.obtener_por_correo(correo)
        return UsuarioResponse(
            Id=u.id,
            Nombres=u.nombres,
            ApellidoPaterno=u.primer_apellido,
            ApellidoMaterno=u.segundo_apellido,
            Correo=u.correo,
            Telefono=u.telefono,
            FotoPerfil=u.foto_perfil,
            Activo=u.activo,
            FechaCreacion=u.fecha_creacion,
            FechaActualizacion=u.fecha_actualizacion
        )
    except UsuarioNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.get("/codigo/{codigo}", response_model=UsuarioResponse)
def obtener_usuario_por_codigo(
    codigo: str,
    service: UsuarioService = Depends(get_service)
):
    try:
        u = service.obtener_por_codigo_retiro(codigo)
        return UsuarioResponse(
            Id=u.id,
            Nombres=u.nombres,
            ApellidoPaterno=u.primer_apellido,
            ApellidoMaterno=u.segundo_apellido,
            Correo=u.correo,
            Telefono=u.telefono,
            FotoPerfil=u.foto_perfil,
            Activo=u.activo,
            FechaCreacion=u.fecha_creacion,
            FechaActualizacion=u.fecha_actualizacion,
            CodigoRetiro=u.codigo_retiro
        )
    except UsuarioNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.post("/{usuario_id}/generar-codigo-retiro", response_model=dict)
def generar_codigo_retiro(usuario_id: int, db: Session = Depends(get_db)):
    auth_client = AuthClient()
    repo = UsuarioSQLRepository(db, auth_client)
    
    usuario = repo.get_by_id(usuario_id)
    if not usuario:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    
    codigo = None
    for _ in range(10):
        codigo = ''.join(random.choices('0123456789', k=8))
        try:
            repo.update(usuario_id, {"codigo_retiro": codigo})
            break
        except IntegrityError:
            db.rollback()
            continue
    else:
        raise HTTPException(status_code=500, detail="No se pudo generar un código único")
    
    return {
        "exito": True,
        "mensaje": "Código de retiro generado exitosamente",
        "codigo": codigo
    }

@router.get("/buscar/", response_model=List[UsuarioResponse])
def buscar_usuarios(
    termino: str = Query(..., min_length=1),
    service: UsuarioService = Depends(get_service)
):
    usuarios = service.buscar_por_nombre(termino)
    return [
        UsuarioResponse(
            Id=u.id,
            Nombres=u.nombres,
            ApellidoPaterno=u.primer_apellido,
            ApellidoMaterno=u.segundo_apellido,
            Correo=u.correo,
            Telefono=u.telefono,
            FotoPerfil=u.foto_perfil,
            Activo=u.activo,
            FechaCreacion=u.fecha_creacion,
            FechaActualizacion=u.fecha_actualizacion
        ) for u in usuarios
    ]

@router.get("/{usuario_id}/completo", response_model=UsuarioConCuentasResponse)
def obtener_usuario_con_cuentas(
    usuario_id: int,
    service: UsuarioService = Depends(get_service)
):
    u = service.obtener_con_cuentas(usuario_id)
    return UsuarioConCuentasResponse(
        Id=u.id,
        Nombres=u.nombres,
        ApellidoPaterno=u.primer_apellido,
        ApellidoMaterno=u.segundo_apellido,
        Correo=u.correo,
        Telefono=u.telefono,
        FotoPerfil=u.foto_perfil,
        Activo=u.activo,
        FechaCreacion=u.fecha_creacion,
        FechaActualizacion=u.fecha_actualizacion,
        Cuentas=[
            {
                "Id": c.id,
                "CLABE": c.clabe,
                "SaldoCantidad": c.saldo_cantidad,
                "SaldoMoneda": c.saldo_moneda,
                "Estado": c.estado,
                "UsuarioId": c.usuario_id,
                "FechaCreacion": c.fecha_creacion,
                "FechaActualizacion": c.fecha_actualizacion
            } for c in u.cuentas
        ]
    )

@router.get("/telefono/{telefono}", response_model=UsuarioResponse)
def obtener_usuario_por_telefono(
    telefono: str,
    service: UsuarioService = Depends(get_service)
):
    try:
        u = service.obtener_por_telefono(telefono)
        return UsuarioResponse(
            Id=u.id,
            Nombres=u.nombres,
            ApellidoPaterno=u.primer_apellido,
            ApellidoMaterno=u.segundo_apellido,
            Correo=u.correo,
            Telefono=u.telefono,
            FotoPerfil=u.foto_perfil,
            Activo=u.activo,
            FechaCreacion=u.fecha_creacion,
            FechaActualizacion=u.fecha_actualizacion
        )
    except UsuarioNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.post("/", response_model=UsuarioResponse, status_code=status.HTTP_201_CREATED)
def crear_usuario(
    data: UsuarioCreate,
    service: UsuarioService = Depends(get_service)
):
    usuario_data = {
        "nombres": data.Nombres,
        "primer_apellido": data.ApellidoPaterno,
        "segundo_apellido": data.ApellidoMaterno,
        "contraseña": data.Contrasena,
        "correo": data.Correo,
        "telefono": data.Telefono,
        "foto_perfil": data.FotoPerfil
    }
    u = service.crear(usuario_data)
    return UsuarioResponse(
        Id=u.id,
        Nombres=u.nombres,
        ApellidoPaterno=u.primer_apellido,
        ApellidoMaterno=u.segundo_apellido,
        Correo=u.correo,
        Telefono=u.telefono,
        FotoPerfil=u.foto_perfil,
        Activo=u.activo,
        FechaCreacion=u.fecha_creacion,
        FechaActualizacion=u.fecha_actualizacion
    )

@router.put("/{usuario_id}", response_model=UsuarioResponse)
def actualizar_usuario(
    usuario_id: int,
    data: UsuarioUpdate,
    service: UsuarioService = Depends(get_service)
):
    update_data = {}
    if data.Nombres is not None:
        update_data["nombres"] = data.Nombres
    if data.ApellidoPaterno is not None:
        update_data["primer_apellido"] = data.ApellidoPaterno
    if data.ApellidoMaterno is not None:
        update_data["segundo_apellido"] = data.ApellidoMaterno
    if data.Contrasena is not None:
        update_data["contraseña"] = data.Contrasena
    if data.Correo is not None:
        update_data["correo"] = data.Correo
    if data.Telefono is not None:
        update_data["telefono"] = data.Telefono
    if data.FotoPerfil is not None:
        update_data["foto_perfil"] = data.FotoPerfil
    if data.Activo is not None:
        update_data["activo"] = data.Activo

    try:
        u = service.actualizar(usuario_id, update_data)
        return UsuarioResponse(
            Id=u.id,
            Nombres=u.nombres,
            ApellidoPaterno=u.primer_apellido,
            ApellidoMaterno=u.segundo_apellido,
            Correo=u.correo,
            Telefono=u.telefono,
            FotoPerfil=u.foto_perfil,
            Activo=u.activo,
            FechaCreacion=u.fecha_creacion,
            FechaActualizacion=u.fecha_actualizacion
        )
    except UsuarioNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.delete("/{usuario_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_usuario(
    usuario_id: int,
    service: UsuarioService = Depends(get_service)
):
    if not service.eliminar(usuario_id):
        raise HTTPException(status_code=404, detail="Usuario no encontrado")