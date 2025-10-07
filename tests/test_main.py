import pytest
import tempfile
import os
import shutil
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import pydicom
from pydicom.dataset import Dataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian

from app.main import app
from app.models import Base, get_db

SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

@pytest.fixture(scope="module")
def client():
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c
    Base.metadata.drop_all(bind=engine)

@pytest.fixture
def sample_dicom_file():
    file_meta = FileMetaDataset()
    file_meta.MediaStorageSOPClassUID = "1.2.840.10008.5.1.4.1.1.2"
    file_meta.MediaStorageSOPInstanceUID = "1.2.3.4.5.6.7.8.11"
    file_meta.ImplementationClassUID = "1.2.3.4.5.6.7.8.12"
    file_meta.TransferSyntaxUID = ExplicitVRLittleEndian
    
    ds = Dataset()
    ds.file_meta = file_meta
    ds.PatientName = "Test^Patient"
    ds.PatientID = "12345"
    ds.StudyInstanceUID = "1.2.3.4.5.6.7.8.9"
    ds.SeriesInstanceUID = "1.2.3.4.5.6.7.8.10"
    ds.Modality = "CT"
    ds.StudyDate = "20231201"
    ds.SOPClassUID = "1.2.840.10008.5.1.4.1.1.2"
    ds.SOPInstanceUID = "1.2.3.4.5.6.7.8.11"
    with tempfile.NamedTemporaryFile(suffix='.dcm', delete=False) as tmp:
        ds.save_as(tmp.name, enforce_file_format=True)
        yield tmp.name
    os.unlink(tmp.name)

def test_upload_dicom_file(client, sample_dicom_file):
    with open(sample_dicom_file, "rb") as f:
        response = client.post(
            "/dicom/upload",
            files={"files": ("test.dcm", f, "application/octet-stream")}
        )
    
    assert response.status_code == 200
    data = response.json()
    assert data["total_uploaded"] == 1
    assert len(data["uploaded_files"]) == 1
    assert data["uploaded_files"][0]["study_instance_uid"] == "1.2.3.4.5.6.7.8.9"

def test_search_dicom_files(client, sample_dicom_file):
    with open(sample_dicom_file, "rb") as f:
        client.post(
            "/dicom/upload",
            files={"files": ("test.dcm", f, "application/octet-stream")}
        )
    
    response = client.get("/dicom/search?patient_id=12345")
    assert response.status_code == 200
    data = response.json()
    assert data["total_count"] == 1
    assert data["studies"][0]["patient_id"] == "12345"

def test_search_by_modality(client, sample_dicom_file):
    with open(sample_dicom_file, "rb") as f:
        client.post(
            "/dicom/upload",
            files={"files": ("test2.dcm", f, "application/octet-stream")}
        )
    
    response = client.get("/dicom/search?modality=CT")
    assert response.status_code == 200
    data = response.json()
    assert data["total_count"] >= 1

def test_download_study(client, sample_dicom_file):
    with open(sample_dicom_file, "rb") as f:
        client.post(
            "/dicom/upload",
            files={"files": ("test3.dcm", f, "application/octet-stream")}
        )
    
    response = client.get("/dicom/download/1.2.3.4.5.6.7.8.9")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/zip"

def test_download_nonexistent_study(client):
    response = client.get("/dicom/download/nonexistent")
    assert response.status_code == 404
    assert response.json()["detail"] == "Study not found"

def test_upload_invalid_file(client):
    response = client.post(
        "/dicom/upload",
        files={"files": ("test.txt", b"not a dicom file", "text/plain")}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["total_uploaded"] == 0
    assert len(data["errors"]) > 0