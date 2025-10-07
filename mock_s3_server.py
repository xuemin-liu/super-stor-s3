"""
Mock S3 Server - A simple HTTP server that mimics AWS S3 API endpoints
Based on SuperStor S3 Interface Documentation v2.5.1
"""

from flask import Flask, request, Response, jsonify
from datetime import datetime
import uuid
import json
from functools import wraps
import os

# Import both storage backends
from storage import MockStorage
from sqlite_storage import SQLiteStorage
from responses import S3ResponseBuilder

app = Flask(__name__)

# Use SQLite storage by default, fallback to in-memory if specified
USE_SQLITE = os.environ.get('USE_MEMORY_STORAGE', 'false').lower() != 'true'
if USE_SQLITE:
    storage = SQLiteStorage('s3_data.db')
    print("📦 Using SQLite persistent storage (s3_data.db)")
else:
    storage = MockStorage()
    print("💾 Using in-memory storage (non-persistent)")

response_builder = S3ResponseBuilder()


def s3_response(func):
    """Decorator to handle S3-style responses"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            return response_builder.error_response(
                code="InternalError",
                message=str(e),
                status_code=500
            )
    return wrapper


# ============================================
# Service Operations
# ============================================

@app.route('/', methods=['GET'])
@s3_response
def list_buckets():
    """List all buckets"""
    buckets = storage.list_buckets()
    return response_builder.list_buckets_response(buckets)


# ============================================
# Bucket Operations
# ============================================

@app.route('/<bucket_name>', methods=['PUT'])
@s3_response
def create_bucket(bucket_name):
    """Create a new bucket"""
    storage.create_bucket(bucket_name)
    return Response(status=200)


@app.route('/<bucket_name>', methods=['HEAD'])
@s3_response
def head_bucket(bucket_name):
    """Check if bucket exists"""
    if storage.bucket_exists(bucket_name):
        return Response(status=200)
    return response_builder.error_response("NoSuchBucket", "The specified bucket does not exist", 404)


@app.route('/<bucket_name>', methods=['DELETE'])
@s3_response
def delete_bucket(bucket_name):
    """Delete a bucket"""
    storage.delete_bucket(bucket_name)
    return Response(status=204)


@app.route('/<bucket_name>', methods=['GET'])
@s3_response
def list_objects(bucket_name):
    """List objects in a bucket"""
    prefix = request.args.get('prefix', '')
    delimiter = request.args.get('delimiter', '')
    max_keys = int(request.args.get('max-keys', 1000))
    marker = request.args.get('marker', '')
    
    # Check for list-type=2 (V2 listing)
    list_type = request.args.get('list-type', '')
    
    objects = storage.list_objects(bucket_name, prefix, delimiter, max_keys, marker)
    
    if list_type == '2':
        return response_builder.list_objects_v2_response(bucket_name, objects, prefix, max_keys)
    else:
        return response_builder.list_objects_response(bucket_name, objects, prefix, max_keys)


# ============================================
# Bucket Policy Operations
# ============================================

@app.route('/<bucket_name>', methods=['GET', 'PUT', 'DELETE'])
@s3_response
def bucket_policy(bucket_name):
    """Get, Set, or Delete bucket policy"""
    if 'policy' not in request.args:
        return list_objects(bucket_name)
    
    if request.method == 'GET':
        policy = storage.get_bucket_policy(bucket_name)
        return Response(json.dumps(policy), mimetype='application/json')
    
    elif request.method == 'PUT':
        # Try to parse JSON from request body
        try:
            policy = request.get_json(force=True)
        except:
            policy = json.loads(request.data.decode('utf-8')) if request.data else {}
        storage.set_bucket_policy(bucket_name, policy)
        return Response(status=204)
    
    elif request.method == 'DELETE':
        storage.delete_bucket_policy(bucket_name)
        return Response(status=204)


# ============================================
# Bucket ACL Operations
# ============================================

@app.route('/<bucket_name>', methods=['GET', 'PUT'])
@s3_response
def bucket_acl(bucket_name):
    """Get or Set bucket ACL"""
    if 'acl' not in request.args:
        return list_objects(bucket_name)
    
    if request.method == 'GET':
        acl = storage.get_bucket_acl(bucket_name)
        return response_builder.acl_response(acl)
    
    elif request.method == 'PUT':
        acl_data = request.data
        storage.set_bucket_acl(bucket_name, acl_data)
        return Response(status=200)


# ============================================
# Bucket Lifecycle Operations
# ============================================

@app.route('/<bucket_name>', methods=['GET', 'PUT', 'DELETE'])
@s3_response
def bucket_lifecycle(bucket_name):
    """Get, Set, or Delete bucket lifecycle configuration"""
    if 'lifecycle' not in request.args:
        return list_objects(bucket_name)
    
    if request.method == 'GET':
        lifecycle = storage.get_bucket_lifecycle(bucket_name)
        return response_builder.lifecycle_response(lifecycle)
    
    elif request.method == 'PUT':
        lifecycle_data = request.data
        storage.set_bucket_lifecycle(bucket_name, lifecycle_data)
        return Response(status=200)
    
    elif request.method == 'DELETE':
        storage.delete_bucket_lifecycle(bucket_name)
        return Response(status=204)


# ============================================
# Bucket Intelligent Tiering Operations
# ============================================

@app.route('/<bucket_name>', methods=['GET', 'PUT', 'DELETE'])
@s3_response
def bucket_intelligent_tiering(bucket_name):
    """Get, Set, or Delete bucket intelligent tiering configuration"""
    if 'intelligent-tiering' not in request.args:
        return list_objects(bucket_name)
    
    config_id = request.args.get('id', '')
    
    if request.method == 'GET':
        if config_id:
            config = storage.get_intelligent_tiering_config(bucket_name, config_id)
            return response_builder.intelligent_tiering_response(config)
        else:
            configs = storage.list_intelligent_tiering_configs(bucket_name)
            return response_builder.list_intelligent_tiering_response(configs)
    
    elif request.method == 'PUT':
        config_data = request.data
        storage.set_intelligent_tiering_config(bucket_name, config_id, config_data)
        return Response(status=200)
    
    elif request.method == 'DELETE':
        storage.delete_intelligent_tiering_config(bucket_name, config_id)
        return Response(status=204)


# ============================================
# Bucket Versioning Operations
# ============================================

@app.route('/<bucket_name>', methods=['GET', 'PUT'])
@s3_response
def bucket_versioning(bucket_name):
    """Get or Set bucket versioning configuration"""
    if 'versioning' not in request.args:
        return list_objects(bucket_name)
    
    if request.method == 'GET':
        versioning = storage.get_bucket_versioning(bucket_name)
        return response_builder.versioning_response(versioning)
    
    elif request.method == 'PUT':
        versioning_data = request.data
        storage.set_bucket_versioning(bucket_name, versioning_data)
        return Response(status=200)


# ============================================
# Object Operations
# ============================================

@app.route('/<bucket_name>/<path:object_key>', methods=['PUT'])
@s3_response
def put_object(bucket_name, object_key):
    """Upload an object"""
    # Check if this is a multipart upload operation
    if 'uploadId' in request.args:
        return upload_part(bucket_name, object_key)
    
    content = request.data
    content_type = request.headers.get('Content-Type', 'application/octet-stream')
    storage_class = request.headers.get('x-amz-storage-class', 'STANDARD')
    metadata = {k: v for k, v in request.headers.items() if k.startswith('x-amz-meta-')}
    
    etag = storage.put_object(bucket_name, object_key, content, content_type, storage_class, metadata)
    
    response = Response(status=200)
    response.headers['ETag'] = f'"{etag}"'
    return response


@app.route('/<bucket_name>/<path:object_key>', methods=['GET'])
@s3_response
def get_object(bucket_name, object_key):
    """Download an object"""
    obj = storage.get_object(bucket_name, object_key)
    
    if not obj:
        return response_builder.error_response("NoSuchKey", "The specified key does not exist", 404)
    
    response = Response(obj['content'], mimetype=obj['content_type'])
    response.headers['ETag'] = f'"{obj["etag"]}"'
    response.headers['Last-Modified'] = obj['last_modified']
    response.headers['x-amz-storage-class'] = obj['storage_class']
    
    # Add archive status if applicable
    if obj.get('archive_status'):
        response.headers['x-amz-archive-status'] = obj['archive_status']
    
    for key, value in obj.get('metadata', {}).items():
        response.headers[key] = value
    
    return response


@app.route('/<bucket_name>/<path:object_key>', methods=['HEAD'])
@s3_response
def head_object(bucket_name, object_key):
    """Get object metadata"""
    obj = storage.get_object(bucket_name, object_key)
    
    if not obj:
        return response_builder.error_response("NoSuchKey", "The specified key does not exist", 404)
    
    response = Response(status=200)
    response.headers['Content-Length'] = str(len(obj['content']))
    response.headers['Content-Type'] = obj['content_type']
    response.headers['ETag'] = f'"{obj["etag"]}"'
    response.headers['Last-Modified'] = obj['last_modified']
    response.headers['x-amz-storage-class'] = obj['storage_class']
    
    # Add archive status if applicable
    if obj.get('archive_status'):
        response.headers['x-amz-archive-status'] = obj['archive_status']
    if obj.get('real_storage_class'):
        response.headers['x-amz-real-storage-class'] = obj['real_storage_class']
    
    for key, value in obj.get('metadata', {}).items():
        response.headers[key] = value
    
    return response


@app.route('/<bucket_name>/<path:object_key>', methods=['DELETE'])
@s3_response
def delete_object(bucket_name, object_key):
    """Delete an object"""
    storage.delete_object(bucket_name, object_key)
    return Response(status=204)


@app.route('/<bucket_name>/<path:object_key>', methods=['POST'])
@s3_response
def post_object_operations(bucket_name, object_key):
    """Handle POST operations: Restore, Initiate Multipart, Complete Multipart"""
    
    # Check for multipart upload initiation
    if 'uploads' in request.args:
        storage_class = request.headers.get('x-amz-storage-class', 'STANDARD')
        content_type = request.headers.get('Content-Type', 'application/octet-stream')
        upload_id = storage.initiate_multipart_upload(bucket_name, object_key, storage_class, content_type)
        return response_builder.initiate_multipart_upload_response(bucket_name, object_key, upload_id)
    
    # Check for complete multipart upload
    if 'uploadId' in request.args:
        upload_id = request.args.get('uploadId')
        parts_xml = request.data
        etag = storage.complete_multipart_upload(bucket_name, object_key, upload_id, parts_xml)
        return response_builder.complete_multipart_upload_response(bucket_name, object_key, etag)
    
    # Check for restore operation
    if 'restore' in request.args:
        restore_request = request.data
        storage.restore_object(bucket_name, object_key, restore_request)
        response = Response(status=202)
        response.headers['x-amz-restore-output-path'] = f's3://{bucket_name}/restore-output/'
        return response
    
    # Unknown POST operation
    return Response(status=400)


# ============================================
# Multipart Upload Operations
# ============================================

@app.route('/<bucket_name>', methods=['GET'])
@s3_response
def list_multipart_uploads(bucket_name):
    """List multipart uploads"""
    if 'uploads' not in request.args:
        return list_objects(bucket_name)
    
    uploads = storage.list_multipart_uploads(bucket_name)
    return response_builder.list_multipart_uploads_response(bucket_name, uploads)


def upload_part(bucket_name, object_key):
    """Upload a part in multipart upload"""
    upload_id = request.args.get('uploadId')
    part_number = int(request.args.get('partNumber'))
    content = request.data
    
    etag = storage.upload_part(bucket_name, object_key, upload_id, part_number, content)
    
    response = Response(status=200)
    response.headers['ETag'] = f'"{etag}"'
    return response


@app.route('/<bucket_name>/<path:object_key>', methods=['DELETE'])
@s3_response
def abort_multipart_upload(bucket_name, object_key):
    """Abort a multipart upload"""
    if 'uploadId' not in request.args:
        return delete_object(bucket_name, object_key)
    
    upload_id = request.args.get('uploadId')
    storage.abort_multipart_upload(bucket_name, object_key, upload_id)
    return Response(status=204)


@app.route('/<bucket_name>/<path:object_key>', methods=['GET'])
@s3_response
def list_parts(bucket_name, object_key):
    """List parts of a multipart upload"""
    if 'uploadId' not in request.args:
        return get_object(bucket_name, object_key)
    
    upload_id = request.args.get('uploadId')
    parts = storage.list_parts(bucket_name, object_key, upload_id)
    return response_builder.list_parts_response(bucket_name, object_key, upload_id, parts)


# ============================================
# Object ACL Operations
# ============================================

@app.route('/<bucket_name>/<path:object_key>', methods=['GET', 'PUT'])
@s3_response
def object_acl(bucket_name, object_key):
    """Get or Set object ACL"""
    if 'acl' not in request.args:
        return get_object(bucket_name, object_key)
    
    if request.method == 'GET':
        acl = storage.get_object_acl(bucket_name, object_key)
        return response_builder.acl_response(acl)
    
    elif request.method == 'PUT':
        acl_data = request.data
        storage.set_object_acl(bucket_name, object_key, acl_data)
        return Response(status=200)


if __name__ == '__main__':
    print("=" * 60)
    print("Mock S3 Server Starting")
    print("=" * 60)
    print("Server will be available at: http://localhost:5000")
    
    # Get current working directory for storage location
    current_dir = os.path.abspath(os.getcwd())
    
    if USE_SQLITE:
        db_path = os.path.join(current_dir, 's3_data.db')
        print("\n💾 Storage Backend: SQLite persistent database")
        print(f"   📁 Database file: {db_path}")
        print(f"   ℹ️  File objects stored as BLOBs in database")
        print("   ✅ Data will survive server restarts")
        
        # Check if database exists
        if os.path.exists(db_path):
            db_size = os.path.getsize(db_path)
            if db_size < 1024:
                size_str = f"{db_size} bytes"
            elif db_size < 1024 * 1024:
                size_str = f"{db_size / 1024:.2f} KB"
            else:
                size_str = f"{db_size / (1024 * 1024):.2f} MB"
            print(f"   📊 Current database size: {size_str}")
        else:
            print(f"   📄 Database will be created on first use")
    else:
        print("\n💾 Storage Backend: In-memory (RAM)")
        print(f"   📁 Storage location: Process memory")
        print(f"   ℹ️  Files stored in Python dictionaries")
        print("   ⚠️  Data will be lost on server restart")
    
    print("\nSupported operations:")
    print("  - Bucket: List, Create, Delete, Head, Policy, ACL, Lifecycle")
    print("  - Object: Put, Get, Head, Delete, List, Restore, ACL")
    print("  - Multipart: Initiate, Upload Part, Complete, Abort, List")
    print("  - Advanced: Intelligent Tiering, Versioning")
    print("\n💡 Tip: Set USE_MEMORY_STORAGE=true to use in-memory storage")
    print("=" * 60)
    app.run(host='0.0.0.0', port=5000, debug=True)
