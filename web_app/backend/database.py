import time

from sqlalchemy import create_engine, event, exc
from sqlalchemy.orm import declarative_base, sessionmaker

from config import BACKEND_DIR, settings


def _normalize_database_url(raw_url: str | None) -> str:
    url = (raw_url or "").strip()
    if url.lower().startswith("psql "):
        url = url[5:].strip()
    if len(url) >= 2 and url[0] == url[-1] and url[0] in ('"', "'"):
        url = url[1:-1].strip()
    if not url:
        return f"sqlite:///{(BACKEND_DIR / 'mindwatch.db').as_posix()}"
    if url.startswith("<") or "your " in url.lower() and "://" not in url:
        raise RuntimeError(
            "DATABASE_URL is still set to a placeholder string. "
            "Set DATABASE_URL in Render Environment Variables to your actual Neon postgresql://... URL."
        )
    if url.startswith("sqlite:///./"):
        relative_path = url.removeprefix("sqlite:///./")
        database_path = (BACKEND_DIR / relative_path).resolve()
        database_path.parent.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{database_path.as_posix()}"
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url.removeprefix("postgres://")
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url.removeprefix("postgresql://")
    if url.startswith("postgresql+psycopg2://"):
        return "postgresql+psycopg://" + url.removeprefix("postgresql+psycopg2://")
    return url


DATABASE_URL = _normalize_database_url(settings.DATABASE_URL)

connect_args = {}
engine_kwargs = {}
if DATABASE_URL.startswith("sqlite"):
    connect_args = {
        "check_same_thread": False,
        "timeout": 30.0,
    }
else:
    engine_kwargs = {
        "pool_recycle": 240,
        "pool_size": 10,
        "max_overflow": 10,
    }

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    **engine_kwargs,
)

if DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL;")
        cursor.execute("PRAGMA busy_timeout=30000;")
        cursor.execute("PRAGMA synchronous=NORMAL;")
        cursor.close()
else:
    @event.listens_for(engine, "checkin")
    def _record_checkin(dbapi_connection, connection_record):
        connection_record.info["last_checkin"] = time.monotonic()

    @event.listens_for(engine, "checkout")
    def _ping_if_idle(dbapi_connection, connection_record, connection_proxy):
        last = connection_record.info.get("last_checkin")
        if last is None or (time.monotonic() - last) < 60.0:
            return
        cursor = dbapi_connection.cursor()
        try:
            cursor.execute("SELECT 1")
        except Exception as err:
            raise exc.DisconnectionError() from err
        finally:
            cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, expire_on_commit=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
