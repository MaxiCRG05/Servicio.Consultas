from fastapi import FastAPI
from src.adapters.inbound.api.v1.routers.usuarios import router as usuarios_router
from src.adapters.inbound.api.v1.routers.cuentas import router as cuentas_router
from src.adapters.inbound.api.v1.routers.transacciones import router as transacciones_router
from src.adapters.inbound.api.v1.routers.tarjetas import router as tarjetas_router  # <-- Agregar
from src.adapters.inbound.api.v1.routers.tokens import router as tokens_router
from src.adapters.inbound.api.v1.routers.consultas import router as consultas_router
from src.adapters.inbound.api.v1.routers.tarjetas import router as tarjetas_router
from src.adapters.inbound.api.v1.routers.retiro_sin_tarjeta import router as retiro_sin_tarjeta_router

app = FastAPI(title="Servicio de Consultas", version="1.0.0")

app.include_router(usuarios_router, prefix="/api/v1")
app.include_router(cuentas_router, prefix="/api/v1")
app.include_router(transacciones_router, prefix="/api/v1")
app.include_router(tarjetas_router, prefix="/api/v1")
app.include_router(tokens_router, prefix="/api/v1")
app.include_router(consultas_router, prefix="/api/v1")
app.include_router(tarjetas_router, prefix="/api/v1")
app.include_router(retiro_sin_tarjeta_router, prefix="/api/v1")

@app.get("/health")
def health_check():
    return {"status": "ok", "service": "consultas"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8082)