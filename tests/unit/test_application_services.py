import pytest
from unittest.mock import Mock
from decimal import Decimal
from datetime import datetime
from src.application.consulta_service import (
    UsuarioService, CuentaService, TransaccionService,
    TarjetaService, TokenService
)
from src.domain.usuarios.exceptions import UsuarioNotFoundError
from src.domain.cuentas.exceptions import CuentaNotFoundError, TarjetaInvalidaError
from src.domain.transacciones.entities import Transaccion, Deposito, Retiro, Transferencia
from src.domain.cuentas.entities import Tarjeta
from src.domain.usuarios.entities import Token
from src.domain.common.enums import TipoTransaccion, TipoRetiro, MetodoDeposito, EstadoTarjeta
from src.adapters.outbound.auth_client import AuthClient


@pytest.mark.unit
class TestUsuarioService:
    def test_obtener_usuario_existente(self):
        mock_repo = Mock()
        mock_repo.get_by_id.return_value = Mock(id=1, nombres="Juan", correo="juan@example.com")
        mock_auth = Mock(spec=AuthClient)
        service = UsuarioService(mock_repo, mock_auth)
        usuario = service.obtener_por_id(1)
        assert usuario.id == 1
        mock_repo.get_by_id.assert_called_once_with(1)

    def test_obtener_usuario_inexistente(self):
        mock_repo = Mock()
        mock_repo.get_by_id.return_value = None
        mock_auth = Mock(spec=AuthClient)
        service = UsuarioService(mock_repo, mock_auth)
        with pytest.raises(UsuarioNotFoundError):
            service.obtener_por_id(999)

    def test_crear_usuario(self):
        mock_repo = Mock()
        mock_auth = Mock(spec=AuthClient)
        mock_auth.generar_hash.return_value = "hash_generado"
        
        mock_usuario = Mock()
        mock_usuario.id = 1
        mock_repo.create.return_value = mock_usuario
        
        service = UsuarioService(mock_repo, mock_auth)
        data = {
            "nombres": "Ana",
            "primer_apellido": "Garcia",
            "segundo_apellido": "Lopez",
            "contraseña": "1234",
            "correo": "ana@example.com",
            "telefono": "123",
            "foto_perfil": "ana.jpg"
        }
        usuario = service.crear(data)
        
        mock_auth.generar_hash.assert_called_once_with("1234")
        args, _ = mock_repo.create.call_args
        usuario_creado = args[0]
        assert usuario_creado.contraseña == "hash_generado"
        assert usuario.id == 1

    def test_actualizar_usuario_con_contraseña(self):
        mock_repo = Mock()
        mock_repo.update.return_value = Mock(id=1, nombres="Nuevo")
        mock_auth = Mock(spec=AuthClient)
        mock_auth.generar_hash.return_value = "nuevo_hash"
        service = UsuarioService(mock_repo, mock_auth)
        data = {"nombres": "Nuevo", "contraseña": "nueva123"}
        usuario = service.actualizar(1, data)
        mock_auth.generar_hash.assert_called_once_with("nueva123")
        # Verificar que el hash se pasó al repo
        args, _ = mock_repo.update.call_args
        assert args[1]["contraseña"] == "nuevo_hash"


@pytest.mark.unit
class TestCuentaService:
    def test_obtener_saldo(self):
        mock_cuenta_repo = Mock()
        mock_cuenta_repo.get_by_id.return_value = Mock(saldo_cantidad=Decimal("100"))
        service = CuentaService(mock_cuenta_repo, None, None, None, None)
        saldo = service.obtener_saldo(1)
        assert saldo == Decimal("100")

    def test_crear_deposito(self):
        mock_cuenta_repo = Mock()
        cuenta_mock = Mock(saldo_cantidad=Decimal("1000"))
        mock_cuenta_repo.get_by_id.return_value = cuenta_mock
        mock_transaccion_repo = Mock()
        transaccion_creada = Transaccion(
            id=1, cuenta_id=1, monto_cantidad=Decimal("200"),
            monto_moneda="MXN", tipo=TipoTransaccion.Deposito
        )
        mock_transaccion_repo.create.return_value = transaccion_creada
        mock_deposito_repo = Mock()
        service = CuentaService(mock_cuenta_repo, mock_transaccion_repo, mock_deposito_repo, None, None)
        transaccion = service.crear_deposito(1, Decimal("200"), MetodoDeposito.Efectivo, "REF-001")
        mock_cuenta_repo.update.assert_called_once_with(1, {"saldo_cantidad": Decimal("1200")})
        mock_transaccion_repo.create.assert_called_once()
        mock_deposito_repo.create.assert_called_once()
        assert transaccion.tipo == TipoTransaccion.Deposito

    def test_crear_retiro(self):
        mock_cuenta_repo = Mock()
        cuenta_mock = Mock(saldo_cantidad=Decimal("1000"))
        mock_cuenta_repo.get_by_id.return_value = cuenta_mock
        mock_transaccion_repo = Mock()
        transaccion_creada = Transaccion(
            id=2, cuenta_id=1, monto_cantidad=Decimal("300"),
            monto_moneda="MXN", tipo=TipoTransaccion.Retiro
        )
        mock_transaccion_repo.create.return_value = transaccion_creada
        mock_retiro_repo = Mock()
        service = CuentaService(mock_cuenta_repo, mock_transaccion_repo, None, mock_retiro_repo, None)
        transaccion = service.crear_retiro(1, Decimal("300"), TipoRetiro.ConTarjeta)
        mock_cuenta_repo.update.assert_called_once_with(1, {"saldo_cantidad": Decimal("700")})
        mock_retiro_repo.create.assert_called_once()

    def test_crear_transferencia(self):
        mock_cuenta_repo = Mock()
        cuenta_origen = Mock(id=1, saldo_cantidad=Decimal("1000"))
        cuenta_destino = Mock(id=2, saldo_cantidad=Decimal("500"))
        mock_cuenta_repo.get_by_id.side_effect = [cuenta_origen, cuenta_destino]
        mock_transaccion_repo = Mock()
        trans_origen = Transaccion(
            id=10, cuenta_id=1, monto_cantidad=Decimal("200"),
            monto_moneda="MXN", tipo=TipoTransaccion.Transferencia,
            concepto="Prueba"
        )
        trans_destino = Transaccion(
            id=11, cuenta_id=2, monto_cantidad=Decimal("200"),
            monto_moneda="MXN", tipo=TipoTransaccion.Transferencia,
            concepto="Prueba"
        )
        mock_transaccion_repo.create.side_effect = [trans_origen, trans_destino]
        mock_transferencia_repo = Mock()
        transferencia_creada = Transferencia(id=100, transaccion_origen_id=10, transaccion_destino_id=11)
        mock_transferencia_repo.create.return_value = transferencia_creada
        service = CuentaService(mock_cuenta_repo, mock_transaccion_repo, None, None, mock_transferencia_repo)
        transferencia = service.crear_transferencia(1, 2, Decimal("200"), "Prueba")
        assert transferencia.transaccion_origen_id == 10
        assert transferencia.transaccion_destino_id == 11
        mock_cuenta_repo.update.assert_any_call(1, {"saldo_cantidad": Decimal("800")})
        mock_cuenta_repo.update.assert_any_call(2, {"saldo_cantidad": Decimal("700")})
        assert mock_transaccion_repo.create.call_count == 2
        mock_transferencia_repo.create.assert_called_once()


@pytest.mark.unit
class TestTarjetaService:
    def test_obtener_tarjeta_existente(self):
        mock_tarjeta_repo = Mock()
        mock_cuenta_repo = Mock()
        mock_auth = Mock(spec=AuthClient)
        mock_auth.desencriptar.return_value = "1234567890123456"
        tarjeta_mock = Tarjeta(id=1, numero="encrypted_1234567890123456", nip="encrypted_1234")
        mock_tarjeta_repo.get_by_id.return_value = tarjeta_mock

        service = TarjetaService(mock_tarjeta_repo, mock_cuenta_repo, mock_auth)
        tarjeta = service.obtener_por_id(1)

        assert tarjeta.id == 1
        assert tarjeta.numero == "1234567890123456"
        mock_auth.desencriptar.assert_called_once_with("encrypted_1234567890123456")

    def test_obtener_tarjeta_inexistente(self):
        mock_tarjeta_repo = Mock()
        mock_cuenta_repo = Mock()
        mock_auth = Mock(spec=AuthClient)
        mock_tarjeta_repo.get_by_id.return_value = None 
        service = TarjetaService(mock_tarjeta_repo, mock_cuenta_repo, mock_auth)
        with pytest.raises(TarjetaInvalidaError):
            service.obtener_por_id(999)

    def test_crear_tarjeta_con_cuenta_valida(self):
        mock_tarjeta_repo = Mock()
        mock_cuenta_repo = Mock()
        mock_cuenta_repo.get_by_id.return_value = Mock(id=1)
        mock_auth = Mock(spec=AuthClient)
        mock_tarjeta_repo.create.return_value = Tarjeta(id=1, numero="1234", cuenta_id=1)
        service = TarjetaService(mock_tarjeta_repo, mock_cuenta_repo, mock_auth)
        data = {"Numero": "1234", "CuentaId": 1, "FechaExpiracion": datetime(2028,1,1), "NIP": "1234"}
        tarjeta = service.crear(data)
        assert tarjeta.id == 1
        mock_cuenta_repo.get_by_id.assert_called_once_with(1)
        mock_tarjeta_repo.create.assert_called_once()

    def test_crear_tarjeta_con_cuenta_inexistente(self):
        mock_tarjeta_repo = Mock()
        mock_cuenta_repo = Mock()
        mock_auth = Mock(spec=AuthClient)
        mock_cuenta_repo.get_by_id.return_value = None
        service = TarjetaService(mock_tarjeta_repo, mock_cuenta_repo, mock_auth)
        data = {"Numero": "1234", "CuentaId": 999, "FechaExpiracion": datetime(2028,1,1), "NIP": "1234"}
        with pytest.raises(CuentaNotFoundError):
            service.crear(data)

    def test_obtener_tarjeta_por_id_desencripta_numero(self):
        mock_tarjeta_repo = Mock()
        mock_cuenta_repo = Mock()
        mock_auth = Mock(spec=AuthClient)
        mock_auth.desencriptar.return_value = "1234567890123456"
        
        tarjeta_encriptada = Tarjeta(id=1, numero="encrypted_1234567890123456", nip="encrypted_1234")
        mock_tarjeta_repo.get_by_id.return_value = tarjeta_encriptada
        
        service = TarjetaService(mock_tarjeta_repo, mock_cuenta_repo, mock_auth)
        tarjeta = service.obtener_por_id(1)
        
        assert tarjeta.numero == "1234567890123456"
        mock_auth.desencriptar.assert_called_once_with("encrypted_1234567890123456")

@pytest.mark.unit
class TestTokenService:
    def test_obtener_tokens_por_usuario(self):
        mock_token_repo = Mock()
        mock_usuario_repo = Mock()
        mock_usuario_repo.get_by_id.return_value = Mock(id=1)
        mock_token_repo.get_by_usuario.return_value = [Mock(id=1)]
        service = TokenService(mock_token_repo, mock_usuario_repo)
        tokens = service.obtener_por_usuario(1)
        assert len(tokens) == 1
        mock_usuario_repo.get_by_id.assert_called_once_with(1)
        mock_token_repo.get_by_usuario.assert_called_once_with(1)

    def test_revocar_token_existente(self):
        mock_token_repo = Mock()
        mock_usuario_repo = Mock()
        token_mock = Mock(id=1, revocado=False)
        mock_token_repo.get_by_activo.return_value = token_mock
        service = TokenService(mock_token_repo, mock_usuario_repo)
        service.revocar("token_activo")
        mock_token_repo.update.assert_called_once_with(1, {"revocado": True})