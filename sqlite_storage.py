"""
SQLite Storage Backend for Mock S3 Server
Provides persistent storage using SQLite database
"""

import sqlite3
import json
import hashlib
import uuid
from datetime import datetime
from typing import Dict, List, Optional, Any
from contextlib import contextmanager
import threading


class SQLiteStorage:
    """SQLite-based storage backend for mock S3 server with persistence"""
    
    def __init__(self, db_path: str = "s3_data.db"):
        self.db_path = db_path
        self.local = threading.local()  # Thread-local storage for connections
        self._init_database()
    
    @contextmanager
    def get_connection(self):
        """Get a thread-safe database connection"""
        if not hasattr(self.local, 'conn'):
            self.local.conn = sqlite3.connect(self.db_path, check_same_thread=False)
            self.local.conn.row_factory = sqlite3.Row
        
        try:
            yield self.local.conn
        except Exception:
            self.local.conn.rollback()
            raise
        else:
            self.local.conn.commit()
    
    def _init_database(self):
        """Initialize database schema"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Buckets table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS buckets (
                    name TEXT PRIMARY KEY,
                    creation_date TEXT NOT NULL,
                    owner TEXT DEFAULT 'mock-owner'
                )
            ''')
            
            # Objects table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS objects (
                    bucket_name TEXT NOT NULL,
                    object_key TEXT NOT NULL,
                    content BLOB NOT NULL,
                    content_type TEXT DEFAULT 'application/octet-stream',
                    storage_class TEXT DEFAULT 'STANDARD',
                    etag TEXT NOT NULL,
                    last_modified TEXT NOT NULL,
                    archive_status TEXT,
                    real_storage_class TEXT,
                    metadata TEXT,
                    PRIMARY KEY (bucket_name, object_key),
                    FOREIGN KEY (bucket_name) REFERENCES buckets(name) ON DELETE CASCADE
                )
            ''')
            
            # Bucket policies table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS bucket_policies (
                    bucket_name TEXT PRIMARY KEY,
                    policy_json TEXT NOT NULL,
                    FOREIGN KEY (bucket_name) REFERENCES buckets(name) ON DELETE CASCADE
                )
            ''')
            
            # Bucket ACLs table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS bucket_acls (
                    bucket_name TEXT PRIMARY KEY,
                    acl_data TEXT NOT NULL,
                    FOREIGN KEY (bucket_name) REFERENCES buckets(name) ON DELETE CASCADE
                )
            ''')
            
            # Object ACLs table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS object_acls (
                    bucket_name TEXT NOT NULL,
                    object_key TEXT NOT NULL,
                    acl_data TEXT NOT NULL,
                    PRIMARY KEY (bucket_name, object_key),
                    FOREIGN KEY (bucket_name, object_key) REFERENCES objects(bucket_name, object_key) ON DELETE CASCADE
                )
            ''')
            
            # Bucket lifecycle table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS bucket_lifecycles (
                    bucket_name TEXT PRIMARY KEY,
                    lifecycle_data TEXT NOT NULL,
                    FOREIGN KEY (bucket_name) REFERENCES buckets(name) ON DELETE CASCADE
                )
            ''')
            
            # Bucket intelligent tiering table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS intelligent_tiering (
                    bucket_name TEXT NOT NULL,
                    config_id TEXT NOT NULL,
                    config_data TEXT NOT NULL,
                    PRIMARY KEY (bucket_name, config_id),
                    FOREIGN KEY (bucket_name) REFERENCES buckets(name) ON DELETE CASCADE
                )
            ''')
            
            # Bucket versioning table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS bucket_versioning (
                    bucket_name TEXT PRIMARY KEY,
                    status TEXT DEFAULT 'Disabled',
                    FOREIGN KEY (bucket_name) REFERENCES buckets(name) ON DELETE CASCADE
                )
            ''')
            
            # Multipart uploads table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS multipart_uploads (
                    upload_id TEXT PRIMARY KEY,
                    bucket_name TEXT NOT NULL,
                    object_key TEXT NOT NULL,
                    storage_class TEXT DEFAULT 'STANDARD',
                    content_type TEXT DEFAULT 'application/octet-stream',
                    initiated TEXT NOT NULL,
                    FOREIGN KEY (bucket_name) REFERENCES buckets(name) ON DELETE CASCADE
                )
            ''')
            
            # Multipart upload parts table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS multipart_parts (
                    upload_id TEXT NOT NULL,
                    part_number INTEGER NOT NULL,
                    etag TEXT NOT NULL,
                    content BLOB NOT NULL,
                    size INTEGER NOT NULL,
                    PRIMARY KEY (upload_id, part_number),
                    FOREIGN KEY (upload_id) REFERENCES multipart_uploads(upload_id) ON DELETE CASCADE
                )
            ''')
            
            # Create indexes for better performance
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_objects_bucket ON objects(bucket_name)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_multipart_uploads_bucket ON multipart_uploads(bucket_name)')
            
            conn.commit()
    
    # ============================================
    # Bucket Operations
    # ============================================
    
    def list_buckets(self) -> List[Dict]:
        """List all buckets"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT name, creation_date FROM buckets ORDER BY name')
            return [{'name': row['name'], 'creation_date': row['creation_date']} for row in cursor.fetchall()]
    
    def create_bucket(self, bucket_name: str) -> None:
        """Create a new bucket"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Check if bucket already exists
            cursor.execute('SELECT name FROM buckets WHERE name = ?', (bucket_name,))
            if cursor.fetchone():
                raise Exception("BucketAlreadyExists")
            
            creation_date = datetime.utcnow().isoformat() + 'Z'
            cursor.execute(
                'INSERT INTO buckets (name, creation_date, owner) VALUES (?, ?, ?)',
                (bucket_name, creation_date, 'mock-owner')
            )
    
    def bucket_exists(self, bucket_name: str) -> bool:
        """Check if bucket exists"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT 1 FROM buckets WHERE name = ?', (bucket_name,))
            return cursor.fetchone() is not None
    
    def delete_bucket(self, bucket_name: str) -> None:
        """Delete a bucket"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Check if bucket exists
            cursor.execute('SELECT name FROM buckets WHERE name = ?', (bucket_name,))
            if not cursor.fetchone():
                raise Exception("NoSuchBucket")
            
            # Check if bucket is empty
            cursor.execute('SELECT 1 FROM objects WHERE bucket_name = ? LIMIT 1', (bucket_name,))
            if cursor.fetchone():
                raise Exception("BucketNotEmpty")
            
            # Delete bucket (CASCADE will delete related records)
            cursor.execute('DELETE FROM buckets WHERE name = ?', (bucket_name,))
    
    # ============================================
    # Object Operations
    # ============================================
    
    def list_objects(self, bucket_name: str, prefix: str = '', delimiter: str = '', 
                     max_keys: int = 1000, marker: str = '') -> List[Dict]:
        """List objects in a bucket"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Check if bucket exists
            if not self.bucket_exists(bucket_name):
                raise Exception("NoSuchBucket")
            
            query = '''
                SELECT object_key, last_modified, etag, length(content) as size, storage_class
                FROM objects
                WHERE bucket_name = ?
            '''
            params = [bucket_name]
            
            if prefix:
                query += ' AND object_key LIKE ?'
                params.append(prefix + '%')
            
            if marker:
                query += ' AND object_key > ?'
                params.append(marker)
            
            query += ' ORDER BY object_key LIMIT ?'
            params.append(max_keys)
            
            cursor.execute(query, params)
            
            return [
                {
                    'key': row['object_key'],
                    'last_modified': row['last_modified'],
                    'etag': row['etag'],
                    'size': row['size'],
                    'storage_class': row['storage_class']
                }
                for row in cursor.fetchall()
            ]
    
    def put_object(self, bucket_name: str, object_key: str, content: bytes,
                   content_type: str, storage_class: str, metadata: Dict) -> str:
        """Store an object"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Check if bucket exists
            if not self.bucket_exists(bucket_name):
                raise Exception("NoSuchBucket")
            
            etag = hashlib.md5(content).hexdigest()
            last_modified = datetime.utcnow().strftime('%a, %d %b %Y %H:%M:%S GMT')
            archive_status = 'ARCHIVE_ACCESS' if storage_class in ['ARCHIVE', 'GLACIER'] else None
            metadata_json = json.dumps(metadata)
            
            # Insert or replace object
            cursor.execute('''
                INSERT OR REPLACE INTO objects 
                (bucket_name, object_key, content, content_type, storage_class, etag, 
                 last_modified, archive_status, real_storage_class, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (bucket_name, object_key, content, content_type, storage_class, etag,
                  last_modified, archive_status, storage_class, metadata_json))
            
            return etag
    
    def get_object(self, bucket_name: str, object_key: str) -> Optional[Dict]:
        """Retrieve an object"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT content, content_type, storage_class, etag, last_modified,
                       archive_status, real_storage_class, metadata
                FROM objects
                WHERE bucket_name = ? AND object_key = ?
            ''', (bucket_name, object_key))
            
            row = cursor.fetchone()
            if not row:
                return None
            
            return {
                'content': row['content'],
                'content_type': row['content_type'],
                'storage_class': row['storage_class'],
                'etag': row['etag'],
                'last_modified': row['last_modified'],
                'archive_status': row['archive_status'],
                'real_storage_class': row['real_storage_class'],
                'metadata': json.loads(row['metadata']) if row['metadata'] else {}
            }
    
    def delete_object(self, bucket_name: str, object_key: str) -> None:
        """Delete an object"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'DELETE FROM objects WHERE bucket_name = ? AND object_key = ?',
                (bucket_name, object_key)
            )
    
    def restore_object(self, bucket_name: str, object_key: str, restore_request: bytes) -> None:
        """Restore an archived object"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'UPDATE objects SET archive_status = ? WHERE bucket_name = ? AND object_key = ?',
                ('RESTORED', bucket_name, object_key)
            )
    
    # ============================================
    # Bucket Policy Operations
    # ============================================
    
    def get_bucket_policy(self, bucket_name: str) -> Dict:
        """Get bucket policy"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            if not self.bucket_exists(bucket_name):
                raise Exception("NoSuchBucket")
            
            cursor.execute('SELECT policy_json FROM bucket_policies WHERE bucket_name = ?', (bucket_name,))
            row = cursor.fetchone()
            
            if row:
                return json.loads(row['policy_json'])
            else:
                return {"Version": "2012-10-17", "Statement": []}
    
    def set_bucket_policy(self, bucket_name: str, policy: Dict) -> None:
        """Set bucket policy"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            if not self.bucket_exists(bucket_name):
                raise Exception("NoSuchBucket")
            
            policy_json = json.dumps(policy)
            cursor.execute(
                'INSERT OR REPLACE INTO bucket_policies (bucket_name, policy_json) VALUES (?, ?)',
                (bucket_name, policy_json)
            )
    
    def delete_bucket_policy(self, bucket_name: str) -> None:
        """Delete bucket policy"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM bucket_policies WHERE bucket_name = ?', (bucket_name,))
    
    # ============================================
    # ACL Operations
    # ============================================
    
    def get_bucket_acl(self, bucket_name: str) -> Dict:
        """Get bucket ACL"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            if not self.bucket_exists(bucket_name):
                raise Exception("NoSuchBucket")
            
            cursor.execute('SELECT acl_data FROM bucket_acls WHERE bucket_name = ?', (bucket_name,))
            row = cursor.fetchone()
            
            return json.loads(row['acl_data']) if row else {'owner': 'mock-owner', 'grants': []}
    
    def set_bucket_acl(self, bucket_name: str, acl_data: bytes) -> None:
        """Set bucket ACL"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            if not self.bucket_exists(bucket_name):
                raise Exception("NoSuchBucket")
            
            acl_json = json.dumps({'owner': 'mock-owner', 'grants': []})
            cursor.execute(
                'INSERT OR REPLACE INTO bucket_acls (bucket_name, acl_data) VALUES (?, ?)',
                (bucket_name, acl_json)
            )
    
    def get_object_acl(self, bucket_name: str, object_key: str) -> Dict:
        """Get object ACL"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'SELECT acl_data FROM object_acls WHERE bucket_name = ? AND object_key = ?',
                (bucket_name, object_key)
            )
            row = cursor.fetchone()
            
            return json.loads(row['acl_data']) if row else {'owner': 'mock-owner', 'grants': []}
    
    def set_object_acl(self, bucket_name: str, object_key: str, acl_data: bytes) -> None:
        """Set object ACL"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            acl_json = json.dumps({'owner': 'mock-owner', 'grants': []})
            cursor.execute(
                'INSERT OR REPLACE INTO object_acls (bucket_name, object_key, acl_data) VALUES (?, ?, ?)',
                (bucket_name, object_key, acl_json)
            )
    
    # ============================================
    # Lifecycle Operations
    # ============================================
    
    def get_bucket_lifecycle(self, bucket_name: str) -> Dict:
        """Get bucket lifecycle configuration"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            if not self.bucket_exists(bucket_name):
                raise Exception("NoSuchBucket")
            
            cursor.execute('SELECT lifecycle_data FROM bucket_lifecycles WHERE bucket_name = ?', (bucket_name,))
            row = cursor.fetchone()
            
            return json.loads(row['lifecycle_data']) if row else {'rules': []}
    
    def set_bucket_lifecycle(self, bucket_name: str, lifecycle_data: bytes) -> None:
        """Set bucket lifecycle configuration"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            if not self.bucket_exists(bucket_name):
                raise Exception("NoSuchBucket")
            
            lifecycle_json = json.dumps({'rules': []})
            cursor.execute(
                'INSERT OR REPLACE INTO bucket_lifecycles (bucket_name, lifecycle_data) VALUES (?, ?)',
                (bucket_name, lifecycle_json)
            )
    
    def delete_bucket_lifecycle(self, bucket_name: str) -> None:
        """Delete bucket lifecycle configuration"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM bucket_lifecycles WHERE bucket_name = ?', (bucket_name,))
    
    # ============================================
    # Intelligent Tiering Operations
    # ============================================
    
    def get_intelligent_tiering_config(self, bucket_name: str, config_id: str) -> Dict:
        """Get intelligent tiering configuration"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            if not self.bucket_exists(bucket_name):
                raise Exception("NoSuchBucket")
            
            cursor.execute(
                'SELECT config_data FROM intelligent_tiering WHERE bucket_name = ? AND config_id = ?',
                (bucket_name, config_id)
            )
            row = cursor.fetchone()
            
            return json.loads(row['config_data']) if row else {}
    
    def list_intelligent_tiering_configs(self, bucket_name: str) -> List[Dict]:
        """List intelligent tiering configurations"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            if not self.bucket_exists(bucket_name):
                raise Exception("NoSuchBucket")
            
            cursor.execute(
                'SELECT config_data FROM intelligent_tiering WHERE bucket_name = ?',
                (bucket_name,)
            )
            
            return [json.loads(row['config_data']) for row in cursor.fetchall()]
    
    def set_intelligent_tiering_config(self, bucket_name: str, config_id: str, config_data: bytes) -> None:
        """Set intelligent tiering configuration"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            if not self.bucket_exists(bucket_name):
                raise Exception("NoSuchBucket")
            
            config_json = json.dumps({'id': config_id, 'status': 'Enabled'})
            cursor.execute(
                'INSERT OR REPLACE INTO intelligent_tiering (bucket_name, config_id, config_data) VALUES (?, ?, ?)',
                (bucket_name, config_id, config_json)
            )
    
    def delete_intelligent_tiering_config(self, bucket_name: str, config_id: str) -> None:
        """Delete intelligent tiering configuration"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'DELETE FROM intelligent_tiering WHERE bucket_name = ? AND config_id = ?',
                (bucket_name, config_id)
            )
    
    # ============================================
    # Versioning Operations
    # ============================================
    
    def get_bucket_versioning(self, bucket_name: str) -> Dict:
        """Get bucket versioning configuration"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            if not self.bucket_exists(bucket_name):
                raise Exception("NoSuchBucket")
            
            cursor.execute('SELECT status FROM bucket_versioning WHERE bucket_name = ?', (bucket_name,))
            row = cursor.fetchone()
            
            return {'status': row['status']} if row else {'status': 'Disabled'}
    
    def set_bucket_versioning(self, bucket_name: str, versioning_data: bytes) -> None:
        """Set bucket versioning configuration"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            if not self.bucket_exists(bucket_name):
                raise Exception("NoSuchBucket")
            
            cursor.execute(
                'INSERT OR REPLACE INTO bucket_versioning (bucket_name, status) VALUES (?, ?)',
                (bucket_name, 'Enabled')
            )
    
    # ============================================
    # Multipart Upload Operations
    # ============================================
    
    def list_multipart_uploads(self, bucket_name: str) -> List[Dict]:
        """List multipart uploads"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            if not self.bucket_exists(bucket_name):
                raise Exception("NoSuchBucket")
            
            cursor.execute('''
                SELECT upload_id, object_key, storage_class, initiated
                FROM multipart_uploads
                WHERE bucket_name = ?
                ORDER BY initiated
            ''', (bucket_name,))
            
            return [
                {
                    'bucket': bucket_name,
                    'key': row['object_key'],
                    'upload_id': row['upload_id'],
                    'storage_class': row['storage_class'],
                    'initiated': row['initiated']
                }
                for row in cursor.fetchall()
            ]
    
    def initiate_multipart_upload(self, bucket_name: str, object_key: str, 
                                   storage_class: str, content_type: str) -> str:
        """Initiate a multipart upload"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            if not self.bucket_exists(bucket_name):
                raise Exception("NoSuchBucket")
            
            upload_id = str(uuid.uuid4())
            initiated = datetime.utcnow().isoformat() + 'Z'
            
            cursor.execute('''
                INSERT INTO multipart_uploads 
                (upload_id, bucket_name, object_key, storage_class, content_type, initiated)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (upload_id, bucket_name, object_key, storage_class, content_type, initiated))
            
            return upload_id
    
    def upload_part(self, bucket_name: str, object_key: str, upload_id: str, 
                    part_number: int, content: bytes) -> str:
        """Upload a part"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Check if upload exists
            cursor.execute('SELECT upload_id FROM multipart_uploads WHERE upload_id = ?', (upload_id,))
            if not cursor.fetchone():
                raise Exception("NoSuchUpload")
            
            etag = hashlib.md5(content).hexdigest()
            size = len(content)
            
            cursor.execute('''
                INSERT OR REPLACE INTO multipart_parts 
                (upload_id, part_number, etag, content, size)
                VALUES (?, ?, ?, ?, ?)
            ''', (upload_id, part_number, etag, content, size))
            
            return etag
    
    def complete_multipart_upload(self, bucket_name: str, object_key: str, 
                                   upload_id: str, parts_xml: bytes) -> str:
        """Complete a multipart upload"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Get upload info
            cursor.execute('''
                SELECT storage_class, content_type
                FROM multipart_uploads
                WHERE upload_id = ?
            ''', (upload_id,))
            row = cursor.fetchone()
            
            if not row:
                raise Exception("NoSuchUpload")
            
            # Get all parts
            cursor.execute('''
                SELECT content FROM multipart_parts
                WHERE upload_id = ?
                ORDER BY part_number
            ''', (upload_id,))
            
            # Combine all parts
            combined_content = b''.join(part['content'] for part in cursor.fetchall())
            
            # Create the final object
            etag = self.put_object(
                bucket_name,
                object_key,
                combined_content,
                row['content_type'],
                row['storage_class'],
                {}
            )
            
            # Clean up multipart upload data
            cursor.execute('DELETE FROM multipart_parts WHERE upload_id = ?', (upload_id,))
            cursor.execute('DELETE FROM multipart_uploads WHERE upload_id = ?', (upload_id,))
            
            return etag
    
    def abort_multipart_upload(self, bucket_name: str, object_key: str, upload_id: str) -> None:
        """Abort a multipart upload"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM multipart_parts WHERE upload_id = ?', (upload_id,))
            cursor.execute('DELETE FROM multipart_uploads WHERE upload_id = ?', (upload_id,))
    
    def list_parts(self, bucket_name: str, object_key: str, upload_id: str) -> List[Dict]:
        """List parts of a multipart upload"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Check if upload exists
            cursor.execute('SELECT upload_id FROM multipart_uploads WHERE upload_id = ?', (upload_id,))
            if not cursor.fetchone():
                raise Exception("NoSuchUpload")
            
            cursor.execute('''
                SELECT part_number, etag, size
                FROM multipart_parts
                WHERE upload_id = ?
                ORDER BY part_number
            ''', (upload_id,))
            
            return [
                {
                    'part_number': row['part_number'],
                    'etag': row['etag'],
                    'size': row['size']
                }
                for row in cursor.fetchall()
            ]
