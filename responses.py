"""
S3 Response Builder - Generate S3-compatible XML and JSON responses
"""

from flask import Response
from datetime import datetime
from typing import List, Dict, Any


class S3ResponseBuilder:
    """Build S3-compatible XML responses"""
    
    def __init__(self):
        self.owner_id = "mock-owner-id-12345"
        self.owner_name = "mock-owner"
    
    # ============================================
    # Service Responses
    # ============================================
    
    def list_buckets_response(self, buckets: List[Dict]) -> Response:
        """Generate ListAllMyBuckets response"""
        buckets_xml = ''.join([
            f'''    <Bucket>
      <Name>{bucket['name']}</Name>
      <CreationDate>{bucket['creation_date']}</CreationDate>
    </Bucket>
'''
            for bucket in buckets
        ])
        
        xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<ListAllMyBucketsResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/">
  <Owner>
    <ID>{self.owner_id}</ID>
    <DisplayName>{self.owner_name}</DisplayName>
  </Owner>
  <Buckets>
{buckets_xml}  </Buckets>
</ListAllMyBucketsResult>'''
        
        return Response(xml, mimetype='application/xml')
    
    # ============================================
    # Object Listing Responses
    # ============================================
    
    def list_objects_response(self, bucket_name: str, objects: List[Dict], 
                              prefix: str, max_keys: int) -> Response:
        """Generate ListBucket (V1) response"""
        contents_xml = ''.join([
            f'''    <Contents>
      <Key>{obj['key']}</Key>
      <LastModified>{obj['last_modified']}</LastModified>
      <ETag>"{obj['etag']}"</ETag>
      <Size>{obj['size']}</Size>
      <StorageClass>{obj['storage_class']}</StorageClass>
      <Owner>
        <ID>{self.owner_id}</ID>
        <DisplayName>{self.owner_name}</DisplayName>
      </Owner>
    </Contents>
'''
            for obj in objects
        ])
        
        xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<ListBucketResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/">
  <Name>{bucket_name}</Name>
  <Prefix>{prefix}</Prefix>
  <Marker></Marker>
  <MaxKeys>{max_keys}</MaxKeys>
  <IsTruncated>false</IsTruncated>
{contents_xml}</ListBucketResult>'''
        
        return Response(xml, mimetype='application/xml')
    
    def list_objects_v2_response(self, bucket_name: str, objects: List[Dict], 
                                  prefix: str, max_keys: int) -> Response:
        """Generate ListBucket (V2) response"""
        contents_xml = ''.join([
            f'''    <Contents>
      <Key>{obj['key']}</Key>
      <LastModified>{obj['last_modified']}</LastModified>
      <ETag>"{obj['etag']}"</ETag>
      <Size>{obj['size']}</Size>
      <StorageClass>{obj['storage_class']}</StorageClass>
    </Contents>
'''
            for obj in objects
        ])
        
        xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<ListBucketResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/">
  <Name>{bucket_name}</Name>
  <Prefix>{prefix}</Prefix>
  <KeyCount>{len(objects)}</KeyCount>
  <MaxKeys>{max_keys}</MaxKeys>
  <IsTruncated>false</IsTruncated>
{contents_xml}</ListBucketResult>'''
        
        return Response(xml, mimetype='application/xml')
    
    # ============================================
    # Multipart Upload Responses
    # ============================================
    
    def list_multipart_uploads_response(self, bucket_name: str, uploads: List[Dict]) -> Response:
        """Generate ListMultipartUploads response"""
        uploads_xml = ''.join([
            f'''    <Upload>
      <Key>{upload['key']}</Key>
      <UploadId>{upload['upload_id']}</UploadId>
      <Initiator>
        <ID>{self.owner_id}</ID>
        <DisplayName>{self.owner_name}</DisplayName>
      </Initiator>
      <Owner>
        <ID>{self.owner_id}</ID>
        <DisplayName>{self.owner_name}</DisplayName>
      </Owner>
      <StorageClass>{upload['storage_class']}</StorageClass>
      <Initiated>{upload['initiated']}</Initiated>
    </Upload>
'''
            for upload in uploads
        ])
        
        xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<ListMultipartUploadsResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/">
  <Bucket>{bucket_name}</Bucket>
  <KeyMarker></KeyMarker>
  <UploadIdMarker></UploadIdMarker>
  <MaxUploads>1000</MaxUploads>
  <IsTruncated>false</IsTruncated>
{uploads_xml}</ListMultipartUploadsResult>'''
        
        return Response(xml, mimetype='application/xml')
    
    def initiate_multipart_upload_response(self, bucket_name: str, object_key: str, 
                                            upload_id: str) -> Response:
        """Generate InitiateMultipartUpload response"""
        xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<InitiateMultipartUploadResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/">
  <Bucket>{bucket_name}</Bucket>
  <Key>{object_key}</Key>
  <UploadId>{upload_id}</UploadId>
</InitiateMultipartUploadResult>'''
        
        return Response(xml, mimetype='application/xml')
    
    def complete_multipart_upload_response(self, bucket_name: str, object_key: str, 
                                            etag: str) -> Response:
        """Generate CompleteMultipartUpload response"""
        xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<CompleteMultipartUploadResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/">
  <Location>http://localhost:5000/{bucket_name}/{object_key}</Location>
  <Bucket>{bucket_name}</Bucket>
  <Key>{object_key}</Key>
  <ETag>"{etag}"</ETag>
</CompleteMultipartUploadResult>'''
        
        return Response(xml, mimetype='application/xml')
    
    def list_parts_response(self, bucket_name: str, object_key: str, 
                            upload_id: str, parts: List[Dict]) -> Response:
        """Generate ListParts response"""
        parts_xml = ''.join([
            f'''    <Part>
      <PartNumber>{part['part_number']}</PartNumber>
      <LastModified>{datetime.utcnow().isoformat()}Z</LastModified>
      <ETag>"{part['etag']}"</ETag>
      <Size>{part['size']}</Size>
    </Part>
'''
            for part in parts
        ])
        
        xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<ListPartsResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/">
  <Bucket>{bucket_name}</Bucket>
  <Key>{object_key}</Key>
  <UploadId>{upload_id}</UploadId>
  <Initiator>
    <ID>{self.owner_id}</ID>
    <DisplayName>{self.owner_name}</DisplayName>
  </Initiator>
  <Owner>
    <ID>{self.owner_id}</ID>
    <DisplayName>{self.owner_name}</DisplayName>
  </Owner>
  <StorageClass>STANDARD</StorageClass>
  <PartNumberMarker>0</PartNumberMarker>
  <MaxParts>1000</MaxParts>
  <IsTruncated>false</IsTruncated>
{parts_xml}</ListPartsResult>'''
        
        return Response(xml, mimetype='application/xml')
    
    # ============================================
    # ACL Responses
    # ============================================
    
    def acl_response(self, acl: Dict) -> Response:
        """Generate ACL response"""
        grants_xml = ''.join([
            f'''    <Grant>
      <Grantee>
        <ID>{self.owner_id}</ID>
        <DisplayName>{self.owner_name}</DisplayName>
      </Grantee>
      <Permission>FULL_CONTROL</Permission>
    </Grant>
'''
        ])
        
        xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<AccessControlPolicy xmlns="http://s3.amazonaws.com/doc/2006-03-01/">
  <Owner>
    <ID>{self.owner_id}</ID>
    <DisplayName>{self.owner_name}</DisplayName>
  </Owner>
  <AccessControlList>
{grants_xml}  </AccessControlList>
</AccessControlPolicy>'''
        
        return Response(xml, mimetype='application/xml')
    
    # ============================================
    # Lifecycle Response
    # ============================================
    
    def lifecycle_response(self, lifecycle: Dict) -> Response:
        """Generate lifecycle configuration response"""
        xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<LifecycleConfiguration xmlns="http://s3.amazonaws.com/doc/2006-03-01/">
  <Rule>
    <ID>ExampleRule</ID>
    <Status>Enabled</Status>
    <Filter>
      <Prefix>documents/</Prefix>
    </Filter>
    <Transition>
      <Days>30</Days>
      <StorageClass>ARCHIVE</StorageClass>
    </Transition>
  </Rule>
</LifecycleConfiguration>'''
        
        return Response(xml, mimetype='application/xml')
    
    # ============================================
    # Intelligent Tiering Response
    # ============================================
    
    def intelligent_tiering_response(self, config: Dict) -> Response:
        """Generate intelligent tiering configuration response"""
        config_id = config.get('id', 'example-config')
        status = config.get('status', 'Enabled')
        
        xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<IntelligentTieringConfiguration xmlns="http://s3.amazonaws.com/doc/2006-03-01/">
  <Id>{config_id}</Id>
  <Status>{status}</Status>
  <Filter>
    <Prefix>documents/</Prefix>
  </Filter>
  <Tiering>
    <Days>90</Days>
    <AccessTier>ARCHIVE_ACCESS</AccessTier>
  </Tiering>
</IntelligentTieringConfiguration>'''
        
        return Response(xml, mimetype='application/xml')
    
    def list_intelligent_tiering_response(self, configs: List[Dict]) -> Response:
        """Generate list intelligent tiering configurations response"""
        configs_xml = ''.join([
            f'''    <IntelligentTieringConfiguration>
      <Id>{config.get('id', 'config')}</Id>
      <Status>{config.get('status', 'Enabled')}</Status>
    </IntelligentTieringConfiguration>
'''
            for config in configs
        ])
        
        xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<ListIntelligentTieringConfigurationsResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/">
  <IsTruncated>false</IsTruncated>
{configs_xml}</ListIntelligentTieringConfigurationsResult>'''
        
        return Response(xml, mimetype='application/xml')
    
    # ============================================
    # Versioning Response
    # ============================================
    
    def versioning_response(self, versioning: Dict) -> Response:
        """Generate versioning configuration response"""
        status = versioning.get('status', 'Disabled')
        
        xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<VersioningConfiguration xmlns="http://s3.amazonaws.com/doc/2006-03-01/">
  <Status>{status}</Status>
</VersioningConfiguration>'''
        
        return Response(xml, mimetype='application/xml')
    
    # ============================================
    # Error Response
    # ============================================
    
    def error_response(self, code: str, message: str, status_code: int = 400) -> Response:
        """Generate S3 error response"""
        xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<Error>
  <Code>{code}</Code>
  <Message>{message}</Message>
  <RequestId>mock-request-{datetime.utcnow().timestamp()}</RequestId>
</Error>'''
        
        return Response(xml, mimetype='application/xml', status=status_code)
