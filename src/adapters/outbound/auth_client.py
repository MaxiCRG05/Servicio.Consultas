import httpx
from src.core.config import settings
import logging

logger = logging.getLogger(__name__)

class AuthClient:
    def __init__(self, base_url: str = settings.AUTH_SERVICE_URL):
        self.base_url = base_url
        self.api_key = settings.INTERNAL_API_KEY

    def _post(self, endpoint: str, json_data: dict) -> dict:
        with httpx.Client(timeout=5.0) as client:
            response = client.post(
                f"{self.base_url}/{endpoint}",
                json=json_data,
                headers={"X-Internal-Key": self.api_key}
            )
            response.raise_for_status()
            return response.json()

    def generar_hash(self, contrasena: str) -> str:
        if not contrasena:
            return contrasena
        data = self._post("api/Autenticacion/generar-hash", {"Contraseña": contrasena})
        return data.get("hash")

    def encriptar(self, texto: str) -> str:
        if not texto:
            return texto
        try:
            data = self._post("api/Autenticacion/encriptar", {"Texto": texto})
            encrypted = data.get("textoEncriptado") or data.get("TextoEncriptado")
            if not encrypted:
                raise ValueError("No se recibió texto encriptado")
            return encrypted
        except Exception as e:
            logger.error(f"Error en encriptación: {e}")

            raise Exception(f"Fallo al encriptar: {e}")

    def desencriptar(self, texto_encriptado: str) -> str:
        if not texto_encriptado:
            return texto_encriptado
        try:
            data = self._post("api/Autenticacion/desencriptar", {"TextoEncriptado": texto_encriptado})
            decrypted = data.get("Texto") or data.get("texto")
            if not decrypted:
                raise ValueError(f"No se recibió texto desencriptado. Respuesta: {data}")
            return decrypted
        except Exception as e:
            logger.error(f"Error en desencriptación: {e}")
            raise Exception(f"Fallo al desencriptar: {e}")