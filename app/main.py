from fastapi import FastAPI, File, UploadFile, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import List, Optional
from contextlib import asynccontextmanager
import os
import shutil
import zipfile
import tempfile
from datetime import datetime

from .models import DicomMetadata, get_db, create_tables
from .dicom_utils import extract_dicom_metadata, is_dicom_file

STORAGE_DIR = "./storage"
os.makedirs(STORAGE_DIR, exist_ok=True)

@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()
    yield

app = FastAPI(
    title="DICOM API", 
    description="API for handling DICOM files", 
    version="1.0.0",
    lifespan=lifespan
)

@app.post("/dicom/upload")
async def upload_dicom_files(
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db)
):
    uploaded_files = []
    errors = []
    
    for file in files:
        file_path = None  # Initialize file_path
        
        if not file.filename.lower().endswith('.dcm'):
            errors.append(f"File {file.filename} is not a DICOM file (.dcm)")
            continue
            
        try:
            file_path = os.path.join(STORAGE_DIR, file.filename)
            
            # Save the uploaded file to storage
            async with aiofiles.open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
            
            # Validate if it's a valid DICOM file
            if not is_dicom_file(file_path):
                os.remove(file_path)
                errors.append(f"File {file.filename} is not a valid DICOM file")
                continue
            
            # Extract metadata
            metadata = extract_dicom_metadata(file_path)
            if not metadata:
                os.remove(file_path)
                errors.append(f"Could not extract metadata from {file.filename}")
                continue
            
            # Check for existing study
            existing = db.query(DicomMetadata).filter(
                DicomMetadata.study_instance_uid == metadata["study_instance_uid"]
            ).first()
            
            if existing:
                os.remove(file_path)
                errors.append(f"Study {metadata['study_instance_uid']} already exists")
                continue
            
            # Save metadata to database
            dicom_record = DicomMetadata(
                patient_name=metadata["patient_name"],
                patient_id=metadata["patient_id"],
                study_instance_uid=metadata["study_instance_uid"],
                series_instance_uid=metadata["series_instance_uid"],
                modality=metadata["modality"],
                study_date=metadata["study_date"],
                file_path=file_path
            )
            
            db.add(dicom_record)
            db.commit()
            
            # File successfully processed and stored
            uploaded_files.append({
                "filename": file.filename,
                "study_instance_uid": metadata["study_instance_uid"],
                "patient_name": metadata["patient_name"]
            })
            
        except Exception as e:
            # Clean up file if there was an error and file exists
            if file_path and os.path.exists(file_path):
                os.remove(file_path)
            errors.append(f"Error processing {file.filename}: {str(e)}")
    
    return {
        "uploaded_files": uploaded_files,
        "errors": errors,
        "total_uploaded": len(uploaded_files)
    }

@app.get("/dicom/search")
async def search_dicom_files(
    patient_id: Optional[str] = Query(None),
    modality: Optional[str] = Query(None),
    study_date: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    query = db.query(DicomMetadata)
    
    if patient_id:
        query = query.filter(DicomMetadata.patient_id.ilike(f"%{patient_id}%"))
    if modality:
        query = query.filter(DicomMetadata.modality.ilike(f"%{modality}%"))
    if study_date:
        query = query.filter(DicomMetadata.study_date.ilike(f"%{study_date}%"))
    
    results = query.all()
    
    return {
        "studies": [
            {
                "patient_name": result.patient_name,
                "patient_id": result.patient_id,
                "study_instance_uid": result.study_instance_uid,
                "series_instance_uid": result.series_instance_uid,
                "modality": result.modality,
                "study_date": result.study_date,
                "created_at": result.created_at.isoformat()
            }
            for result in results
        ],
        "total_count": len(results)
    }

@app.get("/dicom/download/{study_instance_uid}")
async def download_study(
    study_instance_uid: str,
    db: Session = Depends(get_db)
):
    studies = db.query(DicomMetadata).filter(
        DicomMetadata.study_instance_uid == study_instance_uid
    ).all()
    
    if not studies:
        raise HTTPException(status_code=404, detail="Study not found")
    
    tmp_file = await aiofiles.tempfile.NamedTemporaryFile(delete=False, suffix='.zip')
        with zipfile.ZipFile(tmp_file.name, 'w') as zip_file:
            for study in studies:
                if os.path.exists(study.file_path):
                    zip_file.write(study.file_path, os.path.basename(study.file_path))
        
        return FileResponse(
            tmp_file.name,
            media_type='application/zip',
            filename=f"study_{study_instance_uid}.zip"
        )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)