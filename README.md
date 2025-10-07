# DICOM API

A FastAPI-based application for handling DICOM files with upload, metadata extraction, search, and download capabilities.

## Features

- **Upload DICOM Files**: Upload single or multiple DICOM files
- **Metadata Extraction**: Automatically extract and store DICOM metadata
- **Search Functionality**: Search DICOM files by patient ID, modality, or study date
- **Download Studies**: Download complete studies as ZIP archives
- **SQLite Database**: Store metadata in a lightweight SQLite database

## Requirements

- Python 3.13
- fastapi
- uvicorn
- aiosqlite
- sqlalchemy
- pydicom
- python-multipart

## Installation

### Local Development

1. Clone the repository:
```bash
git clone <repository-url>
cd badr-test
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Run the application:
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Docker

1. Build the Docker image:
```bash
docker build -t badr-api .
```

2. Run the container:
```bash
docker run -p 8000:8000 -v $(pwd)/storage:/app/storage badr-api
```

## API Endpoints

### 1. Upload DICOM Files
- **Endpoint**: `POST /dicom/upload`
- **Description**: Upload one or multiple DICOM files
- **Request**: Multipart form data with DICOM files
- **Response**: JSON with upload results and any errors

Example:
```bash
curl -X POST "http://localhost:8000/dicom/upload" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "files=@sample.dcm"
```

### 2. Search DICOM Files
- **Endpoint**: `GET /dicom/search`
- **Description**: Search DICOM files by various criteria
- **Query Parameters**:
  - `patient_id`: Filter by patient ID
  - `modality`: Filter by modality (e.g., CT, MRI)
  - `study_date`: Filter by study date
- **Response**: JSON with matching studies

Example:
```bash
curl "http://localhost:8000/dicom/search?patient_id=12345&modality=CT"
```

### 3. Download Study
- **Endpoint**: `GET /dicom/download/{study_instance_uid}`
- **Description**: Download all DICOM files for a study as a ZIP archive
- **Response**: ZIP file containing all DICOM files for the study

Example:
```bash
curl "http://localhost:8000/dicom/download/1.2.3.4.5.6.7.8.9" -o study.zip
```



## Database Schema

The application uses SQLite to store DICOM metadata with the following fields:

- `id`: Primary key
- `patient_name`: Patient name from DICOM
- `patient_id`: Patient ID from DICOM
- `study_instance_uid`: Unique study identifier
- `series_instance_uid`: Series identifier
- `modality`: Imaging modality (CT, MRI, etc.)
- `study_date`: Date of the study
- `file_path`: Local path to the DICOM file
- `created_at`: Timestamp when record was created

## Testing with Postman

### Postman Collection Setup

A ready-to-use Postman collection is available at `postman/Badr Test.postman_collection.json`. This collection includes all API endpoints with pre-configured requests and automated tests.

#### Import Collection

1. Open Postman
2. Click **Import** button
3. Select the file: `postman/Badr Test.postman_collection.json`
4. The collection "Badr Test" will be imported with 3 requests

#### Environment Variables

Set up the following collection variables in Postman:

1. Go to **Collections** → **Badr Test** → **Variables** tab
2. Set the variables:
   - `host`: `http://localhost:8000` (your API server URL)
   - `study_instance_uid`: (will be overrided after upload)

#### Sample DICOM File

The collection includes a sample DICOM file for testing:
- **File**: `postman/0002.DCM`
- **Source**: [Rubo Medical Sample Files](https://www.rubomedical.com/dicom_files/dicom_viewer_0002.zip)
- **Patient ID**: `556342B`
- **Modality**: `XA` (X-Ray Angiography)
- **Study Date**: `19941013`

### API Testing Workflow

#### 1. Upload DICOM File
- **Request**: `Upload DICOM`
- **Method**: `POST {{host}}/dicom/upload`
- **Body**: Form-data with `files` field pointing to `0002.DCM`
- **Auto-test**: Validates 200 response and extracts `study_instance_uid`

#### 2. Search DICOM Files
- **Request**: `Search DICOM`
- **Method**: `GET {{host}}/dicom/search`
- **Parameters**: 
  - `patient_id=556342B`
  - `modality=XA`
  - `study_date=19941013`

#### 3. Download Study
- **Request**: `Download DICOM`
- **Method**: `GET {{host}}/dicom/download/{{study_instance_uid}}`
- **Response**: ZIP file containing the DICOM study

### Running the Tests

1. **Start the API server**:
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

2. **Run Collection**:
   - Click **Run Collection** in Postman
   - Select all requests
   - Click **Run Badr Test**

3. **Individual Testing**:
   - Run requests individually in sequence
   - Check response data and status codes
   - Verify file upload in `storage/` directory

### Expected Results

- **Upload**: Returns `total_uploaded: 1` with file metadata
- **Search**: Returns matching study with patient details
- **Download**: Downloads ZIP file with DICOM data

## Unit Testing

Run the automated unit tests using pytest:

```bash
pytest tests/ -v
```

The test suite includes:
- Upload functionality tests
- Metadata extraction tests
- Search endpoint tests
- Download functionality tests
- Error handling tests

## File Structure

```
badr-test/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI application and endpoints
│   ├── models.py        # SQLAlchemy database models
│   └── dicom_utils.py   # DICOM processing utilities
├── tests/
│   ├── __init__.py
│   ├── test_main.py     # API endpoint tests
│   └── test_dicom_utils.py  # Utility function tests
├── storage/             # Directory for uploaded DICOM files
├── requirements.txt     # Python dependencies
├── Dockerfile          # Docker configuration
└── README.md           # This file
```

## Security Considerations

- File validation ensures only valid DICOM files are processed
- Input sanitization prevents malicious file uploads
- Database queries use parameterized statements to prevent SQL injection
- File paths are validated to prevent directory traversal attacks

## Error Handling

The API provides comprehensive error handling:
- Invalid DICOM files are rejected with appropriate error messages
- Duplicate studies are detected and prevented
- Missing files or studies return 404 errors
- Malformed requests return validation errors
