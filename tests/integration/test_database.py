import pytest
from sqlalchemy import text, inspect
from src.adapters.outbound.database import engine, Base
from src.adapters.outbound import models


@pytest.mark.integration
class TestDatabaseConnection:

    def test_engine_connection(self):
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1"))
            assert result.fetchone()[0] == 1

    def test_list_tables(self, db_session):
        inspector = inspect(db_session.bind)
        tables = inspector.get_table_names()
        expected_tables = [
            "Usuarios",
            "Cuentas",
            "Tarjetas",
            "Transacciones",
            "Depositos",
            "Retiros",
            "Transferencias",
            "Tokens"
        ]
        for table in expected_tables:
            assert table in tables, f"Tabla {table} no encontrada"

    def test_model_mapping(self, db_session):
        inspector = inspect(db_session.bind)
        columns = inspector.get_columns("Usuarios")
        column_names = [col["name"] for col in columns]
        expected_columns = [
            "Id", "Nombres", "ApellidoPaterno", "ApellidoMaterno",
            "Contrasena", "Correo", "Telefono", "FotoPerfil", "Activo",
            "FechaCreacion", "FechaActualizacion"
        ]
        for col in expected_columns:
            assert col in column_names, f"Columna {col} no encontrada en Usuarios"

        columns = inspector.get_columns("Cuentas")
        column_names = [col["name"] for col in columns]
        assert "CLABE" in column_names
        assert "SaldoCantidad" in column_names
        assert "SaldoMoneda" in column_names
        assert "UsuarioId" in column_names

        columns = inspector.get_columns("Transacciones")
        column_names = [col["name"] for col in columns]
        assert "MontoCantidad" in column_names
        assert "MontoMoneda" in column_names
        assert "Fecha" in column_names

    def test_insert_and_retrieve(self, db_session):
        from src.adapters.outbound.models import UsuarioModel

        usuario = UsuarioModel(
            Nombres="Test",
            ApellidoPaterno="Database",
            ApellidoMaterno="Integration",
            Contrasena="hashed",
            Correo="test_db@example.com",
            Telefono="123456789",
            FotoPerfil="test.jpg",
            Activo=True
        )
        db_session.add(usuario)
        db_session.commit()
        db_session.refresh(usuario)

        fetched = db_session.query(UsuarioModel).filter(UsuarioModel.Id == usuario.Id).first()
        assert fetched is not None
        assert fetched.Correo == "test_db@example.com"
        assert fetched.Nombres == "Test"

    def test_foreign_key_constraint(self, db_session):
        from src.adapters.outbound.models import UsuarioModel, CuentaModel

        usuario = UsuarioModel(
            Nombres="FK",
            ApellidoPaterno="Test",
            ApellidoMaterno="User",
            Contrasena="123",
            Correo="fk@example.com",
            Telefono="999",
            FotoPerfil=""
        )
        db_session.add(usuario)
        db_session.commit()
        db_session.refresh(usuario)

        cuenta = CuentaModel(
            CLABE="123456789012345678",
            SaldoCantidad=1000.50,
            SaldoMoneda="MXN",
            UsuarioId=usuario.Id
        )
        db_session.add(cuenta)
        db_session.commit()
        db_session.refresh(cuenta)

        assert cuenta.UsuarioId == usuario.Id

    def test_rollback_transaction(self, db_session):
        from src.adapters.outbound.models import UsuarioModel

        usuario = UsuarioModel(
            Nombres="Rollback",
            ApellidoPaterno="Test",
            ApellidoMaterno="User",
            Contrasena="123",
            Correo="rollback@example.com",
            Telefono="111",
            FotoPerfil=""
        )
        db_session.add(usuario)
        db_session.flush()
        assert usuario.Id is not None
        db_session.rollback()
        fetched = db_session.query(UsuarioModel).filter(UsuarioModel.Correo == "rollback@example.com").first()
        assert fetched is None