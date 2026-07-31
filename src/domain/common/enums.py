from enum import Enum

class EstadoCuenta(str, Enum):
    Activa = "Activa"
    Bloqueada = "Bloqueada"
    Cancelada = "Cancelada"

class EstadoTarjeta(str, Enum):
    Activa = "Activa"
    Bloqueada = "Bloqueada"
    Expirada = "Expirada"
    Cancelada = "Cancelada"

class TipoTransaccion(str, Enum):
    Deposito = "Deposito"
    Retiro = "Retiro"
    Transferencia = "Transferencia"

class TipoRetiro(str, Enum):
    ConTarjeta = "ConTarjeta"
    SinTarjeta = "SinTarjeta"

class MetodoDeposito(str, Enum):
    Efectivo = "Efectivo"
    TransferenciaSPEI = "TransferenciaSPEI"
    Cheque = "Cheque"