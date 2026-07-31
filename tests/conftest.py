import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient
from src.main import app
from src.adapters.outbound.database import Base, get_db
from src.core.config import settings
from src.adapters.outbound.auth_client import AuthClient

TEST_DATABASE_URL = settings.DATABASE_URL.replace(settings.DB_NAME, f"{settings.DB_NAME}_test")
engine_test = create_engine(TEST_DATABASE_URL)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine_test)

@pytest.fixture(autouse=True)
def mock_auth_client(monkeypatch):
    def mock_encriptar(self, texto):
        return f"encrypted_{texto}"
    def mock_desencriptar(self, texto_encriptado):
        if texto_encriptado and texto_encriptado.startswith("encrypted_"):
            return texto_encriptado[10:]
        return texto_encriptado
    def mock_generar_hash(self, contrasena):
        return f"hashed_{contrasena}"
    monkeypatch.setattr(AuthClient, "encriptar", mock_encriptar)
    monkeypatch.setattr(AuthClient, "desencriptar", mock_desencriptar)
    monkeypatch.setattr(AuthClient, "generar_hash", mock_generar_hash)
    return

@pytest.fixture(scope="session")
def db_engine():
    Base.metadata.create_all(bind=engine_test)
    yield engine_test
    Base.metadata.drop_all(bind=engine_test)

@pytest.fixture
def db_session(db_engine):
    connection = db_engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)
    yield session
    session.close()
    transaction.rollback()
    connection.close()

@pytest.fixture
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()