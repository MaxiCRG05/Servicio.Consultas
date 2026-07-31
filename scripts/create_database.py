import sys
import os
import argparse
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core.config import settings
from sqlalchemy import create_engine, text

def drop_database(db_name: str):
    """
    Elimina la base de datos especificada forzando el cierre de conexiones activas.
    """
    
    default_url = settings.DATABASE_URL.replace(f"/{settings.DB_NAME}", "/postgres")
    engine = create_engine(default_url, isolation_level="AUTOCOMMIT")

    with engine.connect() as conn:
        conn.execute(text(f"""
            SELECT pg_terminate_backend(pid)
            FROM pg_stat_activity
            WHERE datname = '{db_name}'
        """))
        print(f"Conexiones a '{db_name}' terminadas.")

        conn.execute(text(f'DROP DATABASE IF EXISTS "{db_name}"'))
        print(f"Base de datos '{db_name}' eliminada (si existía).")


def create_database(db_name: str):
    """
    Crea la base de datos especificada.
    """
    default_url = settings.DATABASE_URL.replace(f"/{settings.DB_NAME}", "/postgres")
    engine = create_engine(default_url, isolation_level="AUTOCOMMIT")

    with engine.connect() as conn:
        conn.execute(text(f'CREATE DATABASE "{db_name}"'))
        print(f"Base de datos '{db_name}' creada exitosamente.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Crea o elimina bases de datos para el servicio de consultas."
    )
    parser.add_argument(
        "--test",
        action="store_true",
        help="Usar la base de datos de pruebas (BancoAOS_test) en lugar de la principal."
    )
    args = parser.parse_args()

    db_name = "BancoAOS_test" if args.test else settings.DB_NAME

    respuesta = input(f"¿Deseas eliminar y recrear la base de datos '{db_name}'? (s/N): ")
    if respuesta.lower() == 's':
        drop_database(db_name)
        create_database(db_name)
        print("¡Proceso completado!")
    else:
        print("Operación cancelada.")