from sqlalchemy import Column, Integer, String, DateTime, create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from datetime import datetime, timezone

class Base(DeclarativeBase):
    pass

def get_utc_now():
    return datetime.now(timezone.utc)

class DicomMetadata(Base):
    __tablename__ = "dicom_metadata"
    
    id = Column(Integer, primary_key=True, index=True)
    patient_name = Column(String, index=True)
    patient_id = Column(String, index=True)
    study_instance_uid = Column(String, unique=True, index=True)
    series_instance_uid = Column(String, index=True)
    modality = Column(String, index=True)
    study_date = Column(String, index=True)
    file_path = Column(String)
    created_at = Column(DateTime, default=get_utc_now)

DATABASE_URL = "sqlite:///./dicom_metadata.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def create_tables():
    Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()