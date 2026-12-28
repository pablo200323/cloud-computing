from pathlib import Path

import psycopg

from app.config import Settings

SQL_FOLDER = Path(__file__).parent.parent / "sql"


def migrate(database_url: str, folder: Path) -> None:
    with psycopg.connect(database_url, autocommit=True) as connection:
        # A second migration waits here until the first one disconnects
        connection.execute("SELECT pg_advisory_lock(1)")

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS migraciones (
                nombre text PRIMARY KEY,
                aplicada_en timestamptz NOT NULL DEFAULT now()
            )
            """
        )

        rows = connection.execute("SELECT nombre FROM migraciones")
        applied = {name for (name,) in rows}
        pending = sorted(
            file for file in folder.glob("*.sql") if file.name not in applied
        )
        if pending and pending[0].name < max(applied, default=""):
            raise RuntimeError(
                f"{pending[0].name} goes before a migration already applied"
            )

        for file in pending:
            # If the file fails, nothing from it is kept or recorded
            with connection.transaction():
                connection.execute(file.read_text())
                connection.execute(
                    "INSERT INTO migraciones (nombre) VALUES (%s)",
                    [file.name],
                )
            print(f"Applied {file.name}")


if __name__ == "__main__":
    migrate(Settings().database_url, SQL_FOLDER)
