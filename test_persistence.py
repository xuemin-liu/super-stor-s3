"""
Test SQLite Persistence
Verifies that data survives server restarts
"""

import requests
import time
import subprocess
import sys
import os

BASE_URL = "http://localhost:5000"

def wait_for_server(timeout=10):
    """Wait for server to be ready"""
    print("Waiting for server to start...", end="", flush=True)
    start = time.time()
    while time.time() - start < timeout:
        try:
            requests.get(BASE_URL, timeout=1)
            print(" ✅ Ready!")
            return True
        except:
            print(".", end="", flush=True)
            time.sleep(0.5)
    print(" ❌ Timeout!")
    return False


def test_persistence():
    """Test that data persists across server restarts"""
    print("\n" + "=" * 70)
    print("  SQLite Persistence Test")
    print("=" * 70)
    
    # Delete existing database to start fresh
    if os.path.exists('s3_data.db'):
        os.remove('s3_data.db')
        print("🗑️  Deleted existing database for clean test")
    
    print("\n📝 Phase 1: Create Data")
    print("-" * 70)
    
    # Create bucket
    print("Creating bucket 'persistent-bucket'...")
    resp = requests.put(f"{BASE_URL}/persistent-bucket")
    if resp.status_code == 200:
        print("✅ Bucket created")
    else:
        print(f"❌ Failed: {resp.status_code}")
        return False
    
    # Upload object 1
    print("Uploading 'file1.txt'...")
    resp = requests.put(
        f"{BASE_URL}/persistent-bucket/file1.txt",
        data=b"This is file 1 - should persist!",
        headers={"Content-Type": "text/plain"}
    )
    if resp.status_code == 200:
        etag1 = resp.headers.get('ETag')
        print(f"✅ File uploaded (ETag: {etag1})")
    else:
        print(f"❌ Failed: {resp.status_code}")
        return False
    
    # Upload object 2 with ARCHIVE storage class
    print("Uploading 'archive.txt' with ARCHIVE storage class...")
    resp = requests.put(
        f"{BASE_URL}/persistent-bucket/archive.txt",
        data=b"Archived data that should persist",
        headers={
            "Content-Type": "text/plain",
            "x-amz-storage-class": "ARCHIVE"
        }
    )
    if resp.status_code == 200:
        print("✅ Archive file uploaded")
    else:
        print(f"❌ Failed: {resp.status_code}")
        return False
    
    # Set bucket policy
    print("Setting bucket policy...")
    policy = {
        "Version": "2012-10-17",
        "Statement": [{
            "Effect": "Allow",
            "Principal": "*",
            "Action": "s3:GetObject",
            "Resource": "arn:aws:s3:::persistent-bucket/*"
        }]
    }
    resp = requests.put(
        f"{BASE_URL}/persistent-bucket?policy",
        json=policy
    )
    if resp.status_code == 204:
        print("✅ Policy set")
    else:
        print(f"❌ Failed: {resp.status_code}")
        return False
    
    # Verify data before restart
    print("\nVerifying data before restart...")
    resp = requests.get(f"{BASE_URL}/persistent-bucket")
    if resp.status_code == 200 and 'file1.txt' in resp.text and 'archive.txt' in resp.text:
        print("✅ Both files listed")
    else:
        print("❌ Files not found")
        return False
    
    print("\n⏸️  Phase 2: Server Restart")
    print("-" * 70)
    print("❗ MANUAL STEP REQUIRED:")
    print("   1. Stop the server (Ctrl+C in server terminal)")
    print("   2. Restart it: python mock_s3_server.py")
    print("   3. Press Enter here when server is back up...")
    input()
    
    if not wait_for_server():
        print("❌ Server didn't start in time")
        return False
    
    print("\n🔍 Phase 3: Verify Data After Restart")
    print("-" * 70)
    
    # Check if bucket still exists
    print("Checking if bucket exists...")
    resp = requests.head(f"{BASE_URL}/persistent-bucket")
    if resp.status_code == 200:
        print("✅ Bucket still exists")
    else:
        print(f"❌ Bucket not found: {resp.status_code}")
        return False
    
    # List objects
    print("Listing objects...")
    resp = requests.get(f"{BASE_URL}/persistent-bucket")
    if resp.status_code == 200:
        if 'file1.txt' in resp.text and 'archive.txt' in resp.text:
            print("✅ Both files still listed")
        else:
            print("❌ Files not found in listing")
            print(resp.text[:500])
            return False
    else:
        print(f"❌ Failed to list: {resp.status_code}")
        return False
    
    # Download file1
    print("Downloading 'file1.txt'...")
    resp = requests.get(f"{BASE_URL}/persistent-bucket/file1.txt")
    if resp.status_code == 200:
        if resp.text == "This is file 1 - should persist!":
            print(f"✅ File content correct: '{resp.text}'")
        else:
            print(f"❌ Wrong content: '{resp.text}'")
            return False
    else:
        print(f"❌ Failed to download: {resp.status_code}")
        return False
    
    # Check archive file
    print("Checking archive file metadata...")
    resp = requests.head(f"{BASE_URL}/persistent-bucket/archive.txt")
    if resp.status_code == 200:
        storage_class = resp.headers.get('x-amz-storage-class')
        if storage_class == 'ARCHIVE':
            print(f"✅ Storage class preserved: {storage_class}")
        else:
            print(f"❌ Wrong storage class: {storage_class}")
            return False
    else:
        print(f"❌ Failed to head: {resp.status_code}")
        return False
    
    # Check policy
    print("Checking bucket policy...")
    resp = requests.get(f"{BASE_URL}/persistent-bucket?policy")
    if resp.status_code == 200:
        retrieved_policy = resp.json()
        if retrieved_policy.get('Version') == '2012-10-17':
            print("✅ Policy preserved")
        else:
            print(f"❌ Wrong policy: {retrieved_policy}")
            return False
    else:
        print(f"❌ Failed to get policy: {resp.status_code}")
        return False
    
    print("\n✅ Phase 4: Additional Operations")
    print("-" * 70)
    
    # Create another bucket after restart
    print("Creating new bucket 'post-restart-bucket'...")
    resp = requests.put(f"{BASE_URL}/post-restart-bucket")
    if resp.status_code == 200:
        print("✅ New bucket created after restart")
    else:
        print(f"❌ Failed: {resp.status_code}")
        return False
    
    # List all buckets
    print("Listing all buckets...")
    resp = requests.get(BASE_URL)
    if resp.status_code == 200:
        if 'persistent-bucket' in resp.text and 'post-restart-bucket' in resp.text:
            print("✅ Both buckets listed (old + new)")
        else:
            print("❌ Not all buckets found")
            return False
    else:
        print(f"❌ Failed: {resp.status_code}")
        return False
    
    print("\n" + "=" * 70)
    print("🎉 PERSISTENCE TEST PASSED!")
    print("=" * 70)
    print("\n✅ All data survived server restart:")
    print("   • Buckets")
    print("   • Objects and their content")
    print("   • Storage classes")
    print("   • Bucket policies")
    print("   • Metadata")
    print("\n📊 Database file: s3_data.db")
    print("=" * 70)
    return True


if __name__ == "__main__":
    try:
        success = test_persistence()
        sys.exit(0 if success else 1)
    except requests.exceptions.ConnectionError:
        print("\n❌ ERROR: Cannot connect to server at http://localhost:5000")
        print("Please start the server first: python mock_s3_server.py\n")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ ERROR: {e}\n")
        import traceback
        traceback.print_exc()
        sys.exit(1)
