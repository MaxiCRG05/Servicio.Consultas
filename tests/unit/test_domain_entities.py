import pytest
from datetime import datetime
from decimal import Decimal
from src.domain.usuarios.entities import Usuario
from src.domain.cuentas.entities import Cuenta
from src.domain.transacciones.entities import Transaccion, Deposito, Retiro, Transferencia
from src.domain.common.enums import TipoTransaccion, TipoRetiro, MetodoDeposito, EstadoCuenta

class TestUsuario:
    def test_crear_usuario(self):
        usuario = Usuario(
            id=1,
            nombres="Juan",
            primer_apellido="Perez",
            segundo_apellido="Gomez",
            correo="juan@example.com",
            telefono="123456789",
            foto_perfil="foto.jpg",
            activo=True,
            fecha_creacion=datetime(2025,1,1)
        )
        assert usuario.id == 1
        assert usuario.nombres == "Juan"
        assert usuario.correo == "juan@example.com"
        assert usuario.activo is True

class TestCuenta:
    def test_crear_cuenta(self):
        cuenta = Cuenta(
            id=1,
            clabe="123456789012345678",
            saldo_cantidad=Decimal("1000.50"),
            saldo_moneda="MXN",
            estado=EstadoCuenta.Activa,
            usuario_id=1
        )
        assert cuenta.clabe == "123456789012345678"
        assert cuenta.saldo_cantidad == Decimal("1000.50")
        assert cuenta.estado == EstadoCuenta.Activa

class TestTransaccion:
    def test_crear_transaccion(self):
        fecha = datetime(2025, 1, 1, 10, 0)
        transaccion = Transaccion(
            id=1,
            cuenta_id=1,
            tipo=TipoTransaccion.Deposito,
            monto_cantidad=Decimal("500.00"),
            monto_moneda="MXN",
            fecha=fecha,
            concepto="Depósito inicial"
        )
        assert transaccion.tipo == TipoTransaccion.Deposito
        assert transaccion.concepto == "Depósito inicial"

class TestDeposito:
    def test_crear_deposito(self):
        deposito = Deposito(
            id=1,
            metodo=MetodoDeposito.Efectivo,
            referencia="REF-001",
            transaccion_id=10
        )
        assert deposito.metodo == MetodoDeposito.Efectivo

class TestRetiro:
    def test_crear_retiro(self):
        retiro = Retiro(
            id=1,
            tipo=TipoRetiro.ConTarjeta,
            transaccion_id=20
        )
        assert retiro.tipo == TipoRetiro.ConTarjeta

class TestTransferencia:
    def test_crear_transferencia(self):
        transferencia = Transferencia(
            id=1,
            transaccion_origen_id=30,
            transaccion_destino_id=31
        )
        assert transferencia.transaccion_origen_id == 30
        assert transferencia.transaccion_destino_id == 31