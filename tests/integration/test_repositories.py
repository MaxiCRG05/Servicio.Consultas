import pytest
from decimal import Decimal
from datetime import datetime, timedelta, timezone
from src.adapters.outbound.repository import UsuarioSQLRepository, CuentaSQLRepository, TransaccionSQLRepository
from src.domain.usuarios.entities import Usuario, Token
from src.domain.cuentas.entities import Cuenta
from src.domain.transacciones.entities import Transaccion
from src.domain.common.enums import TipoTransaccion
from src.adapters.outbound.repository import TarjetaSQLRepository, TokenSQLRepository
from src.domain.cuentas.entities import Tarjeta
from src.domain.common.enums import EstadoTarjeta
from datetime import datetime, timedelta
from src.adapters.outbound.auth_client import AuthClient

@pytest.mark.integration
class TestUsuarioRepository:
    def test_create_and_get(self, db_session):
        repo = UsuarioSQLRepository(db_session)
        usuario = Usuario(
            nombres="Luis",
            primer_apellido="Ramirez",
            segundo_apellido="Torres",
            correo="luis@test.com",
            telefono="5551234",
            foto_perfil=""
        )
        created = repo.create(usuario)
        assert created.id is not None

        fetched = repo.get_by_id(created.id)
        assert fetched.nombres == "Luis"
        assert fetched.correo == "luis@test.com"

    def test_search_by_name(self, db_session):
        repo = UsuarioSQLRepository(db_session)
        repo.create(Usuario(nombres="Pedro", primer_apellido="Gomez", segundo_apellido="Perez", correo="pedro@test.com", telefono="111", foto_perfil=""))
        repo.create(Usuario(nombres="Ana", primer_apellido="Gomez", segundo_apellido="Lopez", correo="ana@test.com", telefono="222", foto_perfil=""))
        results = repo.search_by_name("Gomez")
        assert len(results) >= 2
        assert all("Gomez" in (u.primer_apellido or u.segundo_apellido) for u in results)

    def test_get_with_cuentas(self, db_session):
        repo = UsuarioSQLRepository(db_session)
        usuario = Usuario(nombres="Test", primer_apellido="User", segundo_apellido="Test", correo="test@test.com", telefono="111", foto_perfil="")
        usuario = repo.create(usuario)
        cuenta_repo = CuentaSQLRepository(db_session)
        cuenta = Cuenta(clabe="123456789012345678", saldo_cantidad=Decimal("1000"), saldo_moneda="MXN", usuario_id=usuario.id)
        cuenta_repo.create(cuenta)
        fetched = repo.get_with_cuentas(usuario.id)
        assert fetched.id == usuario.id


@pytest.mark.integration
class TestCuentaRepository:
    def test_get_by_clabe(self, db_session):
        usuario_repo = UsuarioSQLRepository(db_session)
        usuario = Usuario(nombres="Test", primer_apellido="User", segundo_apellido="Test", correo="test@test.com", telefono="111", foto_perfil="")
        usuario_creado = usuario_repo.create(usuario)

        cuenta_repo = CuentaSQLRepository(db_session)
        cuenta = Cuenta(clabe="123456789012345678", saldo_cantidad=Decimal("1000"), saldo_moneda="MXN", usuario_id=usuario_creado.id)
        created = cuenta_repo.create(cuenta)
        fetched = cuenta_repo.get_by_clabe("123456789012345678")
        assert fetched.id == created.id

    def test_filter_by_saldo(self, db_session):
        usuario_repo = UsuarioSQLRepository(db_session)
        usuario = Usuario(nombres="Test", primer_apellido="User", segundo_apellido="Test", correo="test@test.com", telefono="111", foto_perfil="")
        usuario = usuario_repo.create(usuario)
        cuenta_repo = CuentaSQLRepository(db_session)
        cuenta1 = Cuenta(clabe="111111111111111111", saldo_cantidad=Decimal("500"), saldo_moneda="MXN", usuario_id=usuario.id)
        cuenta2 = Cuenta(clabe="222222222222222222", saldo_cantidad=Decimal("1500"), saldo_moneda="MXN", usuario_id=usuario.id)
        cuenta_repo.create(cuenta1)
        cuenta_repo.create(cuenta2)
        results = cuenta_repo.filter_by_saldo(min_saldo=Decimal("1000"), max_saldo=Decimal("2000"))
        assert len(results) == 1
        assert results[0].clabe == "222222222222222222"

    def test_get_top_saldo(self, db_session):
        usuario_repo = UsuarioSQLRepository(db_session)
        usuario = Usuario(nombres="Test", primer_apellido="User", segundo_apellido="Test", correo="test@test.com", telefono="111", foto_perfil="")
        usuario = usuario_repo.create(usuario)
        cuenta_repo = CuentaSQLRepository(db_session)
        cuenta1 = Cuenta(clabe="111111111111111111", saldo_cantidad=Decimal("100"), saldo_moneda="MXN", usuario_id=usuario.id)
        cuenta2 = Cuenta(clabe="222222222222222222", saldo_cantidad=Decimal("200"), saldo_moneda="MXN", usuario_id=usuario.id)
        cuenta3 = Cuenta(clabe="333333333333333333", saldo_cantidad=Decimal("300"), saldo_moneda="MXN", usuario_id=usuario.id)
        cuenta_repo.create(cuenta1)
        cuenta_repo.create(cuenta2)
        cuenta_repo.create(cuenta3)
        top = cuenta_repo.get_top_saldo(top_n=2)
        assert len(top) == 2
        assert top[0].clabe == "333333333333333333"
        assert top[1].clabe == "222222222222222222"

    def test_get_inactive(self, db_session):
        usuario_repo = UsuarioSQLRepository(db_session)
        usuario = Usuario(nombres="Test", primer_apellido="User", segundo_apellido="Test", correo="test@test.com", telefono="111", foto_perfil="")
        usuario = usuario_repo.create(usuario)
        cuenta_repo = CuentaSQLRepository(db_session)

        # Crear primera cuenta y asignar el resultado
        cuenta = Cuenta(clabe="123456789012345678", saldo_cantidad=Decimal("1000"), saldo_moneda="MXN", usuario_id=usuario.id)
        cuenta = cuenta_repo.create(cuenta)  # <-- CORRECCIÓN: asignar el resultado

        trans_repo = TransaccionSQLRepository(db_session)
        trans = Transaccion(
            cuenta_id=cuenta.id,
            monto_cantidad=Decimal("100"),
            monto_moneda="MXN",
            tipo=TipoTransaccion.Deposito
        )
        trans_repo.create(trans)

        # Crear segunda cuenta y asignar el resultado
        cuenta2 = Cuenta(clabe="987654321098765432", saldo_cantidad=Decimal("2000"), saldo_moneda="MXN", usuario_id=usuario.id)
        cuenta2 = cuenta_repo.create(cuenta2)  # <-- CORRECCIÓN: asignar el resultado

        inactivas = cuenta_repo.get_inactive(days=1)
        ids = [c.id for c in inactivas]
        assert cuenta2.id in ids
        assert cuenta.id not in ids


@pytest.mark.integration
class TestTransaccionRepository:
    def test_get_by_tipo(self, db_session):
        usuario_repo = UsuarioSQLRepository(db_session)
        usuario = Usuario(nombres="Test", primer_apellido="User", segundo_apellido="Test", correo="test@test.com", telefono="111", foto_perfil="")
        usuario = usuario_repo.create(usuario)
        cuenta_repo = CuentaSQLRepository(db_session)
        cuenta = Cuenta(clabe="123456789012345678", saldo_cantidad=Decimal("1000"), saldo_moneda="MXN", usuario_id=usuario.id)
        cuenta = cuenta_repo.create(cuenta)
        repo = TransaccionSQLRepository(db_session)
        trans1 = Transaccion(cuenta_id=cuenta.id, monto_cantidad=Decimal("100"), monto_moneda="MXN", tipo=TipoTransaccion.Deposito)
        trans2 = Transaccion(cuenta_id=cuenta.id, monto_cantidad=Decimal("50"), monto_moneda="MXN", tipo=TipoTransaccion.Retiro)
        repo.create(trans1)
        repo.create(trans2)
        depositos = repo.get_by_tipo(cuenta.id, "deposito")
        assert len(depositos) == 1
        assert depositos[0].tipo == TipoTransaccion.Deposito

    def test_get_summary_by_period(self, db_session):
        usuario_repo = UsuarioSQLRepository(db_session)
        usuario = Usuario(nombres="Test", primer_apellido="User", segundo_apellido="Test", correo="test@test.com", telefono="111", foto_perfil="")
        usuario = usuario_repo.create(usuario)
        cuenta_repo = CuentaSQLRepository(db_session)
        cuenta = Cuenta(clabe="123456789012345678", saldo_cantidad=Decimal("1000"), saldo_moneda="MXN", usuario_id=usuario.id)
        cuenta = cuenta_repo.create(cuenta)
        repo = TransaccionSQLRepository(db_session)
        desde = datetime(2020, 1, 1)
        hasta = datetime(2030, 12, 31)
        trans1 = Transaccion(
            cuenta_id=cuenta.id,
            monto_cantidad=Decimal("100"),
            monto_moneda="MXN",
            tipo=TipoTransaccion.Deposito,
            fecha=datetime(2025, 1, 1)
        )
        trans2 = Transaccion(
            cuenta_id=cuenta.id,
            monto_cantidad=Decimal("50"),
            monto_moneda="MXN",
            tipo=TipoTransaccion.Retiro,
            fecha=datetime(2025, 1, 2)
        )
        repo.create(trans1)
        repo.create(trans2)
        summary = repo.get_summary_by_period(cuenta.id, desde, hasta)
        assert summary["ingresos"] == Decimal("100")
        assert summary["egresos"] == Decimal("50")
        assert summary["saldo_neto"] == Decimal("50")

@pytest.mark.integration
class TestTarjetaRepository:
    def test_create_and_get(self, db_session):
        auth_client = AuthClient()
        usuario_repo = UsuarioSQLRepository(db_session)
        usuario = Usuario(nombres="Test", primer_apellido="User", segundo_apellido="Test", correo="test@test.com", telefono="111", foto_perfil="")
        usuario = usuario_repo.create(usuario)
        cuenta_repo = CuentaSQLRepository(db_session)
        cuenta = Cuenta(clabe="123456789012345678", saldo_cantidad=Decimal("1000"), saldo_moneda="MXN", usuario_id=usuario.id)
        cuenta = cuenta_repo.create(cuenta)

        repo = TarjetaSQLRepository(db_session, auth_client)
        numero_original = "1234567890123456"
        tarjeta = Tarjeta(
            numero=numero_original,
            fecha_expiracion=datetime(2028, 12, 31),
            nip="1234",
            estado=EstadoTarjeta.Activa,
            cuenta_id=cuenta.id
        )
        created = repo.create(tarjeta)
        assert created.id is not None
        fetched = repo.get_by_id(created.id)
        assert fetched.numero == auth_client.encriptar(numero_original)  # "encrypted_1234567890123456"
        assert fetched.cuenta_id == cuenta.id

    def test_get_by_cuenta(self, db_session):
        auth_client = AuthClient()
        usuario_repo = UsuarioSQLRepository(db_session)
        usuario = Usuario(nombres="Test2", primer_apellido="User2", segundo_apellido="Test2", correo="test2@test.com", telefono="222", foto_perfil="")
        usuario = usuario_repo.create(usuario)
        cuenta_repo = CuentaSQLRepository(db_session)
        cuenta = Cuenta(clabe="987654321098765432", saldo_cantidad=Decimal("500"), saldo_moneda="MXN", usuario_id=usuario.id)
        cuenta = cuenta_repo.create(cuenta)

        repo = TarjetaSQLRepository(db_session, auth_client)
        numero1 = "1111111111111111"
        numero2 = "2222222222222222"
        tarjeta1 = Tarjeta(numero=numero1, fecha_expiracion=datetime(2028,1,1), nip="1234", cuenta_id=cuenta.id)
        tarjeta2 = Tarjeta(numero=numero2, fecha_expiracion=datetime(2028,1,1), nip="5678", cuenta_id=cuenta.id)
        repo.create(tarjeta1)
        repo.create(tarjeta2)
        results = repo.get_by_cuenta(cuenta.id)
        assert len(results) >= 2
        numeros = [t.numero for t in results]
        assert auth_client.encriptar(numero1) in numeros
        assert auth_client.encriptar(numero2) in numeros

@pytest.mark.integration
class TestTokenRepository:
    def test_get_by_usuario_and_update(self, db_session):
        usuario_repo = UsuarioSQLRepository(db_session)
        usuario = Usuario(nombres="TokenTest", primer_apellido="User", segundo_apellido="Test", correo="tokentest@test.com", telefono="333", foto_perfil="")
        usuario = usuario_repo.create(usuario)

        repo = TokenSQLRepository(db_session)
        token = Token(
            token_activo="token123",
            refresh_token="refresh123",
            expiracion=datetime.utcnow() + timedelta(days=1),
            revocado=False,
            dispositivo="Test",
            usuario_id=usuario.id
        )
        # Guardar directamente usando el modelo porque el repositorio no tiene create
        from src.adapters.outbound.models import TokenModel
        db_model = TokenModel(
            TokenActivo=token.token_activo,
            RefreshToken=token.refresh_token,
            Expiracion=token.expiracion,
            Revocado=token.revocado,
            Dispositivo=token.dispositivo,
            UsuarioId=token.usuario_id
        )
        db_session.add(db_model)
        db_session.commit()
        db_session.refresh(db_model)
        token.id = db_model.Id

        tokens = repo.get_by_usuario(usuario.id)
        assert len(tokens) >= 1
        fetched = tokens[0]
        assert fetched.token_activo == "token123"
        assert fetched.usuario_id == usuario.id

        # Probar update (revocar)
        updated = repo.update(fetched.id, {"revocado": True})
        assert updated is not None
        assert updated.revocado is True