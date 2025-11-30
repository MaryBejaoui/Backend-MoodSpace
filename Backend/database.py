from sqlalchemy import create_engine, MetaData
from sqlalchemy.orm import sessionmaker
from models import Base

DATABASE_URL = "postgresql://neondb_owner:npg_apzmnk2b3uEO@ep-quiet-scene-a46suunv-pooler.us-east-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
Base.metadata.create_all(bind=engine)
