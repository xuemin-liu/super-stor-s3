# Mock S3 Server

A Python-based HTTP server that mocks the AWS S3 API, supporting all endpoints documented in the SuperStor S3 Interface Documentation v2.5.1.

## 🆕 Now with SQLite Persistent Storage!

**Data survives server restarts!** The server now uses SQLite database by default, storing all data persistently to disk. See [SQLITE_STORAGE.md](SQLITE_STORAGE.md) for details.

## Features

This mock server implements the following S3 operations:

### Service Operations
- **List Buckets** - `GET /`

### Bucket Operations
- **Create Bucket** - `PUT /{bucket}`
- **Delete Bucket** - `DELETE /{bucket}`
- **Head Bucket** - `HEAD /{bucket}`
- **List Objects (V1)** - `GET /{bucket}`
- **List Objects (V2)** - `GET /{bucket}?list-type=2`

### Bucket Configuration Operations
- **Get/Set/Delete Bucket Policy** - `GET/PUT/DELETE /{bucket}?policy`
- **Get/Set Bucket ACL** - `GET/PUT /{bucket}?acl`
- **Get/Set/Delete Bucket Lifecycle** - `GET/PUT/DELETE /{bucket}?lifecycle`
- **Get/Set/Delete Intelligent Tiering** - `GET/PUT/DELETE /{bucket}?intelligent-tiering`
- **Get/Set Bucket Versioning** - `GET/PUT /{bucket}?versioning`

### Object Operations
- **Put Object** - `PUT /{bucket}/{key}`
- **Get Object** - `GET /{bucket}/{key}`
- **Head Object** - `HEAD /{bucket}/{key}`
- **Delete Object** - `DELETE /{bucket}/{key}`
- **Restore Object** - `POST /{bucket}/{key}?restore`
- **Get/Set Object ACL** - `GET/PUT /{bucket}/{key}?acl`

### Multipart Upload Operations
- **List Multipart Uploads** - `GET /{bucket}?uploads`
- **Initiate Multipart Upload** - `POST /{bucket}/{key}?uploads`
- **Upload Part** - `PUT /{bucket}/{key}?uploadId={id}&partNumber={num}`
- **Complete Multipart Upload** - `POST /{bucket}/{key}?uploadId={id}`
- **Abort Multipart Upload** - `DELETE /{bucket}/{key}?uploadId={id}`
- **List Parts** - `GET /{bucket}/{key}?uploadId={id}`

### Storage Classes
Supports all storage classes:
- `STANDARD`
- `ARCHIVE`
- `GLACIER`
- `INTELLIGENT`

## Installation

1. **Create a virtual environment** (optional but recommended):
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

2. **Install dependencies**:
```powershell
pip install -r requirements.txt
```

## Usage

### Start the Server

```powershell
python mock_s3_server.py
```

The server will start on `http://localhost:5000`

### Example Requests

#### List Buckets
```powershell
curl http://localhost:5000/
```

#### Create a Bucket
```powershell
curl -X PUT http://localhost:5000/my-bucket
```

#### Upload an Object
```powershell
curl -X PUT http://localhost:5000/my-bucket/test.txt -d "Hello World" -H "Content-Type: text/plain"
```

#### Upload with Storage Class
```powershell
curl -X PUT http://localhost:5000/my-bucket/archive.txt -d "Archive this" -H "x-amz-storage-class: ARCHIVE"
```

#### Get an Object
```powershell
curl http://localhost:5000/my-bucket/test.txt
```

#### Get Object Metadata (HEAD)
```powershell
curl -I http://localhost:5000/my-bucket/test.txt
```

#### List Objects in a Bucket
```powershell
curl http://localhost:5000/my-bucket
```

#### Set Bucket Policy
```powershell
curl -X PUT "http://localhost:5000/my-bucket?policy" -H "Content-Type: application/json" -d '{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": "*",
    "Action": "s3:GetObject",
    "Resource": "arn:aws:s3:::my-bucket/*"
  }]
}'
```

#### Get Bucket Policy
```powershell
curl "http://localhost:5000/my-bucket?policy"
```

#### Initiate Multipart Upload
```powershell
curl -X POST "http://localhost:5000/my-bucket/large-file.bin?uploads"
```

#### Delete Object
```powershell
curl -X DELETE http://localhost:5000/my-bucket/test.txt
```

#### Delete Bucket
```powershell
curl -X DELETE http://localhost:5000/my-bucket
```

## Architecture

The server consists of three main modules:

### `mock_s3_server.py`
Main Flask application with all route handlers. Implements the complete S3 API surface.

### `storage.py`
In-memory storage backend that maintains:
- Bucket metadata and objects
- Bucket policies, ACLs, lifecycle configurations
- Intelligent tiering configurations
- Versioning settings
- Multipart upload state

### `responses.py`
S3-compatible XML response builder. Generates proper S3 XML responses for all operations.

## Response Format

All responses follow the AWS S3 API specification:
- XML format for most operations
- JSON format for policy operations
- Proper HTTP status codes
- S3-compatible headers (ETag, x-amz-storage-class, etc.)
- Archive status headers for ARCHIVE/GLACIER objects

## Limitations

This is a **mock server** for development and testing:
- Data is stored **in-memory only** (no persistence)
- No authentication or authorization
- Simplified error handling
- No support for advanced features like:
  - Cross-region replication
  - Server-side encryption
  - Bucket notifications
  - Request payment
  - Object lock
  - Bucket logging

## Use Cases

- **Local development** - Test S3 interactions without AWS
- **Integration testing** - Mock S3 in CI/CD pipelines
- **API exploration** - Understand S3 API behavior
- **Prototyping** - Quick S3-like storage for demos

## Notes

- All data is lost when the server stops
- The server runs in debug mode by default
- CORS is not configured (add if needed for browser testing)
- The server listens on `0.0.0.0:5000` (accessible from network)

## License

This is a development tool based on the SuperStor S3 Interface Documentation v2.5.1.
