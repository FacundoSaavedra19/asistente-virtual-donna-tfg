import sqlite3
from datetime import datetime
from pathlib import Path

SCHEMA_COMANDO = """
CREATE TABLE IF NOT EXISTS comando (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL UNIQUE,
    descripcion TEXT,
    requiere_internet INTEGER NOT NULL DEFAULT 0,
    activo INTEGER NOT NULL DEFAULT 1
)
"""

SCHEMA_INTERACCION = """
CREATE TABLE IF NOT EXISTS interaccion (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha_hora TEXT NOT NULL,
    idioma TEXT NOT NULL,
    pregunta TEXT NOT NULL,
    respuesta TEXT NOT NULL,
    comando_id INTEGER REFERENCES comando(id),
    archivo_audio TEXT,
    t_transcripcion_ms INTEGER,
    t_sintesis_ms INTEGER,
    t_total_ms INTEGER NOT NULL,
    estado TEXT NOT NULL,
    mensaje_error TEXT
)
"""


class History:
    """Stores every interaction in a local SQLite database."""

    def __init__(self, db_path, commands=()):
        self.db_path = Path(db_path)
        self._execute(SCHEMA_COMANDO)
        self._execute(SCHEMA_INTERACCION)
        for name, description, needs_internet in commands:
            # Inserts the command, or updates it if it already exists (same id).
            self._execute(
                "INSERT INTO comando (nombre, descripcion, requiere_internet) "
                "VALUES (?, ?, ?) ON CONFLICT(nombre) DO UPDATE SET "
                "descripcion = excluded.descripcion, "
                "requiere_internet = excluded.requiere_internet",
                (name, description, int(needs_internet)),
            )

    def _execute(self, sql, params=()):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            with conn:
                return conn.execute(sql, params).fetchall()
        finally:
            conn.close()

    def command_id(self, name):
        """Id of the command in the comando table, or None if it is not there."""
        if not name:
            return None
        rows = self._execute("SELECT id FROM comando WHERE nombre = ?", (name,))
        return rows[0]["id"] if rows else None

    def add(self, question, answer, audio_file, t_stt_ms, t_tts_ms, t_total_ms,
            command=None, language="es", status="ok", error=None):
        self._execute(
            "INSERT INTO interaccion (fecha_hora, idioma, pregunta, respuesta, "
            "comando_id, archivo_audio, t_transcripcion_ms, t_sintesis_ms, "
            "t_total_ms, estado, mensaje_error) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (datetime.now().isoformat(timespec="seconds"), language, question,
             answer, self.command_id(command), audio_file, t_stt_ms, t_tts_ms,
             t_total_ms, status, error),
        )

    def latest(self, limit=20):
        rows = self._execute(
            "SELECT i.*, c.nombre AS comando FROM interaccion i "
            "LEFT JOIN comando c ON c.id = i.comando_id "
            "ORDER BY i.id DESC LIMIT ?",
            (limit,),
        )
        return [dict(row) for row in rows]