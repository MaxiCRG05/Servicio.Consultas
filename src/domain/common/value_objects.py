from dataclasses import dataclass
from typing import Optional

@dataclass(frozen=True)
class Moneda:
    codigo: str

    def __post_init__(self):
        if self.codigo not in ["MXN", "USD", "EUR"]:
            raise ValueError(f"Moneda no soportada: {self.codigo}")

@dataclass(frozen=True)
class CLABE:
    valor: str

    def __post_init__(self):
        if len(self.valor) != 18 or not self.valor.isdigit():
            raise ValueError("CLABE debe tener 18 dígitos numéricos")