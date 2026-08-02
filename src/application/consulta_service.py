from typing import List, Optional
from datetime import datetime
from decimal import Decimal

from sympy import limit

from src.application.interfaces import (
    UsuarioRepositoryPort, CuentaRepositoryPort, TransaccionRepositoryPort,
    DepositoRepositoryPort, RetiroRepositoryPort, TransferenciaRepositoryPort
)
from src.domain.usuarios.entities import Usuario, Token
from src.domain.cuentas.entities import Cuenta, Tarjeta
from src.adapters.outbound.auth_client import AuthClient
from src.domain.transacciones.entities import Transaccion, Deposito, Retiro, Transferencia
from src.domain.usuarios.exceptions import UsuarioNotFoundError, TokenInvalidoError, TokenExpiradoError
from src.domain.cuentas.exceptions import CuentaNotFoundError, TarjetaInvalidaError
from src.domain.transacciones.exceptions import TransaccionNotFoundError
from src.domain.common.enums import TipoTransaccion, TipoRetiro, MetodoDeposito, EstadoCuenta, EstadoTarjeta


# ---------- USUARIO ----------
class UsuarioService:
    def __init__(self, repo: UsuarioRepositoryPort, auth_client: AuthClient):
        self.repo = repo
        self.auth_client = auth_client

    def crear(self, data: dict) -> Usuario:
        if 'contraseña' in data and data['contraseña']:
            hash_ = self.auth_client.generar_hash(data['contraseña'])
            data['contraseña'] = hash_
        usuario = Usuario(**data)
        return self.repo.create(usuario)

    def actualizar(self, usuario_id: int, data: dict) -> Usuario:
        if 'contraseña' in data and data['contraseña']:
            hash_ = self.auth_client.generar_hash(data['contraseña'])
            data['contraseña'] = hash_
        usuario = self.repo.update(usuario_id, data)
        if not usuario:
            raise UsuarioNotFoundError(f"Usuario con ID {usuario_id} no encontrado")
        return usuario

    def obtener_por_id(self, usuario_id: int) -> Usuario:
        usuario = self.repo.get_by_id(usuario_id)
        if not usuario:
            raise UsuarioNotFoundError(f"Usuario con ID {usuario_id} no encontrado")
        return usuario

    def obtener_por_correo(self, correo: str) -> Usuario:
        usuario = self.repo.get_by_correo(correo)
        if not usuario:
            raise UsuarioNotFoundError(f"Usuario con correo {correo} no encontrado")
        return usuario

    def listar(self, pagina: int = 1, limite: int = 100) -> List[Usuario]:
        skip = (pagina - 1) * limite
        return self.repo.list(skip=skip, limit=limite)

    def eliminar(self, usuario_id: int) -> bool:
        return self.repo.delete(usuario_id)

    def buscar_por_nombre(self, termino: str) -> List[Usuario]:
        return self.repo.search_by_name(termino)

    def obtener_con_cuentas(self, usuario_id: int) -> Usuario:
        usuario = self.repo.get_with_cuentas(usuario_id)
        if not usuario:
            raise UsuarioNotFoundError("Usuario no encontrado")
        return usuario

    def obtener_por_codigo_retiro(self, codigo: str) -> Usuario:
        usuario = self.repo.get_by_codigo_retiro(codigo)
        if not usuario:
            raise UsuarioNotFoundError(f"Usuario con código {codigo} no encontrado")
        return usuario


# ---------- CUENTA ----------
class CuentaService:
    def __init__(
        self,
        cuenta_repo: CuentaRepositoryPort,
        transaccion_repo: TransaccionRepositoryPort,
        deposito_repo: DepositoRepositoryPort,
        retiro_repo: RetiroRepositoryPort,
        transferencia_repo: TransferenciaRepositoryPort
    ):
        self.cuenta_repo = cuenta_repo
        self.transaccion_repo = transaccion_repo
        self.deposito_repo = deposito_repo
        self.retiro_repo = retiro_repo
        self.transferencia_repo = transferencia_repo

    def obtener_por_id(self, cuenta_id: int) -> Cuenta:
        cuenta = self.cuenta_repo.get_by_id(cuenta_id)
        if not cuenta:
            raise CuentaNotFoundError(f"Cuenta con ID {cuenta_id} no encontrada")
        return cuenta

    def obtener_por_usuario(self, usuario_id: int) -> List[Cuenta]:
        return self.cuenta_repo.get_by_usuario(usuario_id)

    def obtener_por_clabe(self, clabe: str) -> Cuenta:
        cuenta = self.cuenta_repo.get_by_clabe(clabe)
        if not cuenta:
            raise CuentaNotFoundError(f"Cuenta con CLABE {clabe} no encontrada")
        return cuenta

    def listar(self, pagina: int = 1, limite: int = 100) -> List[Cuenta]:
        skip = (pagina - 1) * limite
        return self.cuenta_repo.list(skip=skip, limit=limite)

    def crear(self, data: dict) -> Cuenta:
        cuenta = Cuenta(**data)
        return self.cuenta_repo.create(cuenta)

    def actualizar(self, cuenta_id: int, data: dict) -> Cuenta:
        cuenta = self.cuenta_repo.update(cuenta_id, data)
        if not cuenta:
            raise CuentaNotFoundError(f"Cuenta con ID {cuenta_id} no encontrada")
        return cuenta

    def eliminar(self, cuenta_id: int) -> bool:
        return self.cuenta_repo.delete(cuenta_id)

    def obtener_saldo(self, cuenta_id: int) -> Decimal:
        cuenta = self.cuenta_repo.get_by_id(cuenta_id)
        if not cuenta:
            raise CuentaNotFoundError(f"Cuenta {cuenta_id} no encontrada")
        return cuenta.saldo_cantidad

    def crear_deposito(self, cuenta_id: int, monto: Decimal, metodo: MetodoDeposito, referencia: Optional[str] = None, moneda: str = "MXN") -> Transaccion:
        if monto <= 0:
                raise ValueError("El monto debe ser mayor a cero")
        cuenta = self.cuenta_repo.get_by_id(cuenta_id)
        if not cuenta:
            raise CuentaNotFoundError(f"Cuenta {cuenta_id} no encontrada")
        nuevo_saldo = cuenta.saldo_cantidad + monto
        self.cuenta_repo.update(cuenta_id, {"saldo_cantidad": nuevo_saldo})

        transaccion = Transaccion(
            cuenta_id=cuenta_id,
            monto_cantidad=monto,
            monto_moneda=moneda,
            fecha=datetime.utcnow(),
            tipo=TipoTransaccion.Deposito,
            concepto=None
        )
        transaccion = self.transaccion_repo.create(transaccion)

        deposito = Deposito(
            transaccion_id=transaccion.id,
            metodo=metodo,
            referencia=referencia
        )
        self.deposito_repo.create(deposito)
        return transaccion

    def crear_retiro(self, cuenta_id: int, monto: Decimal, tipo: TipoRetiro, moneda: str = "MXN") -> Transaccion:
        cuenta = self.cuenta_repo.get_by_id(cuenta_id)
        if not cuenta:
            raise CuentaNotFoundError(f"Cuenta {cuenta_id} no encontrada")
        if cuenta.saldo_cantidad < monto:
            raise ValueError("Saldo insuficiente")
        nuevo_saldo = cuenta.saldo_cantidad - monto
        self.cuenta_repo.update(cuenta_id, {"saldo_cantidad": nuevo_saldo})

        transaccion = Transaccion(
            cuenta_id=cuenta_id,
            monto_cantidad=monto,
            monto_moneda=moneda,
            fecha=datetime.utcnow(),
            tipo=TipoTransaccion.Retiro,
            concepto=None
        )
        transaccion = self.transaccion_repo.create(transaccion)

        retiro = Retiro(
            transaccion_id=transaccion.id,
            tipo=tipo
        )
        self.retiro_repo.create(retiro)
        return transaccion

    def crear_transferencia(
        self,
        cuenta_origen_id: int,
        cuenta_destino_id: int,
        monto: Decimal,
        concepto: Optional[str] = None,
        moneda: str = "MXN"
    ) -> Transferencia:
        if monto <= 0:
                raise ValueError("El monto debe ser mayor a cero")
        cuenta_origen = self.cuenta_repo.get_by_id(cuenta_origen_id)
        if not cuenta_origen:
            raise CuentaNotFoundError(f"Cuenta origen {cuenta_origen_id} no encontrada")
        cuenta_destino = self.cuenta_repo.get_by_id(cuenta_destino_id)
        if not cuenta_destino:
            raise CuentaNotFoundError(f"Cuenta destino {cuenta_destino_id} no encontrada")

        if cuenta_origen.saldo_cantidad < monto:
            raise ValueError("Saldo insuficiente en cuenta origen")

        self.cuenta_repo.update(cuenta_origen_id, {"saldo_cantidad": cuenta_origen.saldo_cantidad - monto})
        self.cuenta_repo.update(cuenta_destino_id, {"saldo_cantidad": cuenta_destino.saldo_cantidad + monto})

        trans_origen = Transaccion(
            cuenta_id=cuenta_origen_id,
            monto_cantidad=monto,
            monto_moneda=moneda,
            fecha=datetime.utcnow(),
            tipo=TipoTransaccion.Transferencia,
            concepto=concepto
        )
        trans_origen = self.transaccion_repo.create(trans_origen)

        trans_destino = Transaccion(
            cuenta_id=cuenta_destino_id,
            monto_cantidad=monto,
            monto_moneda=moneda,
            fecha=datetime.utcnow(),
            tipo=TipoTransaccion.Transferencia,
            concepto=concepto  
        )
        trans_destino = self.transaccion_repo.create(trans_destino)

        transferencia = Transferencia(
            transaccion_origen_id=trans_origen.id,
            transaccion_destino_id=trans_destino.id
        )
        transferencia = self.transferencia_repo.create(transferencia)
        return transferencia

    def filtrar_por_saldo(self, min_saldo: Decimal = None, max_saldo: Decimal = None) -> List[Cuenta]:
        return self.cuenta_repo.filter_by_saldo(min_saldo, max_saldo)

    def obtener_top_saldo(self, top_n: int = 10) -> List[Cuenta]:
        return self.cuenta_repo.get_top_saldo(top_n)

    def obtener_inactivas(self, dias: int = 30) -> List[Cuenta]:
        return self.cuenta_repo.get_inactive(dias)

    def resumen_transacciones(self, cuenta_id: int, desde: datetime, hasta: datetime) -> dict:
        return self.transaccion_repo.get_summary_by_period(cuenta_id, desde, hasta)

# ---------- TRANSACCIÓN ----------
class TransaccionService:
    def __init__(self, repo: TransaccionRepositoryPort):
        self.repo = repo

    def obtener_por_id(self, transaccion_id: int) -> Transaccion:
        transaccion = self.repo.get_by_id(transaccion_id)
        if not transaccion:
            raise TransaccionNotFoundError(f"Transacción con ID {transaccion_id} no encontrada")
        return transaccion

    def obtener_por_cuenta(self, cuenta_id: int, pagina: int = 1, limite: int = 100) -> List[Transaccion]:
        skip = (pagina - 1) * limite
        return self.repo.get_by_cuenta(cuenta_id, skip=skip, limit=limite)

    def obtener_por_fechas(self, desde: datetime, hasta: datetime, pagina: int = 1, limite: int = 100) -> List[Transaccion]:
        skip = (pagina - 1) * limite
        return self.repo.get_by_fechas(desde, hasta, skip=skip, limit=limite)

    def listar(self, pagina: int = 1, limite: int = 100) -> List[Transaccion]:
        skip = (pagina - 1) * limite
        return self.repo.list(skip=skip, limit=limite)

    def crear(self, data: dict) -> Transaccion:
        transaccion = Transaccion(**data)
        return self.repo.create(transaccion)

    def eliminar(self, transaccion_id: int) -> bool:
        return self.repo.delete(transaccion_id)

    def obtener_por_tipo(self, cuenta_id: int, tipo: str) -> List[Transaccion]:
        return self.repo.get_by_tipo(cuenta_id, tipo)

    def buscar_por_concepto(self, cuenta_id: int, termino: str) -> List[Transaccion]:
        return self.repo.get_by_concepto(cuenta_id, termino)

    def obtener_transferencias(self, cuenta_id: int, como_origen: bool = True) -> List[Transferencia]:
        return self.repo.get_transferencias_by_cuenta(cuenta_id, como_origen)

# ---------- TARJETA ----------
class TarjetaService:
    def __init__(self, tarjeta_repo, cuenta_repo, auth_client):
        self.tarjeta_repo = tarjeta_repo
        self.cuenta_repo = cuenta_repo
        self.auth_client = auth_client

    def obtener_por_id(self, tarjeta_id: int) -> Tarjeta:
        tarjeta = self.tarjeta_repo.get_by_id(tarjeta_id)
        if not tarjeta:
            raise TarjetaInvalidaError(f"Tarjeta con ID {tarjeta_id} no encontrada")
        if tarjeta.numero:
            tarjeta.numero = self.auth_client.desencriptar(tarjeta.numero)
        # No desencriptamos el NIP (no debe exponerse)
        return tarjeta

    def obtener_por_cuenta(self, cuenta_id: int) -> List[Tarjeta]:
        cuenta = self.cuenta_repo.get_by_id(cuenta_id)
        if not cuenta:
            raise CuentaNotFoundError(f"Cuenta con ID {cuenta_id} no encontrada")
        tarjetas = self.tarjeta_repo.get_by_cuenta(cuenta_id)
        for t in tarjetas:
            if t.numero:
                t.numero = self.auth_client.desencriptar(t.numero)
        return tarjetas

    def listar(self, pagina: int = 1, limite: int = 100) -> List[Tarjeta]:
        skip = (pagina - 1) * limite
        tarjetas = self.tarjeta_repo.list(skip=skip, limit=limite)
        for t in tarjetas:
            if t.numero:
                t.numero = self.auth_client.desencriptar(t.numero)
        return tarjetas

    def crear(self, data: dict) -> Tarjeta:
        mapped = {
            'numero': data.get('Numero'),
            'fecha_expiracion': data.get('FechaExpiracion'),
            'nip': data.get('NIP'),
            'cuenta_id': data.get('CuentaId'),
            'estado': data.get('Estado', EstadoTarjeta.Activa)
        }
        cuenta = self.cuenta_repo.get_by_id(mapped['cuenta_id'])
        if not cuenta:
            raise CuentaNotFoundError(f"Cuenta con ID {mapped['cuenta_id']} no encontrada")
        
        tarjeta = Tarjeta(**mapped)
        tarjeta = self.tarjeta_repo.create(tarjeta)
        
        try:
            if tarjeta.numero:
                tarjeta.numero = self.auth_client.desencriptar(tarjeta.numero)
            else:
                raise ValueError("El número de tarjeta no está disponible")
        except Exception as e:
            raise ValueError(f"No se pudo desencriptar el número de tarjeta: {e}")
        
        return tarjeta

    def actualizar(self, tarjeta_id: int, data: dict) -> Tarjeta:
        normalized = {}
        for k, v in data.items():
            if k == 'Estado':
                normalized['estado'] = v
            else:
                normalized[k] = v
        tarjeta = self.tarjeta_repo.update(tarjeta_id, normalized)
        if not tarjeta:
            raise TarjetaInvalidaError(f"Tarjeta con ID {tarjeta_id} no encontrada")
        if tarjeta.numero:
            tarjeta.numero = self.auth_client.desencriptar(tarjeta.numero)
        return tarjeta

    def eliminar(self, tarjeta_id: int) -> bool:
        return self.tarjeta_repo.delete(tarjeta_id)

# ---------- TOKEN ----------
class TokenService:
    def __init__(self, token_repo, usuario_repo):
        self.token_repo = token_repo
        self.usuario_repo = usuario_repo

    def obtener_por_usuario(self, usuario_id: int) -> List[Token]:
        usuario = self.usuario_repo.get_by_id(usuario_id)
        if not usuario:
            raise UsuarioNotFoundError(f"Usuario con ID {usuario_id} no encontrado")
        return self.token_repo.get_by_usuario(usuario_id)

    def revocar(self, token_activo: str):
        token = self.token_repo.get_by_activo(token_activo)
        if not token:
            raise TokenInvalidoError("Token no encontrado")
        self.token_repo.update(token.id, {"revocado": True})

import random
from datetime import datetime, timedelta
from decimal import Decimal
from src.adapters.outbound.auth_client import AuthClient
from src.adapters.outbound.repository import RetiroSinTarjetaSQLRepository
from src.domain.usuarios.exceptions import UsuarioNotFoundError
from src.domain.cuentas.exceptions import CuentaNotFoundError

class RetiroSinTarjetaService:
    def __init__(
        self,
        solicitud_repo: RetiroSinTarjetaSQLRepository,
        usuario_repo: UsuarioRepositoryPort,
        cuenta_repo: CuentaRepositoryPort,
        transaccion_repo: TransaccionRepositoryPort,
        retiro_repo: RetiroRepositoryPort
    ):
        self.solicitud_repo = solicitud_repo
        self.usuario_repo = usuario_repo
        self.cuenta_repo = cuenta_repo
        self.transaccion_repo = transaccion_repo
        self.retiro_repo = retiro_repo

    def generar_solicitud(
        self,
        usuario_id: int,
        cuenta_id: int,
        monto: Decimal,
        moneda: str = "MXN"
    ) -> tuple[str, int]:
        usuario = self.usuario_repo.get_by_id(usuario_id)
        if not usuario:
            raise UsuarioNotFoundError(f"Usuario {usuario_id} no existe")

        cuenta = self.cuenta_repo.get_by_id(cuenta_id)
        if not cuenta:
            raise CuentaNotFoundError(f"Cuenta {cuenta_id} no existe")
        if cuenta.usuario_id != usuario_id:
            raise ValueError("La cuenta no pertenece al usuario")

        codigo = ''.join(random.choices('0123456789', k=8))
        expiracion = datetime.utcnow() + timedelta(minutes=15)

        solicitud_data = type('Solicitud', (), {})()
        solicitud_data.codigo = codigo
        solicitud_data.usuario_id = usuario_id
        solicitud_data.cuenta_id = cuenta_id
        solicitud_data.monto_cantidad = monto
        solicitud_data.monto_moneda = moneda
        solicitud_data.fecha_expiracion = expiracion

        solicitud_model = self.solicitud_repo.create(solicitud_data)
        return codigo, solicitud_model.Id

    def validar_codigo(self, codigo: str) -> dict:
        solicitud = self.solicitud_repo.get_by_codigo(codigo)
        if not solicitud:
            return None
        usuario = self.usuario_repo.get_by_id(solicitud.UsuarioId)
        return {
            "solicitudId": solicitud.Id,
            "usuarioId": usuario.id,
            "nombres": usuario.nombres,
            "apellidoPaterno": usuario.primer_apellido,
            "apellidoMaterno": usuario.segundo_apellido,
            "cuentaId": solicitud.CuentaId,
            "monto": solicitud.MontoCantidad,
            "moneda": solicitud.MontoMoneda
        }

    def ejecutar_retiro(self, solicitud_id: int) -> Transaccion:
        solicitud = self.solicitud_repo.get_by_id(solicitud_id)
        if not solicitud or solicitud.Usado:
            raise ValueError("Solicitud no válida o ya usada")

        cuenta_service = CuentaService(
            self.cuenta_repo,
            self.transaccion_repo,
            None,  
            self.retiro_repo,
            None   
        )
        transaccion = cuenta_service.crear_retiro(
            cuenta_id=solicitud.CuentaId,
            monto=solicitud.MontoCantidad,
            tipo=TipoRetiro.SinTarjeta,
            moneda=solicitud.MontoMoneda
        )
        self.solicitud_repo.marcar_usado(solicitud_id, transaccion.id)
        return transaccion