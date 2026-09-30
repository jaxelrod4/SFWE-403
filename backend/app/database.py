import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# 1. Engine: how to reach Postgres (address comes from docker-compose.yml)
engine = create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True)

# 2. Session factory: makes a new "conversation" with the database
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)

# 3. Base: parent class every model inherits from
Base = declarative_base()

# 4. get_db: gives each request its own session, then closes it
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()