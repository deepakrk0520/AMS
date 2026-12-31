"""Alembic runs this file for every command."""

from logging.config import fileConfig

from alembic import context

import ams.main  # noqa: F401  (loads all models)
from ams.database import Base, engine

fileConfig(context.config.config_file_name, disable_existing_loggers=False)

with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
