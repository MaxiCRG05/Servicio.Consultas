from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Optional, List
from src.domain.common.enums import EstadoCuenta, EstadoTarjeta

@dataclass
class Tarjeta:
    id: Optional[int] = None
    numero: str = ""
    fecha_expiracion: Optional[datetime] = None
    nip: str = ""
    estado: EstadoTarjeta = EstadoTarjeta.Activa
    cuenta_id: Optional[int] = None
    fecha_creacion: Optional[datetime] = None
    fecha_actualizacion: Optional[datetime] = None

@dataclass
class Cuenta:
    id: Optional[int] = None
    clabe: str = ""
    saldo_cantidad: Decimal = Decimal("0.0")
    saldo_moneda: str = "MXN"
    estado: EstadoCuenta = EstadoCuenta.Activa
    usuario_id: Optional[int] = None
    fecha_creacion: Optional[datetime] = None
    fecha_actualizacion: Optional[datetime] = None
    tarjetas: List[Tarjeta] = None