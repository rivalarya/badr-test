import pydicom
from typing import Dict, Optional
import os
from datetime import datetime

def extract_dicom_metadata(file_path: str) -> Optional[Dict[str, str]]:
    try:
        ds = pydicom.dcmread(file_path)
        
        metadata = {
            "patient_name": str(getattr(ds, 'PatientName', '')),
            "patient_id": str(getattr(ds, 'PatientID', '')),
            "study_instance_uid": str(getattr(ds, 'StudyInstanceUID', '')),
            "series_instance_uid": str(getattr(ds, 'SeriesInstanceUID', '')),
            "modality": str(getattr(ds, 'Modality', '')),
            "study_date": str(getattr(ds, 'StudyDate', ''))
        }
        
        return metadata
    except Exception as e:
        print(f"Error reading DICOM file {file_path}: {e}")
        return None

def is_dicom_file(file_path: str) -> bool:
    try:
        pydicom.dcmread(file_path)
        return True
    except Exception:
        return False