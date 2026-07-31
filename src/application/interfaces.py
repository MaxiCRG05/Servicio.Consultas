from abc import ABC, abstractmethod
from typing import List, Optional
from datetime import datetime
from decimal import Decimal
from src.domain.usuarios.entities import Usuario
from src.domain.cuentas.entities import Cuenta
from src.domain.transacciones.entities import Transaccion, Deposito, Retiro, Transferencia

class UsuarioRepositoryPort(ABC):
    @abstractmethod
    def get_by_id(self, usuario_id: int) -> Optional[Usuario]:
        pass

    @abstractmethod
    def get_by_correo(self, correo: str) -> Optional[Usuario]:
        pass

    @abstractmethod
    def list(self, skip: int = 0, limit: int = 100) -> List[Usuario]:
        pass

    @abstractmethod
    def create(self, usuario: Usuario) -> Usuario:
        pass

    @abstractmethod
    def update(self, usuario_id: int, data: dict) -> Optional[Usuario]:
        pass

    @abstractmethod
    def delete(self, usuario_id: int) -> bool:
        pass

    @abstractmethod
    def search_by_name(self, term: str) -> List[Usuario]:
        pass

    @abstractmethod
    def get_with_cuentas(self, usuario_id: int) -> Optional[Usuario]:
        pass

class CuentaRepositoryPort(ABC):
    @abstractmethod
    def get_by_id(self, cuenta_id: int) -> Optional[Cuenta]:
        pass

    @abstractmethod
    def get_by_usuario(self, usuario_id: int) -> List[Cuenta]:
        pass

    @abstractmethod
    def get_by_clabe(self, clabe: str) -> Optional[Cuenta]:
        pass

    @abstractmethod
    def list(self, skip: int = 0, limit: int = 100) -> List[Cuenta]:
        pass

    @abstractmethod
    def create(self, cuenta: Cuenta) -> Cuenta:
        pass

    @abstractmethod
    def update(self, cuenta_id: int, data: dict) -> Optional[Cuenta]:
        pass

    @abstractmethod
    def delete(self, cuenta_id: int) -> bool:
        pass

    @abstractmethod
    def filter_by_saldo(self, min_saldo: Optional[Decimal] = None, max_saldo: Optional[Decimal] = None) -> List[Cuenta]:
        pass

    @abstractmethod
    def get_top_saldo(self, top_n: int = 10) -> List[Cuenta]:
        pass

    @abstractmethod
    def get_inactive(self, days: int = 30) -> List[Cuenta]:
        pass

class TransaccionRepositoryPort(ABC):
    @abstractmethod
    def get_by_id(self, transaccion_id: int) -> Optional[Transaccion]:
        pass

    @abstractmethod
    def get_by_cuenta(self, cuenta_id: int, skip: int = 0, limit: int = 100) -> List[Transaccion]:
        pass

    @abstractmethod
    def get_by_fechas(self, desde: datetime, hasta: datetime, skip: int = 0, limit: int = 100) -> List[Transaccion]:
        pass

    @abstractmethod
    def get_by_tipo(self, cuenta_id: int, tipo: str) -> List[Transaccion]:
        pass

    @abstractmethod
    def get_by_concepto(self, cuenta_id: int, term: str) -> List[Transaccion]:
        pass

    @abstractmethod
    def list(self, skip: int = 0, limit: int = 100) -> List[Transaccion]:
        pass

    @abstractmethod
    def create(self, transaccion: Transaccion) -> Transaccion:
        pass

    @abstractmethod
    def delete(self, transaccion_id: int) -> bool:
        pass

    @abstractmethod
    def get_summary_by_period(self, cuenta_id: int, desde: datetime, hasta: datetime) -> dict:
        pass

    @abstractmethod
    def get_transferencias_by_cuenta(self, cuenta_id: int, como_origen: bool = True) -> List[Transferencia]:
        pass

class DepositoRepositoryPort(ABC):
    @abstractmethod
    def create(self, deposito: Deposito) -> Deposito:
        pass

class RetiroRepositoryPort(ABC):
    @abstractmethod
    def create(self, retiro: Retiro) -> Retiro:
        pass

class TransferenciaRepositoryPort(ABC):
    @abstractmethod
    def create(self, transferencia: Transferencia) -> Transferencia:
        pass