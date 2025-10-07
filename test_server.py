"""
Test script for Mock S3 Server
Demonstrates various S3 operations
"""

import requests
import json

BASE_URL = "http://localhost:5000"


def print_section(title):
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)


def test_bucket_operations():
    print_section("BUCKET OPERATIONS")
    
    # List buckets (initially empty)
    print("\n1. List Buckets (empty):")
    resp = requests.get(f"{BASE_URL}/")
    print(f"Status: {resp.status_code}")
    print(resp.text[:200])
    
    # Create bucket
    print("\n2. Create Bucket 'test-bucket':")
    resp = requests.put(f"{BASE_URL}/test-bucket")
    print(f"Status: {resp.status_code}")
    
    # Head bucket
    print("\n3. Head Bucket (check exists):")
    resp = requests.head(f"{BASE_URL}/test-bucket")
    print(f"Status: {resp.status_code}")
    
    # List buckets (should show our bucket)
    print("\n4. List Buckets (with test-bucket):")
    resp = requests.get(f"{BASE_URL}/")
    print(f"Status: {resp.status_code}")
    print(resp.text[:300])


def test_object_operations():
    print_section("OBJECT OPERATIONS")
    
    # Put object
    print("\n1. Put Object 'hello.txt':")
    resp = requests.put(
        f"{BASE_URL}/test-bucket/hello.txt",
        data=b"Hello, World!",
        headers={"Content-Type": "text/plain"}
    )
    print(f"Status: {resp.status_code}")
    print(f"ETag: {resp.headers.get('ETag')}")
    
    # Put object with storage class
    print("\n2. Put Object 'archive.txt' with ARCHIVE storage class:")
    resp = requests.put(
        f"{BASE_URL}/test-bucket/archive.txt",
        data=b"This is archived data",
        headers={
            "Content-Type": "text/plain",
            "x-amz-storage-class": "ARCHIVE"
        }
    )
    print(f"Status: {resp.status_code}")
    
    # Get object
    print("\n3. Get Object 'hello.txt':")
    resp = requests.get(f"{BASE_URL}/test-bucket/hello.txt")
    print(f"Status: {resp.status_code}")
    print(f"Content: {resp.text}")
    print(f"Storage Class: {resp.headers.get('x-amz-storage-class')}")
    
    # Head object
    print("\n4. Head Object 'archive.txt':")
    resp = requests.head(f"{BASE_URL}/test-bucket/archive.txt")
    print(f"Status: {resp.status_code}")
    print(f"Storage Class: {resp.headers.get('x-amz-storage-class')}")
    print(f"Archive Status: {resp.headers.get('x-amz-archive-status')}")
    
    # List objects
    print("\n5. List Objects in bucket:")
    resp = requests.get(f"{BASE_URL}/test-bucket")
    print(f"Status: {resp.status_code}")
    print(resp.text[:500])


def test_policy_operations():
    print_section("POLICY OPERATIONS")
    
    # Set bucket policy
    print("\n1. Set Bucket Policy:")
    policy = {
        "Version": "2012-10-17",
        "Statement": [{
            "Effect": "Allow",
            "Principal": "*",
            "Action": "s3:GetObject",
            "Resource": "arn:aws:s3:::test-bucket/*"
        }]
    }
    resp = requests.put(
        f"{BASE_URL}/test-bucket?policy",
        json=policy
    )
    print(f"Status: {resp.status_code}")
    
    # Get bucket policy
    print("\n2. Get Bucket Policy:")
    resp = requests.get(f"{BASE_URL}/test-bucket?policy")
    print(f"Status: {resp.status_code}")
    print(f"Policy: {resp.text}")


def test_multipart_upload():
    print_section("MULTIPART UPLOAD OPERATIONS")
    
    # Initiate multipart upload
    print("\n1. Initiate Multipart Upload:")
    resp = requests.post(f"{BASE_URL}/test-bucket/large-file.bin?uploads")
    print(f"Status: {resp.status_code}")
    print(resp.text[:300])
    
    # Extract upload ID from response
    import xml.etree.ElementTree as ET
    root = ET.fromstring(resp.text)
    upload_id = root.find('.//{http://s3.amazonaws.com/doc/2006-03-01/}UploadId').text
    print(f"Upload ID: {upload_id}")
    
    # Upload part 1
    print("\n2. Upload Part 1:")
    resp = requests.put(
        f"{BASE_URL}/test-bucket/large-file.bin?uploadId={upload_id}&partNumber=1",
        data=b"Part 1 data..."
    )
    print(f"Status: {resp.status_code}")
    print(f"ETag: {resp.headers.get('ETag')}")
    part1_etag = resp.headers.get('ETag')
    
    # Upload part 2
    print("\n3. Upload Part 2:")
    resp = requests.put(
        f"{BASE_URL}/test-bucket/large-file.bin?uploadId={upload_id}&partNumber=2",
        data=b"Part 2 data..."
    )
    print(f"Status: {resp.status_code}")
    print(f"ETag: {resp.headers.get('ETag')}")
    part2_etag = resp.headers.get('ETag')
    
    # List parts
    print("\n4. List Parts:")
    resp = requests.get(f"{BASE_URL}/test-bucket/large-file.bin?uploadId={upload_id}")
    print(f"Status: {resp.status_code}")
    print(resp.text[:500])
    
    # Complete multipart upload
    print("\n5. Complete Multipart Upload:")
    complete_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<CompleteMultipartUpload>
  <Part>
    <PartNumber>1</PartNumber>
    <ETag>{part1_etag}</ETag>
  </Part>
  <Part>
    <PartNumber>2</PartNumber>
    <ETag>{part2_etag}</ETag>
  </Part>
</CompleteMultipartUpload>"""
    resp = requests.post(
        f"{BASE_URL}/test-bucket/large-file.bin?uploadId={upload_id}",
        data=complete_xml
    )
    print(f"Status: {resp.status_code}")
    print(resp.text[:300])


def test_advanced_operations():
    print_section("ADVANCED OPERATIONS")
    
    # Set bucket lifecycle
    print("\n1. Set Bucket Lifecycle:")
    resp = requests.put(f"{BASE_URL}/test-bucket?lifecycle", data=b"<LifecycleConfiguration/>")
    print(f"Status: {resp.status_code}")
    
    # Get bucket lifecycle
    print("\n2. Get Bucket Lifecycle:")
    resp = requests.get(f"{BASE_URL}/test-bucket?lifecycle")
    print(f"Status: {resp.status_code}")
    
    # Set bucket versioning
    print("\n3. Set Bucket Versioning:")
    resp = requests.put(f"{BASE_URL}/test-bucket?versioning", data=b"<VersioningConfiguration/>")
    print(f"Status: {resp.status_code}")
    
    # Get bucket versioning
    print("\n4. Get Bucket Versioning:")
    resp = requests.get(f"{BASE_URL}/test-bucket?versioning")
    print(f"Status: {resp.status_code}")
    print(resp.text[:200])


def test_archive_workflow():
    """
    Test the complete archive workflow:
    1. Upload files to storage
    2. Files get archived (simulated with ARCHIVE storage class)
    3. Check if files are archived before reading
    4. Restore archived files
    5. Keep checking if restore is ready
    6. Download files when ready
    """
    print_section("ARCHIVE WORKFLOW TEST")
    
    # Create a dedicated bucket for this workflow
    print("\n📦 Step 1: Create Bucket for Archive Test")
    resp = requests.put(f"{BASE_URL}/archive-workflow-bucket")
    print(f"   Status: {resp.status_code}")
    if resp.status_code == 200:
        print("   ✅ Bucket created")
    
    # Upload files with STANDARD storage class initially
    print("\n📤 Step 2: Upload Files to Storage (STANDARD)")
    files_to_upload = {
        "data/report-2024.txt": b"Annual Report 2024 - Important business data...",
        "data/logs-jan.txt": b"System logs for January 2024...",
        "data/backup.dat": b"Database backup file - binary data here..."
    }
    
    for file_key, content in files_to_upload.items():
        resp = requests.put(
            f"{BASE_URL}/archive-workflow-bucket/{file_key}",
            data=content,
            headers={"Content-Type": "application/octet-stream"}
        )
        if resp.status_code == 200:
            etag = resp.headers.get('ETag')
            print(f"   ✅ Uploaded '{file_key}' (ETag: {etag})")
        else:
            print(f"   ❌ Failed to upload '{file_key}': {resp.status_code}")
    
    # Simulate archiving by uploading with ARCHIVE storage class
    print("\n🗄️  Step 3: Simulate Archiving (Upload with ARCHIVE Storage Class)")
    print("   In real S3, files would transition to ARCHIVE after time/lifecycle rules")
    print("   Here we simulate by re-uploading with ARCHIVE storage class")
    
    for file_key, content in files_to_upload.items():
        resp = requests.put(
            f"{BASE_URL}/archive-workflow-bucket/{file_key}",
            data=content,
            headers={
                "Content-Type": "application/octet-stream",
                "x-amz-storage-class": "ARCHIVE"
            }
        )
        if resp.status_code == 200:
            print(f"   ✅ '{file_key}' archived")
        else:
            print(f"   ❌ Failed to archive '{file_key}': {resp.status_code}")
    
    # Check archive status before reading
    print("\n🔍 Step 4: Check Archive Status Before Reading")
    archived_files = []
    
    for file_key in files_to_upload.keys():
        resp = requests.head(f"{BASE_URL}/archive-workflow-bucket/{file_key}")
        if resp.status_code == 200:
            storage_class = resp.headers.get('x-amz-storage-class')
            archive_status = resp.headers.get('x-amz-archive-status')
            
            print(f"   📄 '{file_key}':")
            print(f"      Storage Class: {storage_class}")
            print(f"      Archive Status: {archive_status}")
            
            if storage_class in ['ARCHIVE', 'GLACIER']:
                archived_files.append(file_key)
                if archive_status == 'ARCHIVE_ACCESS':
                    print(f"      ⚠️  File is archived - restore needed!")
                elif archive_status == 'RESTORED':
                    print(f"      ✅ File is already restored")
                else:
                    print(f"      ℹ️  Status: {archive_status}")
    
    if archived_files:
        print(f"\n   Found {len(archived_files)} archived file(s) that need restoration")
    
    # Restore archived files
    print("\n♻️  Step 5: Restore Archived Files")
    restore_requests = {}
    
    for file_key in archived_files:
        print(f"   Restoring '{file_key}'...")
        
        # Create restore request XML
        restore_xml = '''<?xml version="1.0" encoding="UTF-8"?>
<RestoreRequest>
    <Days>7</Days>
    <GlacierJobParameters>
        <Tier>Expedited</Tier>
    </GlacierJobParameters>
</RestoreRequest>'''
        
        resp = requests.post(
            f"{BASE_URL}/archive-workflow-bucket/{file_key}?restore",
            data=restore_xml.encode('utf-8'),
            headers={"Content-Type": "application/xml"}
        )
        
        if resp.status_code == 202:
            restore_output = resp.headers.get('x-amz-restore-output-path')
            print(f"   ✅ Restore initiated (Status: 202 Accepted)")
            print(f"      Restore output path: {restore_output}")
            restore_requests[file_key] = "in-progress"
        else:
            print(f"   ❌ Restore failed: {resp.status_code}")
    
    # Check if restore is ready (keep checking)
    print("\n⏳ Step 6: Check Restore Status (Polling)")
    print("   In real S3, you would poll until x-amz-restore header shows restoration is complete")
    
    import time
    max_checks = 3
    check_interval = 1  # seconds (in real scenario, this would be minutes/hours)
    
    for check_num in range(1, max_checks + 1):
        print(f"\n   Check #{check_num}:")
        
        all_ready = True
        for file_key in archived_files:
            resp = requests.head(f"{BASE_URL}/archive-workflow-bucket/{file_key}")
            if resp.status_code == 200:
                archive_status = resp.headers.get('x-amz-archive-status')
                
                if archive_status == 'RESTORED':
                    print(f"      ✅ '{file_key}' - RESTORED (ready to download)")
                    restore_requests[file_key] = "ready"
                elif archive_status == 'ARCHIVE_ACCESS':
                    print(f"      ⏳ '{file_key}' - Still in ARCHIVE (restoring...)")
                    all_ready = False
                else:
                    print(f"      ℹ️  '{file_key}' - Status: {archive_status}")
                    all_ready = False
        
        if all_ready:
            print("\n   🎉 All files are ready!")
            break
        
        if check_num < max_checks:
            print(f"   ⏰ Waiting {check_interval} second(s) before next check...")
            time.sleep(check_interval)
    
    # Download restored files
    print("\n⬇️  Step 7: Download Restored Files")
    downloaded_files = {}
    
    for file_key in archived_files:
        if restore_requests.get(file_key) == "ready":
            print(f"   Downloading '{file_key}'...")
            
            resp = requests.get(f"{BASE_URL}/archive-workflow-bucket/{file_key}")
            if resp.status_code == 200:
                downloaded_files[file_key] = resp.content
                storage_class = resp.headers.get('x-amz-storage-class')
                archive_status = resp.headers.get('x-amz-archive-status')
                
                print(f"   ✅ Downloaded '{file_key}'")
                print(f"      Size: {len(resp.content)} bytes")
                print(f"      Storage Class: {storage_class}")
                print(f"      Archive Status: {archive_status}")
                print(f"      Content Preview: {resp.content[:50].decode('utf-8', errors='ignore')}...")
            else:
                print(f"   ❌ Download failed: {resp.status_code}")
        else:
            print(f"   ⏭️  Skipping '{file_key}' (not ready yet)")
    
    # Verify downloaded content
    print("\n✅ Step 8: Verify Downloaded Data")
    for file_key, original_content in files_to_upload.items():
        if file_key in downloaded_files:
            if downloaded_files[file_key] == original_content:
                print(f"   ✅ '{file_key}' - Content matches original!")
            else:
                print(f"   ❌ '{file_key}' - Content mismatch!")
        else:
            print(f"   ⚠️  '{file_key}' - Not downloaded")
    
    # Cleanup
    print("\n🗑️  Step 9: Cleanup")
    for file_key in files_to_upload.keys():
        requests.delete(f"{BASE_URL}/archive-workflow-bucket/{file_key}")
    requests.delete(f"{BASE_URL}/archive-workflow-bucket")
    print("   ✅ Cleaned up test bucket and files")
    
    print("\n" + "=" * 60)
    print("  📊 Archive Workflow Test Summary")
    print("=" * 60)
    print(f"  • Files uploaded: {len(files_to_upload)}")
    print(f"  • Files archived: {len(archived_files)}")
    print(f"  • Restore requests: {len(restore_requests)}")
    print(f"  • Files downloaded: {len(downloaded_files)}")
    print(f"  • Data verified: {len([k for k in downloaded_files if downloaded_files[k] == files_to_upload[k]])}")
    print("=" * 60)


def test_cleanup():
    print_section("CLEANUP")
    
    # Delete objects
    print("\n1. Delete Objects:")
    for obj_key in ["hello.txt", "archive.txt", "large-file.bin"]:
        resp = requests.delete(f"{BASE_URL}/test-bucket/{obj_key}")
        print(f"Delete {obj_key}: {resp.status_code}")
    
    # Delete bucket
    print("\n2. Delete Bucket:")
    resp = requests.delete(f"{BASE_URL}/test-bucket")
    print(f"Status: {resp.status_code}")
    
    # List buckets (should be empty again)
    print("\n3. List Buckets (empty again):")
    resp = requests.get(f"{BASE_URL}/")
    print(f"Status: {resp.status_code}")


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("  Mock S3 Server Test Suite")
    print("  Make sure the server is running on http://localhost:5000")
    print("=" * 60)
    
    try:
        test_bucket_operations()
        test_object_operations()
        test_policy_operations()
        test_multipart_upload()
        test_advanced_operations()
        test_archive_workflow()  # NEW: Archive workflow test
        test_cleanup()
        
        print("\n" + "=" * 60)
        print("  All tests completed!")
        print("=" * 60 + "\n")
        
    except requests.exceptions.ConnectionError:
        print("\n❌ ERROR: Cannot connect to server at http://localhost:5000")
        print("Please start the server first: python mock_s3_server.py\n")
    except Exception as e:
        print(f"\n❌ ERROR: {e}\n")
        import traceback
        traceback.print_exc()
