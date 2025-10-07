# Quick Start Guide - Mock S3 Server

## 🚀 Getting Started in 3 Steps

### Step 1: Install Dependencies
```powershell
pip install -r requirements.txt
```

### Step 2: Start the Server
```powershell
python mock_s3_server.py
```
You should see:
```
============================================================
Mock S3 Server Starting
============================================================
Server will be available at: http://localhost:5000

Supported operations:
  - Bucket: List, Create, Delete, Head, Policy, ACL, Lifecycle
  - Object: Put, Get, Head, Delete, List, Restore, ACL
  - Multipart: Initiate, Upload Part, Complete, Abort, List
  - Advanced: Intelligent Tiering, Versioning
============================================================
```

### Step 3: Test It! (in another terminal)
```powershell
python test_server.py
```

## 📝 Quick Examples

### Create a Bucket
```powershell
curl -X PUT http://localhost:5000/my-bucket
```

### Upload a File
```powershell
curl -X PUT http://localhost:5000/my-bucket/hello.txt -d "Hello, World!"
```

### Download a File
```powershell
curl http://localhost:5000/my-bucket/hello.txt
```

### List Files in Bucket
```powershell
curl http://localhost:5000/my-bucket
```

### Upload with Storage Class
```powershell
curl -X PUT http://localhost:5000/my-bucket/archive.txt `
  -d "Archive this" `
  -H "x-amz-storage-class: ARCHIVE"
```

### Set Bucket Policy
```powershell
curl -X PUT "http://localhost:5000/my-bucket?policy" `
  -H "Content-Type: application/json" `
  -d '{
    "Version": "2012-10-17",
    "Statement": [{
      "Effect": "Allow",
      "Principal": "*",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::my-bucket/*"
    }]
  }'
```

### Multipart Upload
```powershell
# 1. Initiate
$response = curl -X POST "http://localhost:5000/my-bucket/bigfile.bin?uploads"
# Extract uploadId from response

# 2. Upload parts
curl -X PUT "http://localhost:5000/my-bucket/bigfile.bin?uploadId=XXX&partNumber=1" -d "Part 1 data"
curl -X PUT "http://localhost:5000/my-bucket/bigfile.bin?uploadId=XXX&partNumber=2" -d "Part 2 data"

# 3. Complete
curl -X POST "http://localhost:5000/my-bucket/bigfile.bin?uploadId=XXX" `
  -d '<CompleteMultipartUpload><Part><PartNumber>1</PartNumber><ETag>"xxx"</ETag></Part></CompleteMultipartUpload>'
```

## 🎯 Common Use Cases

### Use with AWS SDK (Python boto3)
```python
import boto3

# Create S3 client pointing to mock server
s3 = boto3.client(
    's3',
    endpoint_url='http://localhost:5000',
    aws_access_key_id='fake',
    aws_secret_access_key='fake',
    region_name='us-east-1'
)

# Now use as normal
s3.create_bucket(Bucket='my-bucket')
s3.put_object(Bucket='my-bucket', Key='test.txt', Body=b'Hello')
response = s3.get_object(Bucket='my-bucket', Key='test.txt')
print(response['Body'].read())
```

### Use in Tests
```python
import pytest
import requests

BASE_URL = "http://localhost:5000"

def test_s3_operations():
    # Create bucket
    resp = requests.put(f"{BASE_URL}/test-bucket")
    assert resp.status_code == 200
    
    # Upload object
    resp = requests.put(
        f"{BASE_URL}/test-bucket/test.txt",
        data=b"test content"
    )
    assert resp.status_code == 200
    
    # Download object
    resp = requests.get(f"{BASE_URL}/test-bucket/test.txt")
    assert resp.status_code == 200
    assert resp.content == b"test content"
```

## 📚 File Reference

| File | Purpose |
|------|---------|
| `mock_s3_server.py` | Main server with all routes |
| `storage.py` | In-memory data storage |
| `responses.py` | S3 XML response builder |
| `test_server.py` | Comprehensive test suite |
| `start_server.py` | Quick start script |
| `README.md` | Full documentation |
| `PROJECT_SUMMARY.md` | Technical overview |

## 🔧 Troubleshooting

### Server won't start
- Check if port 5000 is already in use
- Make sure Flask is installed: `pip install Flask`

### Import errors
- Activate virtual environment if using one
- Install dependencies: `pip install -r requirements.txt`

### Connection refused in tests
- Make sure server is running first
- Check server is on http://localhost:5000

### "BucketNotEmpty" error when deleting
- Delete all objects first, then delete bucket

## 💡 Tips

✅ Server runs on `0.0.0.0:5000` (accessible from network)
✅ Data is in-memory only (lost on restart)
✅ No authentication required
✅ Debug mode enabled by default
✅ Auto-reloads on code changes

## 📖 More Information

- Full API reference: `S3_API_ENDPOINTS_SUMMARY.md`
- Technical details: `PROJECT_SUMMARY.md`
- Complete docs: `README.md`

## 🎉 That's It!

You now have a fully functional S3 mock server running locally. Perfect for:
- Testing S3 integrations
- Learning S3 API
- Offline development
- CI/CD pipelines
- Prototyping

Enjoy! 🚀
