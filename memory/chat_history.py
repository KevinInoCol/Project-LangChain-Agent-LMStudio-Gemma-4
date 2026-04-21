"""
Histórico de Conversación (PostgreSQL / Supabase).

Encapsula:
  - Lectura de credenciales de DB desde .env
  - Construcción de DATABASE_URL
  - Creación idempotente de la tabla `chat_history`
  - Acceso por session_id mediante `get_session_history(...)`

Uso desde el agente:

    from memory.chat_history import get_session_history

    history = get_session_history(session_id)
    history.add_user_message("hola")
    history.add_ai_message("¡hola! ¿en qué te ayudo?")
    mensajes_previos = history.messages
"""

import os
from urllib.parse import quote_plus

import psycopg
from langchain_postgres import PostgresChatMessageHistory

# ============================================
# CONFIGURACIÓN DE BASE DE DATOS
# ============================================
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "postgres")

if not all([DB_USER, DB_PASSWORD, DB_HOST]):
    raise ValueError(
        "❌ Faltan variables de base de datos en .env\n"
        "Requeridas: DB_USER, DB_PASSWORD, DB_HOST"
    )

DATABASE_URL = (
    f"postgresql://{DB_USER}:{quote_plus(DB_PASSWORD)}"
    f"@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)
TABLE_NAME = "chat_history"

print(f"🔌 Conectando como: {DB_USER}@{DB_HOST}:{DB_PORT}/{DB_NAME}")


def _crear_tabla_historial() -> None:
    """Crea la tabla `chat_history` si no existe. Idempotente."""
    try:
        sync_connection = psycopg.connect(DATABASE_URL)
        PostgresChatMessageHistory.create_tables(sync_connection, TABLE_NAME)
        sync_connection.close()
    except Exception as e:
        print(f"⚠️ Nota sobre tabla: {e}")


# Se ejecuta una sola vez al importar el módulo.
_crear_tabla_historial()


def get_session_history(session_id: str) -> PostgresChatMessageHistory:
    """
    Devuelve el historial persistente para una sesión.

    Cada llamada abre una conexión nueva; el objeto la cierra al destruirse,
    por lo que el caller no necesita gestionarla.
    """
    sync_connection = psycopg.connect(DATABASE_URL)
    return PostgresChatMessageHistory(
        TABLE_NAME,
        session_id,
        sync_connection=sync_connection,
    )
