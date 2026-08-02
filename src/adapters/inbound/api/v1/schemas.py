from pydantic import BaseModel, Field
from decimal import Decimal
from datetime import datetime
from typing import Optional, List
from src.domain.common.enums import EstadoCuenta, EstadoTarjeta, TipoTransaccion, TipoRetiro, MetodoDeposito

# ---------- USUARIO ----------
class UsuarioCreate(BaseModel):
    Nombres: str
    ApellidoPaterno: str
    ApellidoMaterno: Optional[str] = None
    Contrasena: str
    Correo: str
    Telefono: Optional[str] = None
    FotoPerfil: Optional[str] = None
    CodigoRetiro: Optional[str] = None

class UsuarioUpdate(BaseModel):
    Nombres: Optional[str] = None
    ApellidoPaterno: Optional[str] = None
    ApellidoMaterno: Optional[str] = None
    Contrasena: Optional[str] = None
    Correo: Optional[str] = None
    Telefono: Optional[str] = None
    FotoPerfil: Optional[str] = None
    Activo: Optional[bool] = None
    CodigoRetiro: Optional[str] = None

class UsuarioResponse(BaseModel):
    Id: int
    Nombres: str
    ApellidoPaterno: str
    ApellidoMaterno: Optional[str] = None
    Correo: str
    Telefono: Optional[str] = None
    FotoPerfil: Optional[str] = None
    Activo: bool
    FechaCreacion: datetime
    FechaActualizacion: datetime
    CodigoRetiro: Optional[str] = None

# ---------- CUENTA ----------
class CuentaCreate(BaseModel):
    CLABE: str = Field(..., min_length=18, max_length=18)
    SaldoCantidad: Decimal
    SaldoMoneda: str = "MXN"
    UsuarioId: int

class CuentaUpdate(BaseModel):
    CLABE: Optional[str] = Field(None, min_length=18, max_length=18)
    SaldoCantidad: Optional[Decimal] = None
    SaldoMoneda: Optional[str] = None
    Estado: Optional[EstadoCuenta] = None

class CuentaResponse(BaseModel):
    Id: int
    CLABE: str
    SaldoCantidad: Decimal
    SaldoMoneda: str
    Estado: EstadoCuenta
    UsuarioId: int
    FechaCreacion: datetime
    FechaActualizacion: datetime

# ---------- TARJETA ----------
class TarjetaResponse(BaseModel):
    Id: int
    Numero: str
    NIP: Optional[str] = None
    FechaExpiracion: datetime
    Estado: EstadoTarjeta
    CuentaId: int
    FechaCreacion: datetime
    FechaActualizacion: datetime

# ---------- TRANSACCIÓN ----------
class TransaccionResponse(BaseModel):
    Id: int
    CuentaId: int
    Tipo: TipoTransaccion
    MontoCantidad: Decimal
    MontoMoneda: str
    Fecha: datetime
    Concepto: Optional[str] = None

# ---------- DEPÓSITO ----------
class DepositoCreate(BaseModel):
    cuenta_id: int
    monto: Decimal
    metodo: MetodoDeposito
    referencia: Optional[str] = None
    moneda: str = "MXN"

# ---------- RETIRO ----------
class RetiroCreate(BaseModel):
    cuenta_id: int
    monto: Decimal
    tipo: TipoRetiro
    moneda: str = "MXN"

# ---------- TRANSFERENCIA ----------
class TransferenciaCreate(BaseModel):
    cuenta_origen_id: int
    cuenta_destino_id: int
    monto: Decimal
    concepto: Optional[str] = None
    moneda: str = "MXN"

class TransferenciaResponse(BaseModel):
    Id: int
    TransaccionOrigenId: int
    TransaccionDestinoId: int

# ---------- SALDO ----------
class SaldoResponse(BaseModel):
    CuentaId: int
    Saldo: Decimal
    Moneda: str

# ---------- USUARIO CON CUENTAS ----------
class UsuarioConCuentasResponse(UsuarioResponse):
    Cuentas: List[CuentaResponse]

# ---------- RESUMEN ----------
class ResumenCuentaResponse(BaseModel):
    CuentaId: int
    Ingresos: Decimal
    Egresos: Decimal
    SaldoNeto: Decimal

# ---------- TARJETA ----------
class TarjetaCreate(BaseModel):
    Numero: str
    FechaExpiracion: datetime
    NIP: str
    CuentaId: int

class TarjetaUpdate(BaseModel):
    Numero: Optional[str] = None
    FechaExpiracion: Optional[datetime] = None
    NIP: Optional[str] = None
    Estado: Optional[EstadoTarjeta] = None

# ---------- TOKEN ----------
class TokenResponse(BaseModel):
    Id: int
    TokenActivo: str
    RefreshToken: str
    Expiracion: datetime
    Revocado: bool
    FechaCreacion: datetime
    Dispositivo: str
    UsuarioId: int

class TokenRevocarRequest(BaseModel):
    Token: str

class MovimientoResponse(BaseModel):
    movimientoId: int
    cuentaId: int
    descripcion: Optional[str] = None
    monto: Decimal
    moneda: str
    tipoMovimiento: str
    fecha: datetime
    saldoPosterior: Optional[Decimal] = None