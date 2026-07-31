from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Dict, Any, List

from src.adapters.outbound.database import get_db
from src.adapters.outbound.repository import CuentaSQLRepository, TransaccionSQLRepository
from src.adapters.outbound.models import TransferenciaModel
from src.application.consulta_service import CuentaService
from src.domain.cuentas.exceptions import CuentaNotFoundError
from src.domain.common.enums import TipoTransaccion
from src.adapters.inbound.api.v1.schemas import MovimientoResponse

router = APIRouter(prefix="/consultas", tags=["Consultas"])

class ConsultaRequest(BaseModel):
    tipoConsulta: str
    parametros: Dict[str, Any]

@router.post("")
def realizar_consulta(request: ConsultaRequest, db: Session = Depends(get_db)):
    if request.tipoConsulta == "SALDO_CUENTA":
        cuenta_id = request.parametros.get("cuentaId")
        if not cuenta_id:
            raise HTTPException(status_code=400, detail="Falta el parámetro cuentaId")
        
        cuenta_repo = CuentaSQLRepository(db)
        service = CuentaService(cuenta_repo, None, None, None, None)
        
        try:
            saldo = service.obtener_saldo(cuenta_id)
            cuenta = service.obtener_por_id(cuenta_id)
            return {
                "exito": True,
                "codigo": "200",
                "mensaje": "Consulta exitosa",
                "datos": {
                    "CuentaId": cuenta_id,
                    "Saldo": saldo,
                    "Moneda": cuenta.saldo_moneda
                }
            }
        except CuentaNotFoundError:
            raise HTTPException(status_code=404, detail="Cuenta no encontrada")

    elif request.tipoConsulta == "MOVIMIENTOS":
        cuenta_id = request.parametros.get("cuentaId")
        if not cuenta_id:
            raise HTTPException(status_code=400, detail="Falta el parámetro cuentaId")
        
        trans_repo = TransaccionSQLRepository(db)
        transacciones = trans_repo.get_by_cuenta(cuenta_id, skip=0, limit=1000)  # Ajustar límite según necesidad
        
        movimientos = []
        for t in transacciones:
            tipo_mov = ""
            if t.tipo == TipoTransaccion.Deposito:
                tipo_mov = "INGRESO"
            elif t.tipo == TipoTransaccion.Retiro:
                tipo_mov = "EGRESO"
            elif t.tipo == TipoTransaccion.Transferencia:
                es_origen = db.query(TransferenciaModel).filter(
                    TransferenciaModel.TransaccionOrigenId == t.id
                ).first()
                es_destino = db.query(TransferenciaModel).filter(
                    TransferenciaModel.TransaccionDestinoId == t.id
                ).first()
                if es_origen:
                    tipo_mov = "EGRESO"
                elif es_destino:
                    tipo_mov = "INGRESO"
                else:
                    tipo_mov = "EGRESO"
            else:
                tipo_mov = "EGRESO"
            
            mov = {
                "movimientoId": t.id,
                "cuentaId": t.cuenta_id,
                "descripcion": t.concepto or "Movimiento",
                "monto": t.monto_cantidad,
                "moneda": t.monto_moneda,
                "tipoMovimiento": tipo_mov,
                "fecha": t.fecha.isoformat(),
                "saldoPosterior": None 
            }
            movimientos.append(mov)
        
        return {
            "exito": True,
            "codigo": "200",
            "mensaje": "Consulta exitosa",
            "datos": {
                "movimientos": movimientos
            }
        }
    
    else:
        raise HTTPException(status_code=400, detail=f"Tipo de consulta no soportado: {request.tipoConsulta}")