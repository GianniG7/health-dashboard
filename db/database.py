from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker, scoped_session, declarative_base

from config import DB_PATH

engine = create_engine(f"sqlite:///{DB_PATH}", echo=False)

@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()

SessionLocal = scoped_session(sessionmaker(bind=engine))
Base = declarative_base()


def init_db():
    from db.models import User, HeartRate, HRV, Stress, BodyBattery, SleepSession, SleepStage, DailyStats
    Base.metadata.create_all(bind=engine)
    # Migrate: add missing columns for schema changes
    with engine.connect() as conn:
        for col_spec in [
            ("daily_stats", "vo2_max", "FLOAT"),
            ("users", "data_source", "VARCHAR DEFAULT 'garmin'"),
            ("users", "oura_token", "TEXT"),
            ("users", "whoop_email", "VARCHAR"),
            ("users", "whoop_password_encrypted", "TEXT"),
        ]:
            table, col, col_type = col_spec
            try:
                conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col} {col_type}"))
                conn.commit()
            except Exception:
                conn.rollback()


def get_session():
    return SessionLocal()
