"""Aplica as migrations pendentes do Alembic ao iniciar o programa.

Funciona tanto rodando o código quanto no executável do PyInstaller: as migrations
são empacotadas em database/migrations (ver deploy/delivery_labels.spec).
"""
import msvcrt
import os
import shutil
from datetime import datetime
from typing import Optional

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory

from database.config import DATABASE_URL, engine

MIGRATIONS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "migrations")


def _alembic_config() -> Config:
    """Config do Alembic sem alembic.ini: usa a mesma URL do programa."""
    config = Config()
    config.set_main_option("script_location", MIGRATIONS_DIR)
    config.set_main_option("sqlalchemy.url", DATABASE_URL)
    return config


def _current_revision() -> Optional[str]:
    with engine.connect() as connection:
        return MigrationContext.configure(connection).get_current_revision()


def _head_revision(config: Config) -> str:
    return ScriptDirectory.from_config(config).get_current_head()


def _backup_database(db_path: str) -> None:
    """Copia o banco antes de migrar (ex.: delivery_labels.db.bak_20261204_101500)."""
    if os.path.exists(db_path):
        shutil.copy2(db_path, f"{db_path}.bak_{datetime.now():%Y%m%d_%H%M%S}")


def upgrade_database() -> bool:
    """Aplica as migrations pendentes. Retorna True se alguma foi aplicada.

    Várias pessoas podem abrir o programa ao mesmo tempo no servidor: uma trava de
    arquivo ao lado do banco garante que só uma instância migra; as outras esperam
    e, ao conseguir a trava, encontram o banco já atualizado.
    """
    config = _alembic_config()
    head = _head_revision(config)
    if _current_revision() == head:
        return False

    db_path = os.path.abspath(engine.url.database)
    with open(f"{db_path}.migration.lock", "a+") as lock_file:
        lock_file.seek(0)
        # Bloqueia até ~10s (o msvcrt tenta 10 vezes, 1 por segundo) e depois lança OSError
        msvcrt.locking(lock_file.fileno(), msvcrt.LK_LOCK, 1)
        try:
            if _current_revision() == head:  # outra instância já migrou
                return False
            _backup_database(db_path)
            command.upgrade(config, "head")
            return True
        finally:
            lock_file.seek(0)
            msvcrt.locking(lock_file.fileno(), msvcrt.LK_UNLCK, 1)
