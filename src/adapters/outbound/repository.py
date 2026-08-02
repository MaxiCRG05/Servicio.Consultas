from sqlalchemy.orm import Session
from sqlalchemy import and_, func, or_
from datetime import datetime, timedelta
from typing import List, Optional
from decimal import Decimal

from src.adapters.outbound.auth_client import AuthClient
from src.application.interfaces import (
    UsuarioRepositoryPort, CuentaRepositoryPort, TransaccionRepositoryPort,
    DepositoRepositoryPort, RetiroRepositoryPort, TransferenciaRepositoryPort
)
from src.domain.usuarios.entities import Usuario, Token
from src.domain.cuentas.entities import Cuenta, Tarjeta
from src.domain.transacciones.entities import Transaccion, Deposito, Retiro, Transferencia
from src.domain.common.enums import EstadoCuenta, EstadoTarjeta, TipoTransaccion, TipoRetiro, MetodoDeposito
from .models import (
    UsuarioModel, CuentaModel, TarjetaModel, TransaccionModel,
    DepositoModel, RetiroModel, TransferenciaModel, TokenModel, RetiroSinTarjetaModel
)

class UsuarioSQLRepository(UsuarioRepositoryPort):
    def __init__(self, session: Session, auth_client: AuthClient):
        self.session = session
        self.auth_client = auth_client

    def get_by_id(self, usuario_id: int) -> Optional[Usuario]:
        model = self.session.query(UsuarioModel).filter(UsuarioModel.Id == usuario_id).first()
        return self._to_entity(model) if model else None

    def get_by_correo(self, correo: str) -> Optional[Usuario]:
        model = self.session.query(UsuarioModel).filter(UsuarioModel.Correo == correo).first()
        return self._to_entity(model) if model else None

    def get_by_telefono(self, telefono: str) -> Optional[Usuario]:
        model = self.session.query(UsuarioModel).filter(UsuarioModel.Telefono == telefono).first()
        return self._to_entity(model) if model else None

    def get_by_codigo_retiro(self, codigo: str) -> Optional[Usuario]:
        codigo_encriptado = self.auth_client.encriptar(codigo)
        model = self.session.query(UsuarioModel).filter(UsuarioModel.CodigoRetiro == codigo_encriptado).first()
        return self._to_entity(model) if model else None

    def list(self, skip: int = 0, limit: int = 100) -> List[Usuario]:
        models = self.session.query(UsuarioModel).offset(skip).limit(limit).all()
        return [self._to_entity(m) for m in models]

    def create(self, usuario: Usuario) -> Usuario:
        codigo_encriptado = None
        if usuario.codigo_retiro:
            codigo_encriptado = self.auth_client.encriptar(usuario.codigo_retiro)
        db_model = UsuarioModel(
            Nombres=usuario.nombres,
            ApellidoPaterno=usuario.primer_apellido,
            ApellidoMaterno=usuario.segundo_apellido,
            Contrasena=usuario.contraseña,
            Correo=usuario.correo,
            Telefono=usuario.telefono,
            FotoPerfil=usuario.foto_perfil,
            Activo=usuario.activo if hasattr(usuario, 'activo') else True,
            CodigoRetiro=codigo_encriptado
        )
        self.session.add(db_model)
        self.session.commit()
        self.session.refresh(db_model)
        return self._to_entity(db_model)

    def update(self, usuario_id: int, data: dict) -> Optional[Usuario]:
        db_model = self.session.query(UsuarioModel).filter(UsuarioModel.Id == usuario_id).first()
        if not db_model:
            return None
        mapping = {
            'nombres': 'Nombres',
            'primer_apellido': 'ApellidoPaterno',
            'segundo_apellido': 'ApellidoMaterno',
            'contraseña': 'Contrasena',
            'correo': 'Correo',
            'telefono': 'Telefono',
            'foto_perfil': 'FotoPerfil',
            'activo': 'Activo',
            'codigo_retiro': 'CodigoRetiro'
        }
        for key, value in data.items():
            if key in mapping:
                if key == 'codigo_retiro' and value is not None:
                    value = self.auth_client.encriptar(value)
                setattr(db_model, mapping[key], value)
        self.session.commit()
        self.session.refresh(db_model)
        return self._to_entity(db_model)

    def delete(self, usuario_id: int) -> bool:
        db_model = self.session.query(UsuarioModel).filter(UsuarioModel.Id == usuario_id).first()
        if not db_model:
            return False
        self.session.delete(db_model)
        self.session.commit()
        return True

    def search_by_name(self, term: str) -> List[Usuario]:
        models = self.session.query(UsuarioModel).filter(
            or_(
                UsuarioModel.Nombres.ilike(f"%{term}%"),
                UsuarioModel.ApellidoPaterno.ilike(f"%{term}%"),
                UsuarioModel.ApellidoMaterno.ilike(f"%{term}%")
            )
        ).all()
        return [self._to_entity(m) for m in models]

    def get_with_cuentas(self, usuario_id: int):
        model = self.session.query(UsuarioModel).filter(UsuarioModel.Id == usuario_id).first()
        if not model:
            return None
        return self._to_entity(model)

    def _to_entity(self, model: UsuarioModel) -> Usuario:
        codigo = None
        if model.CodigoRetiro and self.auth_client:
            try:
                codigo = self.auth_client.desencriptar(model.CodigoRetiro)
            except Exception:
                codigo = None
        return Usuario(
            id=model.Id,
            nombres=model.Nombres,
            primer_apellido=model.ApellidoPaterno,
            segundo_apellido=model.ApellidoMaterno,
            contraseña=model.Contrasena,
            correo=model.Correo,
            telefono=model.Telefono,
            foto_perfil=model.FotoPerfil,
            activo=model.Activo,
            fecha_creacion=model.FechaCreacion,
            fecha_actualizacion=model.FechaActualizacion,
            codigo_retiro=codigo
        )

class CuentaSQLRepository(CuentaRepositoryPort):
    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, cuenta_id: int) -> Optional[Cuenta]:
        model = self.session.query(CuentaModel).filter(CuentaModel.Id == cuenta_id).first()
        return self._to_entity(model) if model else None

    def get_by_usuario(self, usuario_id: int) -> List[Cuenta]:
        models = self.session.query(CuentaModel).filter(CuentaModel.UsuarioId == usuario_id).all()
        return [self._to_entity(m) for m in models]

    def get_by_clabe(self, clabe: str) -> Optional[Cuenta]:
        model = self.session.query(CuentaModel).filter(CuentaModel.CLABE == clabe).first()
        return self._to_entity(model) if model else None

    def list(self, skip: int = 0, limit: int = 100) -> List[Cuenta]:
        models = self.session.query(CuentaModel).offset(skip).limit(limit).all()
        return [self._to_entity(m) for m in models]

    def create(self, cuenta: Cuenta) -> Cuenta:
        db_model = CuentaModel(
            CLABE=cuenta.clabe,
            SaldoCantidad=cuenta.saldo_cantidad,
            SaldoMoneda=cuenta.saldo_moneda,
            Estado=cuenta.estado if hasattr(cuenta, 'estado') else EstadoCuenta.Activa,
            UsuarioId=cuenta.usuario_id
        )
        self.session.add(db_model)
        self.session.commit()
        self.session.refresh(db_model)
        return self._to_entity(db_model)

    def update(self, cuenta_id: int, data: dict) -> Optional[Cuenta]:
        db_model = self.session.query(CuentaModel).filter(CuentaModel.Id == cuenta_id).first()
        if not db_model:
            return None
        mapping = {
            'clabe': 'CLABE',
            'saldo_cantidad': 'SaldoCantidad',
            'saldo_moneda': 'SaldoMoneda',
            'estado': 'Estado'
        }
        for key, value in data.items():
            if key in mapping:
                setattr(db_model, mapping[key], value)
        self.session.commit()
        self.session.refresh(db_model)
        return self._to_entity(db_model)

    def delete(self, cuenta_id: int) -> bool:
        db_model = self.session.query(CuentaModel).filter(CuentaModel.Id == cuenta_id).first()
        if not db_model:
            return False
        self.session.delete(db_model)
        self.session.commit()
        return True

    def filter_by_saldo(self, min_saldo: Decimal = None, max_saldo: Decimal = None) -> List[Cuenta]:
        query = self.session.query(CuentaModel)
        if min_saldo is not None:
            query = query.filter(CuentaModel.SaldoCantidad >= min_saldo)
        if max_saldo is not None:
            query = query.filter(CuentaModel.SaldoCantidad <= max_saldo)
        models = query.all()
        return [self._to_entity(m) for m in models]

    def get_top_saldo(self, top_n: int = 10) -> List[Cuenta]:
        models = self.session.query(CuentaModel).order_by(CuentaModel.SaldoCantidad.desc()).limit(top_n).all()
        return [self._to_entity(m) for m in models]

    def get_inactive(self, days: int = 30) -> List[Cuenta]:
        threshold = datetime.utcnow() - timedelta(days=days)
        subquery = self.session.query(TransaccionModel.CuentaId).filter(TransaccionModel.Fecha >= threshold).distinct()
        models = self.session.query(CuentaModel).filter(CuentaModel.Id.notin_(subquery)).all()
        return [self._to_entity(m) for m in models]

    @staticmethod
    def _to_entity(model: CuentaModel) -> Cuenta:
        return Cuenta(
            id=model.Id,
            clabe=model.CLABE,
            saldo_cantidad=model.SaldoCantidad,
            saldo_moneda=model.SaldoMoneda,
            estado=model.Estado,
            usuario_id=model.UsuarioId,
            fecha_creacion=model.FechaCreacion,
            fecha_actualizacion=model.FechaActualizacion
        )


class TransaccionSQLRepository(TransaccionRepositoryPort):
    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, transaccion_id: int) -> Optional[Transaccion]:
        model = self.session.query(TransaccionModel).filter(TransaccionModel.Id == transaccion_id).first()
        return self._to_entity(model) if model else None

    def get_by_cuenta(self, cuenta_id: int, skip: int = 0, limit: int = 100) -> List[Transaccion]:
        models = self.session.query(TransaccionModel)\
            .filter(TransaccionModel.CuentaId == cuenta_id)\
            .order_by(TransaccionModel.Fecha.desc())\
            .offset(skip).limit(limit).all()
        return [self._to_entity(m) for m in models]

    def get_by_fechas(self, desde: datetime, hasta: datetime, skip: int = 0, limit: int = 100) -> List[Transaccion]:
        models = self.session.query(TransaccionModel)\
            .filter(and_(TransaccionModel.Fecha >= desde, TransaccionModel.Fecha <= hasta))\
            .order_by(TransaccionModel.Fecha.desc())\
            .offset(skip).limit(limit).all()
        return [self._to_entity(m) for m in models]

    def get_by_tipo(self, cuenta_id: int, tipo: str) -> List[Transaccion]:
        tipo_enum = None
        if tipo.lower() == 'deposito':
            tipo_enum = TipoTransaccion.Deposito
        elif tipo.lower() == 'retiro':
            tipo_enum = TipoTransaccion.Retiro
        elif tipo.lower() == 'transferencia':
            tipo_enum = TipoTransaccion.Transferencia
        else:
            return []
        models = self.session.query(TransaccionModel)\
            .filter(TransaccionModel.CuentaId == cuenta_id, TransaccionModel.Tipo == tipo_enum)\
            .order_by(TransaccionModel.Fecha.desc()).all()
        return [self._to_entity(m) for m in models]

    def get_by_concepto(self, cuenta_id: int, term: str) -> List[Transaccion]:
        models = self.session.query(TransaccionModel)\
            .filter(
                TransaccionModel.CuentaId == cuenta_id,
                TransaccionModel.Concepto.ilike(f"%{term}%")
            ).order_by(TransaccionModel.Fecha.desc()).all()
        return [self._to_entity(m) for m in models]

    def list(self, skip: int = 0, limit: int = 100) -> List[Transaccion]:
        models = self.session.query(TransaccionModel).offset(skip).limit(limit).all()
        return [self._to_entity(m) for m in models]

    def create(self, transaccion: Transaccion) -> Transaccion:
        db_model = TransaccionModel(
            CuentaId=transaccion.cuenta_id,
            Tipo=transaccion.tipo,
            MontoCantidad=transaccion.monto_cantidad,
            MontoMoneda=transaccion.monto_moneda,
            Fecha=transaccion.fecha or datetime.utcnow(),
            Concepto=transaccion.concepto
        )
        self.session.add(db_model)
        self.session.commit()
        self.session.refresh(db_model)
        return self._to_entity(db_model)

    def delete(self, transaccion_id: int) -> bool:
        db_model = self.session.query(TransaccionModel).filter(TransaccionModel.Id == transaccion_id).first()
        if not db_model:
            return False
        self.session.delete(db_model)
        self.session.commit()
        return True

    def get_summary_by_period(self, cuenta_id: int, desde: datetime, hasta: datetime) -> dict:
        total_depositos = self.session.query(func.sum(TransaccionModel.MontoCantidad)).filter(
            TransaccionModel.CuentaId == cuenta_id,
            TransaccionModel.Fecha.between(desde, hasta),
            TransaccionModel.Tipo == TipoTransaccion.Deposito
        ).scalar() or Decimal("0.0")

        total_retiros = self.session.query(func.sum(TransaccionModel.MontoCantidad)).filter(
            TransaccionModel.CuentaId == cuenta_id,
            TransaccionModel.Fecha.between(desde, hasta),
            TransaccionModel.Tipo == TipoTransaccion.Retiro
        ).scalar() or Decimal("0.0")

        total_transferencias_origen = self.session.query(func.sum(TransaccionModel.MontoCantidad)).filter(
            TransaccionModel.CuentaId == cuenta_id,
            TransaccionModel.Fecha.between(desde, hasta),
            TransaccionModel.Tipo == TipoTransaccion.Transferencia,
            TransaccionModel.Id.in_(
                self.session.query(TransferenciaModel.TransaccionOrigenId)
            )
        ).scalar() or Decimal("0.0")

        total_egresos = total_retiros + total_transferencias_origen
        total_ingresos = total_depositos

        return {
            "ingresos": total_ingresos,
            "egresos": total_egresos,
            "saldo_neto": total_ingresos - total_egresos
        }

    def get_transferencias_by_cuenta(self, cuenta_id: int, como_origen: bool = True) -> List[Transferencia]:
        if como_origen:
            models = self.session.query(TransferenciaModel).join(
                TransaccionModel, TransaccionModel.Id == TransferenciaModel.TransaccionOrigenId
            ).filter(TransaccionModel.CuentaId == cuenta_id).all()
        else:
            models = self.session.query(TransferenciaModel).join(
                TransaccionModel, TransaccionModel.Id == TransferenciaModel.TransaccionDestinoId
            ).filter(TransaccionModel.CuentaId == cuenta_id).all()
        return [self._transfer_entity(m) for m in models]

    def _transfer_entity(self, model: TransferenciaModel) -> Transferencia:
        return Transferencia(
            id=model.Id,
            transaccion_origen_id=model.TransaccionOrigenId,
            transaccion_destino_id=model.TransaccionDestinoId
        )

    @staticmethod
    def _to_entity(model: TransaccionModel) -> Transaccion:
        return Transaccion(
            id=model.Id,
            cuenta_id=model.CuentaId,
            monto_cantidad=model.MontoCantidad,
            monto_moneda=model.MontoMoneda,
            fecha=model.Fecha,
            tipo=model.Tipo,
            concepto=model.Concepto
        )


class DepositoSQLRepository(DepositoRepositoryPort):
    def __init__(self, session: Session):
        self.session = session

    def create(self, deposito: Deposito) -> Deposito:
        db_model = DepositoModel(
            Metodo=deposito.metodo,
            Referencia=deposito.referencia,
            TransaccionId=deposito.transaccion_id
        )
        self.session.add(db_model)
        self.session.commit()
        self.session.refresh(db_model)
        return deposito


class RetiroSQLRepository(RetiroRepositoryPort):
    def __init__(self, session: Session):
        self.session = session

    def create(self, retiro: Retiro) -> Retiro:
        db_model = RetiroModel(
            Tipo=retiro.tipo,
            TransaccionId=retiro.transaccion_id
        )
        self.session.add(db_model)
        self.session.commit()
        self.session.refresh(db_model)
        return retiro


class TransferenciaSQLRepository(TransferenciaRepositoryPort):
    def __init__(self, session: Session):
        self.session = session

    def create(self, transferencia: Transferencia) -> Transferencia:
        db_model = TransferenciaModel(
            TransaccionOrigenId=transferencia.transaccion_origen_id,
            TransaccionDestinoId=transferencia.transaccion_destino_id
        )
        self.session.add(db_model)
        self.session.commit()
        self.session.refresh(db_model)
        return Transferencia(
            id=db_model.Id,
            transaccion_origen_id=db_model.TransaccionOrigenId,
            transaccion_destino_id=db_model.TransaccionDestinoId
        )


class TarjetaSQLRepository:
    def __init__(self, session: Session, auth_client: AuthClient):
        self.session = session
        self.auth_client = auth_client

    def create(self, tarjeta: Tarjeta) -> Tarjeta:
        try:
            numero_encriptado = self.auth_client.encriptar(tarjeta.numero) if tarjeta.numero else None
            nip_encriptado = self.auth_client.encriptar(tarjeta.nip) if tarjeta.nip else None
        except Exception as e:
            raise ValueError(f"Fallo al encriptar datos de la tarjeta: {e}")

        if not numero_encriptado:
            raise ValueError("El número de tarjeta no pudo ser encriptado")
        if not nip_encriptado:
            raise ValueError("El NIP no pudo ser encriptado")

        db_model = TarjetaModel(
            Numero=numero_encriptado,
            FechaExpiracion=tarjeta.fecha_expiracion,
            NIP=nip_encriptado,
            Estado=tarjeta.estado,
            CuentaId=tarjeta.cuenta_id
        )
        self.session.add(db_model)
        self.session.commit()
        self.session.refresh(db_model)
        return self._to_entity(db_model)

    def update(self, tarjeta_id: int, data: dict) -> Optional[Tarjeta]:
        db_model = self.session.query(TarjetaModel).filter(TarjetaModel.Id == tarjeta_id).first()
        if not db_model:
            return None
        mapping = {
            'numero': 'Numero',
            'fecha_expiracion': 'FechaExpiracion',
            'nip': 'NIP',
            'estado': 'Estado',
            'cuenta_id': 'CuentaId'
        }
        for key, value in data.items():
            if key in mapping:
                if key in ('numero', 'nip') and value is not None:
                    value = self.auth_client.encriptar(value)
                setattr(db_model, mapping[key], value)
        self.session.commit()
        self.session.refresh(db_model)
        return self._to_entity(db_model)

    def get_by_id(self, tarjeta_id: int) -> Optional[Tarjeta]:
        model = self.session.query(TarjetaModel).filter(TarjetaModel.Id == tarjeta_id).first()
        return self._to_entity(model) if model else None

    def get_by_cuenta(self, cuenta_id: int) -> List[Tarjeta]:
        models = self.session.query(TarjetaModel).filter(TarjetaModel.CuentaId == cuenta_id).all()
        return [self._to_entity(m) for m in models]

    def delete(self, tarjeta_id: int) -> bool:
        db_model = self.session.query(TarjetaModel).filter(TarjetaModel.Id == tarjeta_id).first()
        if not db_model:
            return False
        self.session.delete(db_model)
        self.session.commit()
        return True

    @staticmethod
    def _to_entity(model: TarjetaModel) -> Tarjeta:
        return Tarjeta(
            id=model.Id,
            numero=model.Numero,  
            fecha_expiracion=model.FechaExpiracion,
            nip=model.NIP,        
            estado=model.Estado,
            cuenta_id=model.CuentaId,
            fecha_creacion=model.FechaCreacion,
            fecha_actualizacion=model.FechaActualizacion
        )

class TokenSQLRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_by_usuario(self, usuario_id: int) -> List[Token]:
        models = self.session.query(TokenModel).filter(TokenModel.UsuarioId == usuario_id).all()
        return [self._to_entity(m) for m in models]

    def get_by_activo(self, token_activo: str) -> Optional[Token]:
        model = self.session.query(TokenModel).filter(TokenModel.TokenActivo == token_activo).first()
        return self._to_entity(model) if model else None

    def update(self, token_id: int, data: dict) -> Optional[Token]:
        db_model = self.session.query(TokenModel).filter(TokenModel.Id == token_id).first()
        if not db_model:
            return None
        mapping = {
            'revocado': 'Revocado',
            'Revocado': 'Revocado',
            'token_activo': 'TokenActivo',
            'refresh_token': 'RefreshToken',
            'expiracion': 'Expiracion',
            'dispositivo': 'Dispositivo',
            'usuario_id': 'UsuarioId'
        }
        for key, value in data.items():
            if key in mapping:
                setattr(db_model, mapping[key], value)
        self.session.commit()
        self.session.refresh(db_model)
        return self._to_entity(db_model)

    @staticmethod
    def _to_entity(model: TokenModel) -> Token:
        return Token(
            id=model.Id,
            token_activo=model.TokenActivo,
            refresh_token=model.RefreshToken,
            expiracion=model.Expiracion,
            revocado=model.Revocado,
            fecha_creacion=model.FechaCreacion,
            dispositivo=model.Dispositivo,
            usuario_id=model.UsuarioId
        )

class RetiroSinTarjetaSQLRepository:
    def __init__(self, session: Session, auth_client: AuthClient):
        self.session = session
        self.auth_client = auth_client

    def create(self, solicitud) -> RetiroSinTarjetaModel:
        codigo_encriptado = self.auth_client.encriptar(solicitud.codigo)
        db_model = RetiroSinTarjetaModel(
            Codigo=codigo_encriptado,
            UsuarioId=solicitud.usuario_id,
            CuentaId=solicitud.cuenta_id,
            MontoCantidad=solicitud.monto_cantidad,
            MontoMoneda=solicitud.monto_moneda,
            FechaExpiracion=solicitud.fecha_expiracion
        )
        self.session.add(db_model)
        self.session.commit()
        self.session.refresh(db_model)
        return db_model

    def get_by_codigo(self, codigo: str) -> Optional[RetiroSinTarjetaModel]:
        codigo_encriptado = self.auth_client.encriptar(codigo)
        ahora = datetime.utcnow()
        return self.session.query(RetiroSinTarjetaModel).filter(
            RetiroSinTarjetaModel.Codigo == codigo_encriptado,
            RetiroSinTarjetaModel.Usado == False,
            RetiroSinTarjetaModel.FechaExpiracion > ahora
        ).first()

    def marcar_usado(self, solicitud_id: int, transaccion_id: int) -> None:
        db_model = self.session.query(RetiroSinTarjetaModel).filter_by(Id=solicitud_id).first()
        if db_model:
            db_model.Usado = True
            db_model.TransaccionId = transaccion_id
            self.session.commit()

    def get_by_id(self, solicitud_id: int) -> Optional[RetiroSinTarjetaModel]:
        return self.session.query(RetiroSinTarjetaModel).filter_by(Id=solicitud_id).first()