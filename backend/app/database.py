import os
from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./arcane_vault.db")
engine = create_engine(
    DATABASE_URL,
    connect_args=(
        {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
    ),
)


@event.listens_for(engine, "connect")
def configure_sqlite(dbapi_connection, _connection_record):
    """Apply the safety settings SQLite does not enable by default."""
    if DATABASE_URL.startswith("sqlite"):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA busy_timeout=5000")
        cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def migrate_legacy_schema():
    """Small additive migration for volumes created before 0.4.0."""
    if engine.dialect.name != "sqlite":
        return
    additions = {
        "card_cache": {
            "oracle_id": "VARCHAR",
            "image_small": "VARCHAR",
            "mana_value": "FLOAT",
            "color_identity": "JSON NOT NULL DEFAULT '[]'",
            "keywords": "JSON NOT NULL DEFAULT '[]'",
            "set_code": "VARCHAR",
            "rarity": "VARCHAR",
            "collector_number": "VARCHAR",
        },
        "decks": {
            "intent": "VARCHAR NOT NULL DEFAULT 'casual'",
            "strategy": "VARCHAR",
            "win_condition": "TEXT",
        },
    }
    with engine.begin() as connection:
        inspector = inspect(connection)
        for table, columns in additions.items():
            if table not in inspector.get_table_names():
                continue
            existing = {column["name"] for column in inspector.get_columns(table)}
            for name, definition in columns.items():
                if name not in existing:
                    connection.execute(
                        text(f"ALTER TABLE {table} ADD COLUMN {name} {definition}")
                    )


def session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
