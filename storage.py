"""
Mock Storage - In-memory storage for mock S3 server
Stores buckets, objects, policies, ACLs, and other S3 configurations
"""

from datetime import datetime
import hashlib
import uuid
from typing import Dict, List, Optional, Any


class MockStorage:
    """In-memory storage backend for mock S3 server"""
    
    def __init__(self):
        # Main storage structures
        self.buckets: Dict[str, Dict] = {}
        self.objects: Dict[str, Dict[str, Dict]] = {}  # bucket -> object_key -> object_data
        
        # Bucket configurations
        self.bucket_policies: Dict[str, Dict] = {}
        self.bucket_acls: Dict[str, Any] = {}
        self.bucket_lifecycles: Dict[str, Any] = {}
        self.bucket_intelligent_tiering: Dict[str, Dict[str, Any]] = {}
        self.bucket_versioning: Dict[str, Dict] = {}
        
        # Object configurations
        self.object_acls: Dict[str, Dict[str, Any]] = {}
        
        # Multipart uploads
        self.multipart_uploads: Dict[str, Dict] = {}
        self.multipart_parts: Dict[str, Dict[int, Dict]] = {}  # upload_id -> part_number -> part_data
    
    # ============================================
    # Bucket Operations
    # ============================================
    
    def list_buckets(self) -> List[Dict]:
        """List all buckets"""
        return [
            {
                'name': name,
                'creation_date': data['creation_date']
            }
            for name, data in self.buckets.items()
        ]
    
    def create_bucket(self, bucket_name: str) -> None:
        """Create a new bucket"""
        if bucket_name in self.buckets:
            raise Exception("BucketAlreadyExists")
        
        self.buckets[bucket_name] = {
            'creation_date': datetime.utcnow().isoformat() + 'Z',
            'owner': 'mock-owner'
        }
        self.objects[bucket_name] = {}
    
    def bucket_exists(self, bucket_name: str) -> bool:
        """Check if bucket exists"""
        return bucket_name in self.buckets
    
    def delete_bucket(self, bucket_name: str) -> None:
        """Delete a bucket"""
        if bucket_name not in self.buckets:
            raise Exception("NoSuchBucket")
        
        if self.objects.get(bucket_name):
            raise Exception("BucketNotEmpty")
        
        del self.buckets[bucket_name]
        del self.objects[bucket_name]
        
        # Clean up associated configurations
        self.bucket_policies.pop(bucket_name, None)
        self.bucket_acls.pop(bucket_name, None)
        self.bucket_lifecycles.pop(bucket_name, None)
        self.bucket_intelligent_tiering.pop(bucket_name, None)
        self.bucket_versioning.pop(bucket_name, None)
    
    # ============================================
    # Object Operations
    # ============================================
    
    def list_objects(self, bucket_name: str, prefix: str = '', delimiter: str = '', 
                     max_keys: int = 1000, marker: str = '') -> List[Dict]:
        """List objects in a bucket"""
        if bucket_name not in self.buckets:
            raise Exception("NoSuchBucket")
        
        objects = self.objects.get(bucket_name, {})
        result = []
        
        for key, obj_data in sorted(objects.items()):
            if prefix and not key.startswith(prefix):
                continue
            if marker and key <= marker:
                continue
            
            result.append({
                'key': key,
                'last_modified': obj_data['last_modified'],
                'etag': obj_data['etag'],
                'size': len(obj_data['content']),
                'storage_class': obj_data['storage_class']
            })
            
            if len(result) >= max_keys:
                break
        
        return result
    
    def put_object(self, bucket_name: str, object_key: str, content: bytes,
                   content_type: str, storage_class: str, metadata: Dict) -> str:
        """Store an object"""
        if bucket_name not in self.buckets:
            raise Exception("NoSuchBucket")
        
        etag = hashlib.md5(content).hexdigest()
        
        self.objects[bucket_name][object_key] = {
            'content': content,
            'content_type': content_type,
            'storage_class': storage_class,
            'metadata': metadata,
            'etag': etag,
            'last_modified': datetime.utcnow().strftime('%a, %d %b %Y %H:%M:%S GMT'),
            'archive_status': 'ARCHIVE_ACCESS' if storage_class in ['ARCHIVE', 'GLACIER'] else None,
            'real_storage_class': storage_class
        }
        
        return etag
    
    def get_object(self, bucket_name: str, object_key: str) -> Optional[Dict]:
        """Retrieve an object"""
        if bucket_name not in self.buckets:
            raise Exception("NoSuchBucket")
        
        return self.objects.get(bucket_name, {}).get(object_key)
    
    def delete_object(self, bucket_name: str, object_key: str) -> None:
        """Delete an object"""
        if bucket_name not in self.buckets:
            raise Exception("NoSuchBucket")
        
        self.objects.get(bucket_name, {}).pop(object_key, None)
    
    def restore_object(self, bucket_name: str, object_key: str, restore_request: bytes) -> None:
        """Restore an archived object"""
        obj = self.get_object(bucket_name, object_key)
        if obj:
            obj['archive_status'] = 'RESTORED'
    
    # ============================================
    # Bucket Policy Operations
    # ============================================
    
    def get_bucket_policy(self, bucket_name: str) -> Dict:
        """Get bucket policy"""
        if bucket_name not in self.buckets:
            raise Exception("NoSuchBucket")
        
        return self.bucket_policies.get(bucket_name, {
            "Version": "2012-10-17",
            "Statement": []
        })
    
    def set_bucket_policy(self, bucket_name: str, policy: Dict) -> None:
        """Set bucket policy"""
        if bucket_name not in self.buckets:
            raise Exception("NoSuchBucket")
        
        self.bucket_policies[bucket_name] = policy
    
    def delete_bucket_policy(self, bucket_name: str) -> None:
        """Delete bucket policy"""
        self.bucket_policies.pop(bucket_name, None)
    
    # ============================================
    # ACL Operations
    # ============================================
    
    def get_bucket_acl(self, bucket_name: str) -> Dict:
        """Get bucket ACL"""
        if bucket_name not in self.buckets:
            raise Exception("NoSuchBucket")
        
        return self.bucket_acls.get(bucket_name, {
            'owner': 'mock-owner',
            'grants': []
        })
    
    def set_bucket_acl(self, bucket_name: str, acl_data: bytes) -> None:
        """Set bucket ACL"""
        if bucket_name not in self.buckets:
            raise Exception("NoSuchBucket")
        
        self.bucket_acls[bucket_name] = {'owner': 'mock-owner', 'grants': []}
    
    def get_object_acl(self, bucket_name: str, object_key: str) -> Dict:
        """Get object ACL"""
        key = f"{bucket_name}/{object_key}"
        return self.object_acls.get(key, {
            'owner': 'mock-owner',
            'grants': []
        })
    
    def set_object_acl(self, bucket_name: str, object_key: str, acl_data: bytes) -> None:
        """Set object ACL"""
        key = f"{bucket_name}/{object_key}"
        self.object_acls[key] = {'owner': 'mock-owner', 'grants': []}
    
    # ============================================
    # Lifecycle Operations
    # ============================================
    
    def get_bucket_lifecycle(self, bucket_name: str) -> Dict:
        """Get bucket lifecycle configuration"""
        if bucket_name not in self.buckets:
            raise Exception("NoSuchBucket")
        
        return self.bucket_lifecycles.get(bucket_name, {'rules': []})
    
    def set_bucket_lifecycle(self, bucket_name: str, lifecycle_data: bytes) -> None:
        """Set bucket lifecycle configuration"""
        if bucket_name not in self.buckets:
            raise Exception("NoSuchBucket")
        
        self.bucket_lifecycles[bucket_name] = {'rules': []}
    
    def delete_bucket_lifecycle(self, bucket_name: str) -> None:
        """Delete bucket lifecycle configuration"""
        self.bucket_lifecycles.pop(bucket_name, None)
    
    # ============================================
    # Intelligent Tiering Operations
    # ============================================
    
    def get_intelligent_tiering_config(self, bucket_name: str, config_id: str) -> Dict:
        """Get intelligent tiering configuration"""
        if bucket_name not in self.buckets:
            raise Exception("NoSuchBucket")
        
        configs = self.bucket_intelligent_tiering.get(bucket_name, {})
        return configs.get(config_id, {})
    
    def list_intelligent_tiering_configs(self, bucket_name: str) -> List[Dict]:
        """List intelligent tiering configurations"""
        if bucket_name not in self.buckets:
            raise Exception("NoSuchBucket")
        
        return list(self.bucket_intelligent_tiering.get(bucket_name, {}).values())
    
    def set_intelligent_tiering_config(self, bucket_name: str, config_id: str, config_data: bytes) -> None:
        """Set intelligent tiering configuration"""
        if bucket_name not in self.buckets:
            raise Exception("NoSuchBucket")
        
        if bucket_name not in self.bucket_intelligent_tiering:
            self.bucket_intelligent_tiering[bucket_name] = {}
        
        self.bucket_intelligent_tiering[bucket_name][config_id] = {
            'id': config_id,
            'status': 'Enabled'
        }
    
    def delete_intelligent_tiering_config(self, bucket_name: str, config_id: str) -> None:
        """Delete intelligent tiering configuration"""
        if bucket_name in self.bucket_intelligent_tiering:
            self.bucket_intelligent_tiering[bucket_name].pop(config_id, None)
    
    # ============================================
    # Versioning Operations
    # ============================================
    
    def get_bucket_versioning(self, bucket_name: str) -> Dict:
        """Get bucket versioning configuration"""
        if bucket_name not in self.buckets:
            raise Exception("NoSuchBucket")
        
        return self.bucket_versioning.get(bucket_name, {'status': 'Disabled'})
    
    def set_bucket_versioning(self, bucket_name: str, versioning_data: bytes) -> None:
        """Set bucket versioning configuration"""
        if bucket_name not in self.buckets:
            raise Exception("NoSuchBucket")
        
        self.bucket_versioning[bucket_name] = {'status': 'Enabled'}
    
    # ============================================
    # Multipart Upload Operations
    # ============================================
    
    def list_multipart_uploads(self, bucket_name: str) -> List[Dict]:
        """List multipart uploads"""
        if bucket_name not in self.buckets:
            raise Exception("NoSuchBucket")
        
        return [
            upload for upload in self.multipart_uploads.values()
            if upload['bucket'] == bucket_name
        ]
    
    def initiate_multipart_upload(self, bucket_name: str, object_key: str, 
                                   storage_class: str, content_type: str) -> str:
        """Initiate a multipart upload"""
        if bucket_name not in self.buckets:
            raise Exception("NoSuchBucket")
        
        upload_id = str(uuid.uuid4())
        
        self.multipart_uploads[upload_id] = {
            'bucket': bucket_name,
            'key': object_key,
            'upload_id': upload_id,
            'storage_class': storage_class,
            'content_type': content_type,
            'initiated': datetime.utcnow().isoformat() + 'Z'
        }
        
        self.multipart_parts[upload_id] = {}
        
        return upload_id
    
    def upload_part(self, bucket_name: str, object_key: str, upload_id: str, 
                    part_number: int, content: bytes) -> str:
        """Upload a part"""
        if upload_id not in self.multipart_uploads:
            raise Exception("NoSuchUpload")
        
        etag = hashlib.md5(content).hexdigest()
        
        self.multipart_parts[upload_id][part_number] = {
            'part_number': part_number,
            'etag': etag,
            'content': content,
            'size': len(content)
        }
        
        return etag
    
    def complete_multipart_upload(self, bucket_name: str, object_key: str, 
                                   upload_id: str, parts_xml: bytes) -> str:
        """Complete a multipart upload"""
        if upload_id not in self.multipart_uploads:
            raise Exception("NoSuchUpload")
        
        upload = self.multipart_uploads[upload_id]
        parts = self.multipart_parts[upload_id]
        
        # Combine all parts
        combined_content = b''.join(
            part['content'] for _, part in sorted(parts.items())
        )
        
        etag = hashlib.md5(combined_content).hexdigest()
        
        # Create the final object
        self.put_object(
            bucket_name, 
            object_key, 
            combined_content, 
            upload['content_type'],
            upload['storage_class'],
            {}
        )
        
        # Clean up
        del self.multipart_uploads[upload_id]
        del self.multipart_parts[upload_id]
        
        return etag
    
    def abort_multipart_upload(self, bucket_name: str, object_key: str, upload_id: str) -> None:
        """Abort a multipart upload"""
        self.multipart_uploads.pop(upload_id, None)
        self.multipart_parts.pop(upload_id, None)
    
    def list_parts(self, bucket_name: str, object_key: str, upload_id: str) -> List[Dict]:
        """List parts of a multipart upload"""
        if upload_id not in self.multipart_uploads:
            raise Exception("NoSuchUpload")
        
        parts = self.multipart_parts.get(upload_id, {})
        
        return [
            {
                'part_number': part_number,
                'etag': part['etag'],
                'size': part['size']
            }
            for part_number, part in sorted(parts.items())
        ]
