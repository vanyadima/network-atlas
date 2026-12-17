"""Подключение к базе данных."""
import os
from sqlalchemy import URL, create_engine
from sqlalchemy.orm import sessionmaker

url = os.getenv("DATABASE_URL") or URL.create(
    "postgresql+psycopg", "atlas", os.getenv("DB_PASSWORD"), os.getenv("DB_HOST", "db"), int(os.getenv("DB_PORT", "5432")), "atlas")
engine = create_engine(url, pool_pre_ping=True)
Session = sessionmaker(engine, expire_on_commit=False)
