import pytest
from decimal import Decimal
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from src.adapters.outbound.auth_client import AuthClient

# ---------- HELPER ----------
def crear_usuario_y_cuenta(
    client: TestClient,
    nombre: str = "Juan",
    correo: str = "juan@test.com",
    clabe: str = "123456789012345678",
    saldo_inicial: str = "1000.50"
) -> tuple[int, int]:
    usuario_payload = {
        "Nombres": nombre,
        "ApellidoPaterno": "Perez",
        "ApellidoMaterno": "Gomez",
        "Contrasena": "1234",
        "Correo": correo,
        "Telefono": "999999999",
        "FotoPerfil": ""
    }
    usuario_resp = client.post("/api/v1/usuarios/", json=usuario_payload)
    assert usuario_resp.status_code == 201, f"Error creando usuario: {usuario_resp.text}"
    usuario_id = usuario_resp.json()["Id"]

    cuenta_payload = {
        "CLABE": clabe,
        "SaldoCantidad": saldo_inicial,
        "SaldoMoneda": "MXN",
        "UsuarioId": usuario_id
    }
    cuenta_resp = client.post("/api/v1/cuentas/", json=cuenta_payload)
    assert cuenta_resp.status_code == 201, f"Error creando cuenta: {cuenta_resp.text}"
    cuenta_id = cuenta_resp.json()["Id"]

    return usuario_id, cuenta_id

def crear_tarjeta(
    client: TestClient,
    cuenta_id: int,
    numero: str = "1234567890123456",
    fecha_expiracion: str = "2028-12-31T00:00:00",
    nip: str = "1234"
) -> int:
    payload = {
        "Numero": numero,
        "FechaExpiracion": fecha_expiracion,
        "NIP": nip,
        "CuentaId": cuenta_id
    }
    resp = client.post("/api/v1/tarjetas/", json=payload)
    assert resp.status_code == 201, f"Error creando tarjeta: {resp.text}"
    return resp.json()["Id"]

# ---------- PRUEBAS DE USUARIOS ----------
@pytest.mark.integration
class TestUsuariosAPI:
    def test_crear_usuario(self, client: TestClient, monkeypatch):
        # Mockear AuthClient para no depender del servicio real
        def mock_generar_hash(self, contrasena):
            return "hash_mock_" + contrasena
        monkeypatch.setattr(AuthClient, "generar_hash", mock_generar_hash)

        payload = {
            "Nombres": "Marta",
            "ApellidoPaterno": "Suarez",
            "ApellidoMaterno": "Diaz",
            "Contrasena": "1234",
            "Correo": "marta@test.com",
            "Telefono": "999",
            "FotoPerfil": "marta.jpg"
        }
        response = client.post("/api/v1/usuarios/", json=payload)
        assert response.status_code == 201
        data = response.json()
        assert data["Correo"] == "marta@test.com"
        assert "Id" in data
        # Verificar que la contraseña no sea texto plano (opcional)
        # Podríamos consultar la BD para ver que es hash, pero no es necesario

    def test_listar_usuarios(self, client: TestClient):
        response = client.get("/api/v1/usuarios/")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    def test_obtener_usuario_por_id(self, client: TestClient):
        usuario_id, _ = crear_usuario_y_cuenta(
            client,
            nombre="ListUser",
            correo="listuser@test.com",
            clabe="222222222222222222"
        )
        response = client.get(f"/api/v1/usuarios/{usuario_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["Id"] == usuario_id
        assert data["Nombres"] == "ListUser"

    def test_obtener_usuario_por_correo(self, client: TestClient):
        correo = "bymail@test.com"
        usuario_id, _ = crear_usuario_y_cuenta(
            client,
            nombre="MailUser",
            correo=correo,
            clabe="333333333333333333"
        )
        response = client.get(f"/api/v1/usuarios/correo/{correo}")
        assert response.status_code == 200
        data = response.json()
        assert data["Id"] == usuario_id
        assert data["Correo"] == correo

    def test_obtener_usuario_inexistente(self, client: TestClient):
        response = client.get("/api/v1/usuarios/99999")
        assert response.status_code == 404
        assert "no encontrado" in response.json()["detail"]

    def test_actualizar_usuario(self, client: TestClient, monkeypatch):
        def mock_generar_hash(self, contrasena):
            return "nuevo_hash_mock_" + contrasena
        monkeypatch.setattr(AuthClient, "generar_hash", mock_generar_hash)

        usuario_id, _ = crear_usuario_y_cuenta(
            client,
            nombre="OldName",
            correo="old@test.com",
            clabe="444444444444444444"
        )
        payload = {"Nombres": "NewName", "Telefono": "111222333", "Contrasena": "nueva123"}
        response = client.put(f"/api/v1/usuarios/{usuario_id}", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert data["Nombres"] == "NewName"
        assert data["Telefono"] == "111222333"

    def test_eliminar_usuario(self, client: TestClient):
        usuario_id, _ = crear_usuario_y_cuenta(
            client,
            nombre="DeleteMe",
            correo="delete@test.com",
            clabe="555555555555555555"
        )
        response = client.delete(f"/api/v1/usuarios/{usuario_id}")
        assert response.status_code == 204
        get_resp = client.get(f"/api/v1/usuarios/{usuario_id}")
        assert get_resp.status_code == 404


# ---------- PRUEBAS DE CUENTAS ----------
@pytest.mark.integration
class TestCuentasAPI:
    def test_crear_cuenta_y_consultar_saldo(self, client: TestClient):
        usuario_id, cuenta_id = crear_usuario_y_cuenta(
            client,
            nombre="SaldoUser",
            correo="saldo@test.com",
            clabe="666666666666666666",
            saldo_inicial="1000.50"
        )
        saldo_resp = client.get(f"/api/v1/cuentas/{cuenta_id}/saldo")
        assert saldo_resp.status_code == 200
        data = saldo_resp.json()
        assert Decimal(data["Saldo"]) == Decimal("1000.50")
        assert data["Moneda"] == "MXN"

    def test_obtener_cuenta_por_clabe(self, client: TestClient):
        clabe = "777777777777777777"
        _, cuenta_id = crear_usuario_y_cuenta(
            client,
            nombre="ClabeUser",
            correo="clabe@test.com",
            clabe=clabe
        )
        response = client.get(f"/api/v1/cuentas/clabe/{clabe}")
        assert response.status_code == 200
        data = response.json()
        assert data["Id"] == cuenta_id
        assert data["CLABE"] == clabe

    def test_listar_cuentas_por_usuario(self, client: TestClient):
        usuario_id, cuenta1_id = crear_usuario_y_cuenta(
            client,
            nombre="MultiUser",
            correo="multi@test.com",
            clabe="888888888888888888"
        )
        cuenta2_payload = {
            "CLABE": "999999999999999999",
            "SaldoCantidad": "500",
            "SaldoMoneda": "MXN",
            "UsuarioId": usuario_id
        }
        resp = client.post("/api/v1/cuentas/", json=cuenta2_payload)
        assert resp.status_code == 201
        cuenta2_id = resp.json()["Id"]

        response = client.get(f"/api/v1/cuentas/usuario/{usuario_id}")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 2
        ids = [c["Id"] for c in data]
        assert cuenta1_id in ids
        assert cuenta2_id in ids

    def test_deposito(self, client: TestClient):
        _, cuenta_id = crear_usuario_y_cuenta(
            client,
            nombre="DepositoUser",
            correo="deposito@test.com",
            clabe="aaaaaaaaaaaaaaaaaa",
            saldo_inicial="1000.50"
        )
        deposito = {
            "cuenta_id": cuenta_id,
            "monto": "500",
            "metodo": "Efectivo",
            "referencia": "REF-001",
            "moneda": "MXN"
        }
        resp = client.post("/api/v1/cuentas/deposito", json=deposito)
        assert resp.status_code == 201
        data = resp.json()
        assert Decimal(data["MontoCantidad"]) == Decimal("500")
        assert data["Tipo"] == "Deposito"
        saldo_resp = client.get(f"/api/v1/cuentas/{cuenta_id}/saldo")
        assert Decimal(saldo_resp.json()["Saldo"]) == Decimal("1500.50")

    def test_retiro_exitoso(self, client: TestClient):
        _, cuenta_id = crear_usuario_y_cuenta(
            client,
            nombre="RetiroUser",
            correo="retiro@test.com",
            clabe="bbbbbbbbbbbbbbbbbb",
            saldo_inicial="1000.50"
        )
        retiro = {
            "cuenta_id": cuenta_id,
            "monto": "300",
            "tipo": "ConTarjeta",
            "moneda": "MXN"
        }
        resp = client.post("/api/v1/cuentas/retiro", json=retiro)
        assert resp.status_code == 201
        data = resp.json()
        assert data["Tipo"] == "Retiro"
        saldo_resp = client.get(f"/api/v1/cuentas/{cuenta_id}/saldo")
        assert Decimal(saldo_resp.json()["Saldo"]) == Decimal("700.50")

    def test_retiro_saldo_insuficiente(self, client: TestClient):
        _, cuenta_id = crear_usuario_y_cuenta(
            client,
            nombre="SinFondosUser",
            correo="sinfondos@test.com",
            clabe="cccccccccccccccccc",
            saldo_inicial="100.00"
        )
        retiro = {
            "cuenta_id": cuenta_id,
            "monto": "200",
            "tipo": "ConTarjeta",
            "moneda": "MXN"
        }
        resp = client.post("/api/v1/cuentas/retiro", json=retiro)
        assert resp.status_code == 400
        assert "insuficiente" in resp.json()["detail"].lower()

    def test_transferencia_exitosa(self, client: TestClient):
        _, cuenta_origen = crear_usuario_y_cuenta(
            client,
            nombre="OrigenUser",
            correo="origen@test.com",
            clabe="dddddddddddddddddd",
            saldo_inicial="2000.00"
        )
        _, cuenta_destino = crear_usuario_y_cuenta(
            client,
            nombre="DestinoUser",
            correo="destino@test.com",
            clabe="eeeeeeeeeeeeeeeeee",
            saldo_inicial="500.00"
        )
        transferencia = {
            "cuenta_origen_id": cuenta_origen,
            "cuenta_destino_id": cuenta_destino,
            "monto": "300",
            "concepto": "Transferencia de prueba",
            "moneda": "MXN"
        }
        resp = client.post("/api/v1/cuentas/transferencia", json=transferencia)
        assert resp.status_code == 201
        data = resp.json()
        assert "Id" in data
        assert "TransaccionOrigenId" in data
        assert "TransaccionDestinoId" in data
        saldo_origen = client.get(f"/api/v1/cuentas/{cuenta_origen}/saldo")
        assert Decimal(saldo_origen.json()["Saldo"]) == Decimal("1700.00")
        saldo_destino = client.get(f"/api/v1/cuentas/{cuenta_destino}/saldo")
        assert Decimal(saldo_destino.json()["Saldo"]) == Decimal("800.00")

    def test_transferencia_saldo_insuficiente(self, client: TestClient):
        _, cuenta_origen = crear_usuario_y_cuenta(
            client,
            nombre="PobreUser",
            correo="pobre@test.com",
            clabe="ffffffffffffffffff",
            saldo_inicial="100.00"
        )
        _, cuenta_destino = crear_usuario_y_cuenta(
            client,
            nombre="RicoUser",
            correo="rico@test.com",
            clabe="gggggggggggggggggg",
            saldo_inicial="1000.00"
        )
        transferencia = {
            "cuenta_origen_id": cuenta_origen,
            "cuenta_destino_id": cuenta_destino,
            "monto": "200",
            "concepto": "Transferencia fallida",
            "moneda": "MXN"
        }
        resp = client.post("/api/v1/cuentas/transferencia", json=transferencia)
        assert resp.status_code == 400
        assert "insuficiente" in resp.json()["detail"].lower()

    def test_resumen_transacciones(self, client: TestClient):
        _, cuenta_id = crear_usuario_y_cuenta(
            client,
            nombre="ResumenUser",
            correo="resumen@test.com",
            clabe="hhhhhhhhhhhhhhhhhh",
            saldo_inicial="1000.00"
        )
        client.post("/api/v1/cuentas/deposito", json={"cuenta_id": cuenta_id, "monto": "200", "metodo": "Efectivo", "moneda": "MXN"})
        client.post("/api/v1/cuentas/retiro", json={"cuenta_id": cuenta_id, "monto": "150", "tipo": "ConTarjeta", "moneda": "MXN"})
        desde = "2020-01-01T00:00:00"
        hasta = "2030-12-31T23:59:59"
        resp = client.get(f"/api/v1/cuentas/{cuenta_id}/resumen?desde={desde}&hasta={hasta}")
        assert resp.status_code == 200
        data = resp.json()
        assert Decimal(data["Ingresos"]) >= Decimal("200")
        assert Decimal(data["Egresos"]) >= Decimal("150")
        assert data["CuentaId"] == cuenta_id


# ---------- PRUEBAS DE TRANSACCIONES ----------
@pytest.mark.integration
class TestTransaccionesAPI:
    def test_listar_transacciones_por_cuenta(self, client: TestClient):
        _, cuenta_id = crear_usuario_y_cuenta(
            client,
            nombre="TransacUser",
            correo="transac@test.com",
            clabe="iiiiiiiiiiiiiiiiii",
            saldo_inicial="1000.00"
        )
        client.post("/api/v1/cuentas/deposito", json={"cuenta_id": cuenta_id, "monto": "100", "metodo": "Efectivo", "moneda": "MXN"})
        client.post("/api/v1/cuentas/retiro", json={"cuenta_id": cuenta_id, "monto": "50", "tipo": "ConTarjeta", "moneda": "MXN"})
        resp = client.get(f"/api/v1/transacciones/cuenta/{cuenta_id}")
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) >= 2
        tipos = [t["Tipo"] for t in data]
        assert "Deposito" in tipos
        assert "Retiro" in tipos

    def test_transacciones_por_tipo(self, client: TestClient):
        _, cuenta_id = crear_usuario_y_cuenta(
            client,
            nombre="TipoUser",
            correo="tipo@test.com",
            clabe="jjjjjjjjjjjjjjjjjj",
            saldo_inicial="2000.00"
        )
        client.post("/api/v1/cuentas/deposito", json={"cuenta_id": cuenta_id, "monto": "500", "metodo": "Efectivo", "moneda": "MXN"})
        client.post("/api/v1/cuentas/retiro", json={"cuenta_id": cuenta_id, "monto": "200", "tipo": "ConTarjeta", "moneda": "MXN"})
        resp = client.get(f"/api/v1/transacciones/cuenta/{cuenta_id}/tipo/deposito")
        assert resp.status_code == 200
        depositos = resp.json()
        assert len(depositos) >= 1
        assert all(t["Tipo"] == "Deposito" for t in depositos)

    def test_buscar_transacciones_por_concepto(self, client: TestClient):
        _, cuenta_id = crear_usuario_y_cuenta(
            client,
            nombre="ConceptoUser",
            correo="concepto@test.com",
            clabe="kkkkkkkkkkkkkkkkkk",
            saldo_inicial="5000.00"
        )
        _, cuenta_destino = crear_usuario_y_cuenta(
            client,
            nombre="DestinoConceptoUser",
            correo="destconcepto@test.com",
            clabe="llllllllllllllllll",
            saldo_inicial="1000.00"
        )
        transferencia = {
            "cuenta_origen_id": cuenta_id,
            "cuenta_destino_id": cuenta_destino,
            "monto": "100",
            "concepto": "Pago de servicios UNICO",
            "moneda": "MXN"
        }
        client.post("/api/v1/cuentas/transferencia", json=transferencia)
        resp = client.get(f"/api/v1/transacciones/cuenta/{cuenta_id}/buscar/?termino=UNICO")
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) >= 1
        conceptos = [t["Concepto"] for t in data if t.get("Concepto")]
        assert any("UNICO" in (c or "") for c in conceptos)


# ---------- PRUEBAS DE TARJETAS ----------
@pytest.mark.integration
class TestTarjetasAPI:
    def test_crear_tarjeta(self, client: TestClient):
        _, cuenta_id = crear_usuario_y_cuenta(
            client,
            nombre="TarjetaUser",
            correo="tarjeta@test.com",
            clabe="aaaaaaaaaaaaaaaaaa"
        )
        payload = {
            "Numero": "1111222233334444",
            "FechaExpiracion": "2028-12-31T00:00:00",
            "NIP": "1234",
            "CuentaId": cuenta_id
        }
        resp = client.post("/api/v1/tarjetas/", json=payload)
        assert resp.status_code == 201
        data = resp.json()
        assert data["Numero"] == "1111222233334444"
        assert data["CuentaId"] == cuenta_id
        assert "Id" in data

    def test_obtener_tarjeta_por_id(self, client: TestClient):
        _, cuenta_id = crear_usuario_y_cuenta(
            client,
            nombre="GetTarjetaUser",
            correo="gettarjeta@test.com",
            clabe="bbbbbbbbbbbbbbbbbb"
        )
        tarjeta_id = crear_tarjeta(client, cuenta_id, "5555666677778888")
        resp = client.get(f"/api/v1/tarjetas/{tarjeta_id}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["Id"] == tarjeta_id
        assert data["Numero"] == "5555666677778888"

    def test_listar_tarjetas_por_cuenta(self, client: TestClient):
        _, cuenta_id = crear_usuario_y_cuenta(
            client,
            nombre="ListTarjetaUser",
            correo="listtarjeta@test.com",
            clabe="cccccccccccccccccc"
        )
        crear_tarjeta(client, cuenta_id, "9999000011112222")
        crear_tarjeta(client, cuenta_id, "3333444455556666")
        resp = client.get(f"/api/v1/tarjetas/cuenta/{cuenta_id}")
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) >= 2

    def test_actualizar_tarjeta(self, client: TestClient):
        _, cuenta_id = crear_usuario_y_cuenta(
            client,
            nombre="UpdateTarjetaUser",
            correo="updatetarjeta@test.com",
            clabe="dddddddddddddddddd"
        )
        tarjeta_id = crear_tarjeta(client, cuenta_id, "7777888899990000")
        payload = {"Estado": "Bloqueada"}
        resp = client.put(f"/api/v1/tarjetas/{tarjeta_id}", json=payload)
        assert resp.status_code == 200
        data = resp.json()
        assert data["Estado"] == "Bloqueada"

    def test_eliminar_tarjeta(self, client: TestClient):
        _, cuenta_id = crear_usuario_y_cuenta(
            client,
            nombre="DeleteTarjetaUser",
            correo="deletetarjeta@test.com",
            clabe="eeeeeeeeeeeeeeeeee"
        )
        tarjeta_id = crear_tarjeta(client, cuenta_id, "0000111122223333")
        resp = client.delete(f"/api/v1/tarjetas/{tarjeta_id}")
        assert resp.status_code == 204
        get_resp = client.get(f"/api/v1/tarjetas/{tarjeta_id}")
        assert get_resp.status_code == 404

    def test_crear_tarjeta_cuenta_inexistente(self, client: TestClient):
        payload = {
            "Numero": "1234567890123456",
            "FechaExpiracion": "2028-12-31T00:00:00",
            "NIP": "1234",
            "CuentaId": 99999
        }
        resp = client.post("/api/v1/tarjetas/", json=payload)
        assert resp.status_code == 400
        assert "no encontrada" in resp.json()["detail"].lower()


# ---------- PRUEBAS DE TOKENS ----------
@pytest.mark.integration
class TestTokensAPI:
    def test_listar_tokens_por_usuario(self, client: TestClient, db_session):
        usuario_payload = {
            "Nombres": "TokenUser",
            "ApellidoPaterno": "Test",
            "ApellidoMaterno": "List",
            "Contrasena": "1234",
            "Correo": "tokenuser@test.com",
            "Telefono": "555",
            "FotoPerfil": ""
        }
        usuario_resp = client.post("/api/v1/usuarios/", json=usuario_payload)
        assert usuario_resp.status_code == 201
        usuario_id = usuario_resp.json()["Id"]

        from src.adapters.outbound.models import TokenModel

        token1 = TokenModel(
            TokenActivo="token1",
            RefreshToken="refresh1",
            Expiracion=datetime.utcnow() + timedelta(days=1),
            Revocado=False,
            Dispositivo="Postman",
            UsuarioId=usuario_id
        )
        token2 = TokenModel(
            TokenActivo="token2",
            RefreshToken="refresh2",
            Expiracion=datetime.utcnow() + timedelta(days=1),
            Revocado=True,
            Dispositivo="Web",
            UsuarioId=usuario_id
        )
        db_session.add_all([token1, token2])
        db_session.commit()

        resp = client.get(f"/api/v1/tokens/usuario/{usuario_id}")
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) >= 2
        token_activos = [t["TokenActivo"] for t in data]
        assert "token1" in token_activos
        assert "token2" in token_activos

    def test_revocar_token(self, client: TestClient, db_session):
        usuario_payload = {
            "Nombres": "RevokeUser",
            "ApellidoPaterno": "Test",
            "ApellidoMaterno": "Token",
            "Contrasena": "1234",
            "Correo": "revoke@test.com",
            "Telefono": "555",
            "FotoPerfil": ""
        }
        usuario_resp = client.post("/api/v1/usuarios/", json=usuario_payload)
        assert usuario_resp.status_code == 201
        usuario_id = usuario_resp.json()["Id"]

        from src.adapters.outbound.models import TokenModel

        token_activo = "token_a_revocar"
        token_model = TokenModel(
            TokenActivo=token_activo,
            RefreshToken="refresh",
            Expiracion=datetime.utcnow() + timedelta(days=1),
            Revocado=False,
            Dispositivo="Test",
            UsuarioId=usuario_id
        )
        db_session.add(token_model)
        db_session.commit()
        db_session.refresh(token_model)

        payload = {"Token": token_activo}
        resp = client.post("/api/v1/tokens/revocar", json=payload)
        assert resp.status_code == 200
        assert resp.json()["mensaje"] == "Token revocado exitosamente"

        db_session.refresh(token_model)
        assert token_model.Revocado is True