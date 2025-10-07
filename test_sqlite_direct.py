"""
Automated Persistence Test
Tests data persistence by directly using the SQLite storage class
"""

import os
import sys

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sqlite_storage import SQLiteStorage

def test_sqlite_persistence():
    """Test SQLite storage persistence"""
    print("=" * 70)
    print("  SQLite Storage Persistence Test (Direct)")
    print("=" * 70)
    
    # Clean up
    db_file = "test_persistence.db"
    if os.path.exists(db_file):
        os.remove(db_file)
        print(f"🗑️  Removed existing {db_file}")
    
    print("\n📝 Phase 1: Create and Store Data")
    print("-" * 70)
    
    # Create storage instance
    storage1 = SQLiteStorage(db_file)
    print("✅ Created SQLiteStorage instance #1")
    
    # Create bucket
    storage1.create_bucket("test-bucket")
    print("✅ Created bucket 'test-bucket'")
    
    # Store objects
    etag1 = storage1.put_object(
        "test-bucket",
        "file1.txt",
        b"Hello from file 1!",
        "text/plain",
        "STANDARD",
        {"x-amz-meta-author": "test"}
    )
    print(f"✅ Stored 'file1.txt' (ETag: {etag1})")
    
    etag2 = storage1.put_object(
        "test-bucket",
        "archive.dat",
        b"Archived binary data",
        "application/octet-stream",
        "ARCHIVE",
        {}
    )
    print(f"✅ Stored 'archive.dat' with ARCHIVE storage class (ETag: {etag2})")
    
    # Set policy
    policy = {
        "Version": "2012-10-17",
        "Statement": [{"Effect": "Allow", "Action": "s3:GetObject"}]
    }
    storage1.set_bucket_policy("test-bucket", policy)
    print("✅ Set bucket policy")
    
    # Verify data with first instance
    buckets = storage1.list_buckets()
    objects = storage1.list_objects("test-bucket")
    print(f"✅ Verified: {len(buckets)} bucket(s), {len(objects)} object(s)")
    
    # Close first instance (simulate server restart)
    del storage1
    print("\n💥 Destroyed storage instance #1 (simulating server restart)")
    
    print("\n🔄 Phase 2: Reload and Verify Persistence")
    print("-" * 70)
    
    # Create new storage instance (simulates server restart)
    storage2 = SQLiteStorage(db_file)
    print("✅ Created NEW SQLiteStorage instance #2")
    
    # Check if bucket exists
    if storage2.bucket_exists("test-bucket"):
        print("✅ Bucket 'test-bucket' still exists")
    else:
        print("❌ Bucket not found!")
        return False
    
    # List buckets
    buckets = storage2.list_buckets()
    if len(buckets) == 1 and buckets[0]['name'] == 'test-bucket':
        print(f"✅ Bucket list correct: {[b['name'] for b in buckets]}")
    else:
        print(f"❌ Wrong buckets: {buckets}")
        return False
    
    # List objects
    objects = storage2.list_objects("test-bucket")
    if len(objects) == 2:
        keys = [obj['key'] for obj in objects]
        print(f"✅ Found {len(objects)} objects: {keys}")
    else:
        print(f"❌ Wrong number of objects: {len(objects)}")
        return False
    
    # Retrieve file1
    obj1 = storage2.get_object("test-bucket", "file1.txt")
    if obj1 and obj1['content'] == b"Hello from file 1!":
        print(f"✅ file1.txt content correct: {obj1['content'].decode()}")
        print(f"   Storage class: {obj1['storage_class']}")
        print(f"   Metadata: {obj1['metadata']}")
    else:
        print(f"❌ file1.txt wrong or missing: {obj1}")
        return False
    
    # Retrieve archive file
    obj2 = storage2.get_object("test-bucket", "archive.dat")
    if obj2 and obj2['storage_class'] == 'ARCHIVE':
        print(f"✅ archive.dat retrieved correctly")
        print(f"   Storage class: {obj2['storage_class']}")
        print(f"   Archive status: {obj2['archive_status']}")
    else:
        print(f"❌ archive.dat wrong or missing: {obj2}")
        return False
    
    # Check policy
    retrieved_policy = storage2.get_bucket_policy("test-bucket")
    if retrieved_policy.get('Version') == '2012-10-17':
        print(f"✅ Policy preserved: {retrieved_policy}")
    else:
        print(f"❌ Policy wrong: {retrieved_policy}")
        return False
    
    print("\n📊 Phase 3: Additional Operations on Persisted Data")
    print("-" * 70)
    
    # Add another object
    etag3 = storage2.put_object(
        "test-bucket",
        "file2.txt",
        b"Added after 'restart'",
        "text/plain",
        "STANDARD",
        {}
    )
    print(f"✅ Added new object 'file2.txt' (ETag: {etag3})")
    
    # Verify all 3 objects
    objects = storage2.list_objects("test-bucket")
    if len(objects) == 3:
        keys = sorted([obj['key'] for obj in objects])
        print(f"✅ Now have {len(objects)} objects: {keys}")
    else:
        print(f"❌ Expected 3 objects, got {len(objects)}")
        return False
    
    # Update existing object
    new_etag = storage2.put_object(
        "test-bucket",
        "file1.txt",
        b"Updated content!",
        "text/plain",
        "STANDARD",
        {}
    )
    print(f"✅ Updated 'file1.txt' (new ETag: {new_etag})")
    
    # Verify update
    updated_obj = storage2.get_object("test-bucket", "file1.txt")
    if updated_obj['content'] == b"Updated content!":
        print(f"✅ Update verified: {updated_obj['content'].decode()}")
    else:
        print(f"❌ Update failed: {updated_obj['content']}")
        return False
    
    # Delete one object
    storage2.delete_object("test-bucket", "file2.txt")
    print("✅ Deleted 'file2.txt'")
    
    # Verify deletion
    objects = storage2.list_objects("test-bucket")
    if len(objects) == 2 and 'file2.txt' not in [o['key'] for o in objects]:
        print(f"✅ Deletion verified: {[o['key'] for o in objects]}")
    else:
        print(f"❌ Deletion failed: {[o['key'] for o in objects]}")
        return False
    
    print("\n" + "=" * 70)
    print("🎉 ALL PERSISTENCE TESTS PASSED!")
    print("=" * 70)
    print("\n✅ SQLite storage successfully:")
    print("   • Stored data to disk")
    print("   • Survived 'restart' (new instance)")
    print("   • Preserved all attributes (storage class, metadata, etc.)")
    print("   • Supports all CRUD operations")
    print(f"\n📊 Database file: {db_file}")
    print(f"   Size: {os.path.getsize(db_file):,} bytes")
    print("=" * 70)
    
    # Cleanup
    del storage2
    try:
        if os.path.exists(db_file):
            # Close any open connections
            import time
            time.sleep(0.1)
            os.remove(db_file)
            print(f"\n🗑️  Cleaned up {db_file}")
    except:
        print(f"\n⚠️  Could not remove {db_file} (file may be locked)")
    
    return True


if __name__ == "__main__":
    try:
        success = test_sqlite_persistence()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ ERROR: {e}\n")
        import traceback
        traceback.print_exc()
        sys.exit(1)
