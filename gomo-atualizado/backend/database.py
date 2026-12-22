import os
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

DATA_DIR = Path(os.getenv("AUTHLAB_DATA_DIR", "data")).resolve()
DATA_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
DATABASE_URL = f"sqlite:///{DATA_DIR / 'authlab.db'}"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False, "timeout": 20})
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
Base = declarative_base()


def get_db():
    with SessionLocal() as db:
        yield db
