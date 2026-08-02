from sqlalchemy import Column, Integer, String, DateTime, Boolean, Numeric, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .database import Base
from src.domain.common.enums import EstadoCuenta, EstadoTarjeta, TipoTransaccion, TipoRetiro, MetodoDeposito

class UsuarioModel(Base):
    __tablename__ = "Usuarios"

    Id = Column(Integer, primary_key=True, autoincrement=True)
    Nombres = Column(String(100), nullable=False)
    ApellidoPaterno = Column(String(100), nullable=False)
    ApellidoMaterno = Column(String(100), nullable=True)
    Contrasena = Column(String(255), nullable=False)
    Correo = Column(String(150), unique=True, nullable=False)
    Telefono = Column(String(20), nullable=True)
    FotoPerfil = Column(String(255), nullable=True)
    Activo = Column(Boolean, nullable=False, default=True)
    FechaCreacion = Column(DateTime, nullable=False, server_default=func.now())
    FechaActualizacion = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())
    CodigoRetiro = Column(String(255), unique=True, nullable=True)

    cuentas = relationship("CuentaModel", back_populates="usuario", cascade="all, delete-orphan")
    tokens = relationship("TokenModel", back_populates="usuario")
    retiros_sin_tarjeta = relationship("RetiroSinTarjetaModel", back_populates="usuario", cascade="all, delete-orphan")

class CuentaModel(Base):
    __tablename__ = "Cuentas"

    Id = Column(Integer, primary_key=True, autoincrement=True)
    CLABE = Column(String(18), unique=True, nullable=False)
    SaldoCantidad = Column(Numeric(18, 4), nullable=False)
    SaldoMoneda = Column(String(10), nullable=False, default="MXN")
    Estado = Column(SQLEnum(EstadoCuenta), nullable=False, default="Activa")
    UsuarioId = Column(Integer, ForeignKey("Usuarios.Id"), nullable=False)
    FechaCreacion = Column(DateTime, nullable=False, server_default=func.now())
    FechaActualizacion = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    usuario = relationship("UsuarioModel", back_populates="cuentas")
    tarjetas = relationship("TarjetaModel", back_populates="cuenta")
    transacciones = relationship("TransaccionModel", back_populates="cuenta")

class TarjetaModel(Base):
    __tablename__ = "Tarjetas"

    Id = Column(Integer, primary_key=True, autoincrement=True)
    Numero = Column(String(255), unique=True, nullable=False)
    FechaExpiracion = Column(DateTime, nullable=False)
    NIP = Column(String(255), nullable=False)
    Estado = Column(SQLEnum(EstadoTarjeta), nullable=False, default="Activa")
    CuentaId = Column(Integer, ForeignKey("Cuentas.Id"), nullable=False)
    FechaCreacion = Column(DateTime, nullable=False, server_default=func.now())
    FechaActualizacion = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    cuenta = relationship("CuentaModel", back_populates="tarjetas")

class TransaccionModel(Base):
    __tablename__ = "Transacciones"

    Id = Column(Integer, primary_key=True, autoincrement=True)
    CuentaId = Column(Integer, ForeignKey("Cuentas.Id"), nullable=False)
    Tipo = Column(SQLEnum(TipoTransaccion), nullable=False)
    MontoCantidad = Column(Numeric(18, 4), nullable=False)
    MontoMoneda = Column(String(10), nullable=False, default="MXN")
    Fecha = Column(DateTime, nullable=False, server_default=func.now())
    Concepto = Column(String(255), nullable=True)

    cuenta = relationship("CuentaModel", back_populates="transacciones")
    deposito = relationship("DepositoModel", back_populates="transaccion", uselist=False)
    retiro = relationship("RetiroModel", back_populates="transaccion", uselist=False)
    transferencia_origen = relationship(
        "TransferenciaModel",
        foreign_keys="TransferenciaModel.TransaccionOrigenId",
        back_populates="transaccion_origen"
    )
    transferencia_destino = relationship(
        "TransferenciaModel",
        foreign_keys="TransferenciaModel.TransaccionDestinoId",
        back_populates="transaccion_destino"
    )

class DepositoModel(Base):
    __tablename__ = "Depositos"

    Id = Column(Integer, primary_key=True, autoincrement=True)
    Metodo = Column(SQLEnum(MetodoDeposito), nullable=False)
    Referencia = Column(String(100), nullable=True)
    TransaccionId = Column(Integer, ForeignKey("Transacciones.Id"), unique=True, nullable=False)

    transaccion = relationship("TransaccionModel", back_populates="deposito")

class RetiroModel(Base):
    __tablename__ = "Retiros"

    Id = Column(Integer, primary_key=True, autoincrement=True)
    Tipo = Column(SQLEnum(TipoRetiro), nullable=False)
    TransaccionId = Column(Integer, ForeignKey("Transacciones.Id"), unique=True, nullable=False)

    transaccion = relationship("TransaccionModel", back_populates="retiro")


class TransferenciaModel(Base):
    __tablename__ = "Transferencias"

    Id = Column(Integer, primary_key=True, autoincrement=True)
    TransaccionOrigenId = Column(Integer, ForeignKey("Transacciones.Id"), unique=True, nullable=False)
    TransaccionDestinoId = Column(Integer, ForeignKey("Transacciones.Id"), unique=True, nullable=False)

    transaccion_origen = relationship(
        "TransaccionModel",
        foreign_keys=[TransaccionOrigenId],
        back_populates="transferencia_origen"
    )
    transaccion_destino = relationship(
        "TransaccionModel",
        foreign_keys=[TransaccionDestinoId],
        back_populates="transferencia_destino"
    )

class TokenModel(Base):
    __tablename__ = "Tokens"
    
    Id = Column(Integer, primary_key=True, autoincrement=True)
    TokenActivo = Column(String, unique=True, nullable=False)
    RefreshToken = Column(String, unique=True, nullable=False)
    Expiracion = Column(DateTime(timezone=True), nullable=False)
    Revocado = Column(Boolean, nullable=False, default=False)
    FechaCreacion = Column(DateTime, nullable=False, server_default=func.now())
    Dispositivo = Column(String(100), nullable=False)
    UsuarioId = Column(Integer, ForeignKey("Usuarios.Id"), nullable=False)

    usuario = relationship("UsuarioModel", back_populates="tokens")

class RetiroSinTarjetaModel(Base):
    __tablename__ = "RetirosSinTarjeta"

    Id = Column(Integer, primary_key=True, autoincrement=True)
    Codigo = Column(String(255), unique=True, nullable=False, index=True)
    UsuarioId = Column(Integer, ForeignKey("Usuarios.Id"), nullable=False)
    CuentaId = Column(Integer, ForeignKey("Cuentas.Id"), nullable=False)
    MontoCantidad = Column(Numeric(18, 4), nullable=False)
    MontoMoneda = Column(String(10), nullable=False, default="MXN")
    FechaCreacion = Column(DateTime, nullable=False, server_default=func.now())
    FechaExpiracion = Column(DateTime, nullable=False)
    Usado = Column(Boolean, nullable=False, default=False)
    TransaccionId = Column(Integer, ForeignKey("Transacciones.Id"), nullable=True)

    usuario = relationship("UsuarioModel", back_populates="retiros_sin_tarjeta")
    cuenta = relationship("CuentaModel")
    transaccion = relationship("TransaccionModel")