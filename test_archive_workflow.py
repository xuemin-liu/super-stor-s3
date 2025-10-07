"""
Archive Workflow Test - Standalone
Tests the complete archive lifecycle workflow:
1. Upload files → 2. Archive → 3. Check status → 4. Restore → 5. Wait → 6. Download
"""

import requests
import time
import sys

BASE_URL = "http://localhost:5000"


def test_archive_workflow():
    """Complete archive workflow test"""
    
    print("\n" + "=" * 70)
    print("  🗄️  S3 Archive Workflow Test")
    print("=" * 70)
    print("\n  This test simulates the complete archive lifecycle:")
    print("  1️⃣  Upload files to storage")
    print("  2️⃣  Files get archived (ARCHIVE storage class)")
    print("  3️⃣  Check archive status before reading")
    print("  4️⃣  Restore archived files")
    print("  5️⃣  Poll until restoration is complete")
    print("  6️⃣  Download restored files")
    print("=" * 70)
    
    bucket_name = "archive-test-bucket"
    
    # Step 1: Create bucket
    print("\n📦 STEP 1: Create Bucket")
    print("-" * 70)
    resp = requests.put(f"{BASE_URL}/{bucket_name}")
    if resp.status_code == 200:
        print(f"✅ Bucket '{bucket_name}' created successfully")
    else:
        print(f"❌ Failed to create bucket: {resp.status_code}")
        return False
    
    # Step 2: Upload files with STANDARD storage
    print("\n📤 STEP 2: Upload Files (STANDARD Storage)")
    print("-" * 70)
    
    files = {
        "documents/report-q4-2024.pdf": b"Q4 2024 Financial Report - Lorem ipsum dolor sit amet...",
        "logs/server-2024-01.log": b"[2024-01-01] Server started\n[2024-01-01] Processing requests...",
        "backups/database-snapshot.sql": b"-- Database Backup\nCREATE TABLE users (id INT, name VARCHAR(255));"
    }
    
    for file_key, content in files.items():
        resp = requests.put(
            f"{BASE_URL}/{bucket_name}/{file_key}",
            data=content,
            headers={"Content-Type": "application/octet-stream"}
        )
        if resp.status_code == 200:
            etag = resp.headers.get('ETag', 'N/A')
            print(f"✅ Uploaded: {file_key}")
            print(f"   ETag: {etag}, Size: {len(content)} bytes")
        else:
            print(f"❌ Failed: {file_key} ({resp.status_code})")
    
    # Step 3: Simulate archiving (lifecycle transition)
    print("\n🗄️  STEP 3: Archive Files (Lifecycle Transition)")
    print("-" * 70)
    print("ℹ️  In real S3, this happens automatically based on lifecycle rules")
    print("   Simulating by re-uploading with ARCHIVE storage class...\n")
    
    for file_key, content in files.items():
        resp = requests.put(
            f"{BASE_URL}/{bucket_name}/{file_key}",
            data=content,
            headers={
                "Content-Type": "application/octet-stream",
                "x-amz-storage-class": "ARCHIVE"
            }
        )
        if resp.status_code == 200:
            print(f"✅ Archived: {file_key} → ARCHIVE storage class")
        else:
            print(f"❌ Failed to archive: {file_key}")
    
    # Step 4: Check status before reading
    print("\n🔍 STEP 4: Check Archive Status Before Reading")
    print("-" * 70)
    print("ℹ️  Best practice: Always check status before attempting to read\n")
    
    archived_files = []
    
    for file_key in files.keys():
        resp = requests.head(f"{BASE_URL}/{bucket_name}/{file_key}")
        
        if resp.status_code == 200:
            storage_class = resp.headers.get('x-amz-storage-class', 'UNKNOWN')
            archive_status = resp.headers.get('x-amz-archive-status', 'N/A')
            content_length = resp.headers.get('Content-Length', '0')
            
            print(f"📄 {file_key}")
            print(f"   Storage Class: {storage_class}")
            print(f"   Archive Status: {archive_status}")
            print(f"   Size: {content_length} bytes")
            
            if storage_class in ['ARCHIVE', 'GLACIER']:
                if archive_status == 'ARCHIVE_ACCESS':
                    print(f"   ⚠️  Action Required: File needs restoration!")
                    archived_files.append(file_key)
                elif archive_status == 'RESTORED':
                    print(f"   ✅ File is already restored and accessible")
                else:
                    print(f"   ℹ️  Status: {archive_status}")
            print()
    
    if not archived_files:
        print("ℹ️  No files need restoration")
        return True
    
    print(f"📊 Summary: {len(archived_files)} file(s) need restoration\n")
    
    # Step 5: Restore archived files
    print("♻️  STEP 5: Initiate Restore for Archived Files")
    print("-" * 70)
    
    restore_requests = {}
    
    for file_key in archived_files:
        print(f"Restoring: {file_key}")
        
        # Restore request XML (S3 standard format)
        restore_xml = '''<?xml version="1.0" encoding="UTF-8"?>
<RestoreRequest>
    <Days>7</Days>
    <GlacierJobParameters>
        <Tier>Expedited</Tier>
    </GlacierJobParameters>
</RestoreRequest>'''
        
        resp = requests.post(
            f"{BASE_URL}/{bucket_name}/{file_key}?restore",
            data=restore_xml.encode('utf-8'),
            headers={"Content-Type": "application/xml"}
        )
        
        if resp.status_code == 202:
            restore_output = resp.headers.get('x-amz-restore-output-path', 'N/A')
            print(f"   ✅ Restore initiated (HTTP 202 Accepted)")
            print(f"   📁 Output path: {restore_output}")
            restore_requests[file_key] = {
                'status': 'in-progress',
                'initiated_at': time.time()
            }
        elif resp.status_code == 200:
            print(f"   ✅ Already restored (HTTP 200)")
            restore_requests[file_key] = {'status': 'ready'}
        else:
            print(f"   ❌ Restore failed: HTTP {resp.status_code}")
            print(f"   Response: {resp.text[:200]}")
        print()
    
    # Step 6: Poll for restoration completion
    print("⏳ STEP 6: Poll for Restore Completion")
    print("-" * 70)
    print("ℹ️  In production, you would poll every few minutes/hours")
    print("   Here we simulate with shorter intervals...\n")
    
    max_polls = 5
    poll_interval = 2  # seconds (in production: 5-15 minutes)
    
    for poll_num in range(1, max_polls + 1):
        print(f"🔄 Poll #{poll_num}/{max_polls}")
        
        all_ready = True
        
        for file_key in archived_files:
            if restore_requests[file_key]['status'] == 'ready':
                print(f"   ✅ {file_key} - Already ready")
                continue
            
            # Check status via HEAD request
            resp = requests.head(f"{BASE_URL}/{bucket_name}/{file_key}")
            
            if resp.status_code == 200:
                archive_status = resp.headers.get('x-amz-archive-status', 'UNKNOWN')
                restore_header = resp.headers.get('x-amz-restore', '')
                
                if archive_status == 'RESTORED':
                    elapsed = time.time() - restore_requests[file_key]['initiated_at']
                    print(f"   ✅ {file_key} - RESTORED (took {elapsed:.1f}s)")
                    restore_requests[file_key]['status'] = 'ready'
                else:
                    print(f"   ⏳ {file_key} - Still restoring... ({archive_status})")
                    all_ready = False
            else:
                print(f"   ❌ {file_key} - HEAD failed: {resp.status_code}")
                all_ready = False
        
        print()
        
        if all_ready:
            print("🎉 All files restored and ready!")
            break
        
        if poll_num < max_polls:
            print(f"⏰ Waiting {poll_interval} seconds before next poll...\n")
            time.sleep(poll_interval)
    else:
        print("⚠️  Max polls reached. Some files may not be ready yet.\n")
    
    # Step 7: Download restored files
    print("⬇️  STEP 7: Download Restored Files")
    print("-" * 70)
    
    downloaded_files = {}
    
    for file_key in archived_files:
        if restore_requests[file_key]['status'] != 'ready':
            print(f"⏭️  Skipping {file_key} (not ready)")
            continue
        
        print(f"Downloading: {file_key}")
        
        resp = requests.get(f"{BASE_URL}/{bucket_name}/{file_key}")
        
        if resp.status_code == 200:
            downloaded_files[file_key] = resp.content
            
            storage_class = resp.headers.get('x-amz-storage-class', 'N/A')
            archive_status = resp.headers.get('x-amz-archive-status', 'N/A')
            etag = resp.headers.get('ETag', 'N/A')
            
            print(f"   ✅ Downloaded successfully")
            print(f"   Size: {len(resp.content)} bytes")
            print(f"   Storage Class: {storage_class}")
            print(f"   Archive Status: {archive_status}")
            print(f"   ETag: {etag}")
            
            # Show content preview
            preview = resp.content[:60].decode('utf-8', errors='ignore')
            if len(resp.content) > 60:
                preview += "..."
            print(f"   Preview: {preview}")
        else:
            print(f"   ❌ Download failed: HTTP {resp.status_code}")
        print()
    
    # Step 8: Verify data integrity
    print("✅ STEP 8: Verify Data Integrity")
    print("-" * 70)
    
    verified = 0
    
    for file_key in archived_files:
        if file_key in downloaded_files:
            original = files[file_key]
            downloaded = downloaded_files[file_key]
            
            if original == downloaded:
                print(f"✅ {file_key} - Content verified (matches original)")
                verified += 1
            else:
                print(f"❌ {file_key} - Content mismatch!")
                print(f"   Original: {len(original)} bytes")
                print(f"   Downloaded: {len(downloaded)} bytes")
        else:
            print(f"⚠️  {file_key} - Not downloaded")
    
    print()
    
    # Cleanup
    print("🗑️  STEP 9: Cleanup")
    print("-" * 70)
    
    for file_key in files.keys():
        requests.delete(f"{BASE_URL}/{bucket_name}/{file_key}")
        print(f"🗑️  Deleted: {file_key}")
    
    requests.delete(f"{BASE_URL}/{bucket_name}")
    print(f"🗑️  Deleted bucket: {bucket_name}")
    
    # Final summary
    print("\n" + "=" * 70)
    print("  📊 Archive Workflow Test Results")
    print("=" * 70)
    print(f"  Files uploaded:        {len(files)}")
    print(f"  Files archived:        {len(archived_files)}")
    print(f"  Restore requests:      {len(restore_requests)}")
    print(f"  Files downloaded:      {len(downloaded_files)}")
    print(f"  Data verified:         {verified}/{len(archived_files)}")
    print(f"  Success rate:          {verified/len(archived_files)*100 if archived_files else 100:.1f}%")
    print("=" * 70)
    
    if verified == len(archived_files) and len(archived_files) > 0:
        print("\n✅ ALL TESTS PASSED! Archive workflow works correctly!")
        return True
    else:
        print("\n⚠️  Some tests failed or incomplete")
        return False


if __name__ == "__main__":
    print("\n" + "=" * 70)
    print("  Archive Workflow Test - Standalone")
    print("  Server: http://localhost:5000")
    print("=" * 70)
    
    try:
        success = test_archive_workflow()
        print("\n" + "=" * 70)
        if success:
            print("  🎉 Test completed successfully!")
        else:
            print("  ⚠️  Test completed with issues")
        print("=" * 70 + "\n")
        sys.exit(0 if success else 1)
        
    except requests.exceptions.ConnectionError:
        print("\n❌ ERROR: Cannot connect to server at http://localhost:5000")
        print("Please start the server first: python mock_s3_server.py\n")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n\n⚠️  Test interrupted by user\n")
        sys.exit(130)
    except Exception as e:
        print(f"\n❌ ERROR: {e}\n")
        import traceback
        traceback.print_exc()
        sys.exit(1)
