from datetime import datetime
from decimal import Decimal
from src.adapters.inbound.api.v1.schemas import UsuarioCreate, CuentaCreate, TransaccionResponse, DepositoCreate, RetiroCreate, TransferenciaCreate
from src.domain.common.enums import TipoTransaccion, TipoRetiro, MetodoDeposito

def test_usuario_create_valid():
    data = {
        "Nombres": "Carlos",
        "ApellidoPaterno": "Lopez",
        "ApellidoMaterno": "Martinez",
        "Contrasena": "secret",
        "Correo": "carlos@mail.com",
        "Telefono": "123",
        "FotoPerfil": "avatar.jpg"
    }
    schema = UsuarioCreate(**data)
    assert schema.Correo == "carlos@mail.com"

def test_cuenta_create_valid():
    data = {
        "CLABE": "123456789012345678",
        "SaldoCantidad": Decimal("1000.50"),
        "SaldoMoneda": "MXN",
        "UsuarioId": 1
    }
    schema = CuentaCreate(**data)
    assert schema.CLABE == "123456789012345678"

def test_transaccion_response_serialization():
    fecha = datetime(2025, 1, 1, 12, 0)
    transaccion = TransaccionResponse(
        Id=1,
        CuentaId=1,
        Tipo=TipoTransaccion.Deposito,
        MontoCantidad=Decimal("100.50"),
        MontoMoneda="MXN",
        Fecha=fecha,
        Concepto="Test"
    )
    data = transaccion.model_dump()
    assert data["MontoCantidad"] == Decimal("100.50")

def test_deposito_create():
    data = {
        "cuenta_id": 1,
        "monto": Decimal("200"),
        "metodo": MetodoDeposito.Efectivo,
        "referencia": "REF-123",
        "moneda": "MXN"
    }
    schema = DepositoCreate(**data)
    assert schema.metodo == MetodoDeposito.Efectivo

def test_retiro_create():
    data = {
        "cuenta_id": 1,
        "monto": Decimal("150"),
        "tipo": TipoRetiro.ConTarjeta,
        "moneda": "MXN"
    }
    schema = RetiroCreate(**data)
    assert schema.tipo == TipoRetiro.ConTarjeta

def test_transferencia_create():
    data = {
        "cuenta_origen_id": 1,
        "cuenta_destino_id": 2,
        "monto": Decimal("300"),
        "concepto": "Pago",
        "moneda": "MXN"
    }
    schema = TransferenciaCreate(**data)
    assert schema.cuenta_origen_id == 1

from src.adapters.inbound.api.v1.schemas import TarjetaCreate, TarjetaUpdate, TokenResponse, TokenRevocarRequest

def test_tarjeta_create():
    data = {
        "Numero": "1234567890123456",
        "FechaExpiracion": datetime(2028, 12, 31),
        "NIP": "1234",
        "CuentaId": 1
    }
    schema = TarjetaCreate(**data)
    assert schema.Numero == "1234567890123456"
    assert schema.CuentaId == 1

def test_token_response():
    fecha = datetime(2025, 1, 1)
    schema = TokenResponse(
        Id=1,
        TokenActivo="token",
        RefreshToken="refresh",
        Expiracion=fecha,
        Revocado=False,
        FechaCreacion=fecha,
        Dispositivo="Test",
        UsuarioId=1
    )
    data = schema.model_dump()
    assert data["TokenActivo"] == "token"
    assert data["Revocado"] is False