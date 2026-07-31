from dataclasses import dataclass
from datetime import datetime
from typing import Optional

@dataclass
class Usuario:
    id: Optional[int] = None
    nombres: str = ""
    primer_apellido: str = ""
    segundo_apellido: str = ""
    contraseña: str = ""
    correo: str = ""
    telefono: str = ""
    foto_perfil: str = ""
    activo: bool = True
    fecha_creacion: Optional[datetime] = None
    fecha_actualizacion: Optional[datetime] = None
    codigo_retiro: Optional[str] = None

@dataclass
class Token:
    id: Optional[int] = None
    token_activo: str = ""
    refresh_token: str = ""
    expiracion: Optional[datetime] = None
    revocado: bool = False
    fecha_creacion: Optional[datetime] = None
    dispositivo: str = ""
    usuario_id: int = 0