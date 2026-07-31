from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Optional
from src.domain.common.enums import TipoTransaccion, TipoRetiro, MetodoDeposito

@dataclass
class Transaccion:
    id: Optional[int] = None
    cuenta_id: int = 0
    tipo: TipoTransaccion = TipoTransaccion.Deposito
    monto_cantidad: Decimal = Decimal("0.0")
    monto_moneda: str = "MXN"
    fecha: Optional[datetime] = None
    concepto: Optional[str] = None

@dataclass
class Deposito:
    id: Optional[int] = None
    metodo: MetodoDeposito = MetodoDeposito.Efectivo
    referencia: Optional[str] = None
    transaccion_id: int = 0

@dataclass
class Retiro:
    id: Optional[int] = None
    tipo: TipoRetiro = TipoRetiro.ConTarjeta
    transaccion_id: int = 0

@dataclass
class Transferencia:
    id: Optional[int] = None
    transaccion_origen_id: int = 0
    transaccion_destino_id: int = 0