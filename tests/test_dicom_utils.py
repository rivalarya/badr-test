import pytest
import tempfile
import os
from pydicom.dataset import Dataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian

from app.dicom_utils import extract_dicom_metadata, is_dicom_file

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

def test_extract_dicom_metadata(sample_dicom_file):
    metadata = extract_dicom_metadata(sample_dicom_file)
    
    assert metadata is not None
    assert metadata["patient_name"] == "Test^Patient"
    assert metadata["patient_id"] == "12345"
    assert metadata["study_instance_uid"] == "1.2.3.4.5.6.7.8.9"
    assert metadata["series_instance_uid"] == "1.2.3.4.5.6.7.8.10"
    assert metadata["modality"] == "CT"
    assert metadata["study_date"] == "20231201"

def test_extract_metadata_invalid_file():
    with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as tmp:
        tmp.write(b"not a dicom file")
        tmp.flush()
        
        metadata = extract_dicom_metadata(tmp.name)
        assert metadata is None
    
    os.unlink(tmp.name)

def test_is_dicom_file_valid(sample_dicom_file):
    assert is_dicom_file(sample_dicom_file) == True

def test_is_dicom_file_invalid():
    with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as tmp:
        tmp.write(b"not a dicom file")
        tmp.flush()
        
        assert is_dicom_file(tmp.name) == False
    
    os.unlink(tmp.name)

def test_is_dicom_file_nonexistent():
    assert is_dicom_file("nonexistent_file.dcm") == False