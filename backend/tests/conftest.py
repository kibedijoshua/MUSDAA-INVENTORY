import os

os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://musdaa_runtime:test@localhost:5432/musdaa",
)
os.environ.setdefault("APP_ENV", "test")
