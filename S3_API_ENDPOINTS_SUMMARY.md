# SuperStor S3 API Endpoints Summary

Based on the SuperStor S3接口文档 v2.5.1, here are the supported S3 HTTP endpoints:

## 1. Policy Operations

### 1.1 Set Bucket Policy
- **Method**: `PUT`
- **Endpoint**: `http://IP:PORT/{bucket}/?policy`
- **Description**: Set bucket policy to grant permissions to multiple users

### 1.2 Get Bucket Policy
- **Method**: `GET`
- **Endpoint**: `http://IP:PORT/{bucket}/?policy`
- **Description**: Retrieve bucket policy

## 2. Bucket Operations

### 2.1 List Buckets
- **Method**: `GET`
- **Endpoint**: `GET / HTTP/1.1`
- **Host**: `endpoint_ip:port`
- **Description**: Returns all buckets owned by the authenticated sender

### 2.2 Create Bucket
- **Method**: `PUT`
- **Endpoint**: `PUT /{bucket} HTTP/1.1`
- **Host**: `endpoint_ip:port`
- **Description**: Create a new bucket
- **Optional Headers**:
  - `x-amz-acl`: ACL
  - `x-amz-grant-full-control`: GrantFullControl
  - `x-amz-grant-read`: GrantRead
  - `x-amz-grant-read-acp`: GrantReadACP
  - `x-amz-grant-write`: GrantWrite
  - `x-amz-grant-write-acp`: GrantWriteACP
  - `x-amz-bucket-object-lock-enabled`: ObjectLockEnabledForBucket

### 2.3 Head Bucket
- **Method**: `HEAD`
- **Endpoint**: `HEAD /{bucket} HTTP/1.1`
- **Host**: `endpoint_ip:port`
- **Description**: Get bucket metadata to check if bucket exists and you have access

### 2.4 Delete Bucket
- **Method**: `DELETE`
- **Endpoint**: `DELETE /{bucket} HTTP/1.1`
- **Host**: `endpoint_ip:port`
- **Description**: Delete a bucket (must delete all objects first)

## 3. Object Operations

### 3.1 Put Object
- **Method**: `PUT`
- **Endpoint**: `PUT /{bucket}/{key} HTTP/1.1`
- **Host**: `endpoint_ip:port`
- **Description**: Upload an object to a bucket
- **Special Headers**:
  - `x-amz-storage-class`: 
    - `ARCHIVE` (for tape storage)
    - `GLACIER` (for optical/Blu-ray storage)
    - `INTELLIGENT` (for intelligent tiering)
- **Other Headers**:
  - `x-amz-acl`, `Cache-Control`, `Content-Disposition`, `Content-Encoding`
  - `Content-Language`, `Content-Length`, `Content-MD5`, `Content-Type`
  - `Expires`, `x-amz-grant-*` permissions, `x-amz-tagging`, etc.

### 3.2 Get Object
- **Method**: `GET`
- **Endpoint**: `GET /{bucket}/{key}?partNumber={PartNumber}&response-cache-control={ResponseCacheControl}&...&versionId={VersionId} HTTP/1.1`
- **Host**: `endpoint_ip:port`
- **Description**: Download an object
- **Query Parameters**:
  - `partNumber`: Part number for partial download
  - `versionId`: Version ID
  - `response-*`: Various response override parameters
- **Headers**:
  - `If-Match`, `If-Modified-Since`, `If-None-Match`, `If-Unmodified-Since`
  - `Range`: Download specific byte range
  - `x-amz-request-payer`: RequestPayer

### 3.3 Head Object
- **Method**: `HEAD`
- **Endpoint**: `HEAD /{bucket}/{key}?partNumber={PartNumber}&versionId={VersionId} HTTP/1.1`
- **Host**: `endpoint_ip:port`
- **Description**: Get object metadata without returning the object itself
- **Special Response Headers**:
  - `x-amz-restore`: Restore status for archived objects
  - `x_amz_archive_flags`: Archive result (8=tape, 16=optical)
  - `x_amz_archive_location`: Object location in external storage (JSON)
  - `x_amz_real_storageclass`: Current/future storage class

### 3.4 Delete Object
- **Method**: `DELETE`
- **Endpoint**: `DELETE /{bucket}/{key}?versionId={VersionId} HTTP/1.1`
- **Host**: `endpoint_ip:port`
- **Description**: Delete an object
- **Headers**:
  - `x-amz-mfa`: MFA
  - `x-amz-request-payer`: RequestPayer
  - `x-amz-bypass-governance-retention`: BypassGovernanceRetention

### 3.5 List Objects
- **Method**: `GET`
- **Endpoint**: `GET /{bucket}/?delimiter={Delimiter}&encoding-type={EncodingType}&marker={Marker}&max-keys={MaxKeys}&prefix={Prefix} HTTP/1.1`
- **Host**: `endpoint_ip:port`
- **Description**: List objects in a bucket (max 1,000)
- **Query Parameters**:
  - `marker`: Starting point
  - `max-keys`: Number of objects to return
  - `prefix`: Prefix match
  - `delimiter`: Delimiter character

### 3.6 Restore Object
- **Method**: `POST`
- **Endpoint**: `POST /{bucket}/{key}?restore HTTP/1.1`
- **Host**: `endpoint_ip:port`
- **Description**: Restore archived object from tape/optical storage
- **Request Body** (XML):
```xml
<RestoreRequest xmlns="http://s3.amazonaws.com/doc/2006-03-01/">
   <Days>integer</Days>  <!-- 0-365, 0 means delete local copy immediately -->
</RestoreRequest>
```
- **Return Codes**:
  - `200 "ok"`: Restore initiated successfully
  - `500 "ObjLocationNotIntact"`: Object metadata incomplete
  - `500 "DeviceNotAvailable"`: Cartridge offline or abnormal

## 4. Multipart Upload Operations

### 4.1 List Multipart Uploads
- **Method**: `GET`
- **Endpoint**: `GET /{bucket}/?uploads&delimiter={Delimiter}&encoding-type={EncodingType}&key-marker={KeyMarker}&max-uploads={MaxUploads}&prefix={Prefix}&upload-id-marker={UploadIdMarker} HTTP/1.1`
- **Host**: `endpoint_ip:port`
- **Description**: List in-progress multipart uploads (max 1,000)

### 4.2 Initiate Multipart Upload
- **Method**: `POST`
- **Endpoint**: `POST /{bucket}/{key}?uploads HTTP/1.1`
- **Host**: `endpoint_ip:port`
- **Description**: Initiate a multipart upload and return upload ID
- **Headers** (same as Put Object):
  - `x-amz-storage-class`: `ARCHIVE`, `GLACIER`, or `INTELLIGENT`
  - `x-amz-acl`, `Cache-Control`, `Content-*`, etc.

### 4.3 Upload Part
- **Method**: `PUT`
- **Endpoint**: `PUT /{bucket}/{key}?partNumber={PartNumber}&uploadId={UploadId} HTTP/1.1`
- **Host**: `endpoint_ip:port`
- **Description**: Upload a part for a multipart upload
- **Headers**:
  - `Content-Length`: ContentLength
  - `Content-MD5`: ContentMD5
  - `x-amz-request-payer`: RequestPayer
- **Body**: Binary data of the part

### 4.4 List Parts
- **Method**: `GET`
- **Endpoint**: `GET /{bucket}/{key}?uploadId={UploadId}&...`
- **Host**: `endpoint_ip:port`
- **Description**: List uploaded parts for a multipart upload

### 4.5 Complete Multipart Upload
- **Method**: `POST`
- **Endpoint**: `POST /{bucket}/{key}?uploadId={UploadId}`
- **Host**: `endpoint_ip:port`
- **Description**: Complete a multipart upload

### 4.6 Abort Multipart Upload
- **Method**: `DELETE`
- **Endpoint**: `DELETE /{bucket}/{key}?uploadId={UploadId}`
- **Host**: `endpoint_ip:port`
- **Description**: Abort a multipart upload

## 5. Lifecycle Operations

### 5.1 Put Bucket Lifecycle Configuration
- **Endpoint**: `PUT /{bucket}/?lifecycle`
- **Description**: Set lifecycle configuration for a bucket

### 5.2 Get Bucket Lifecycle Configuration
- **Endpoint**: `GET /{bucket}/?lifecycle`
- **Description**: Get lifecycle configuration

### 5.3 Delete Bucket Lifecycle Configuration
- **Endpoint**: `DELETE /{bucket}/?lifecycle`
- **Description**: Delete lifecycle configuration

## 6. ACL Management

### 6.1 Bucket ACL

#### 6.1.1 Put Bucket ACL
- **Method**: `PUT`
- **Endpoint**: `PUT /{bucket}/?acl`
- **Description**: Set bucket ACL

#### 6.1.2 Get Bucket ACL
- **Method**: `GET`
- **Endpoint**: `GET /{bucket}/?acl`
- **Description**: Get bucket ACL

### 6.2 Object ACL

#### 6.2.1 Put Object ACL
- **Method**: `PUT`
- **Endpoint**: `PUT /{bucket}/{key}?acl`
- **Description**: Set object ACL

#### 6.2.2 Get Object ACL
- **Method**: `GET`
- **Endpoint**: `GET /{bucket}/{key}?acl`
- **Description**: Get object ACL

## 7. Intelligent Tiering Operations

### 7.1 Put Bucket Intelligent Tiering Configuration
- **Endpoint**: `PUT /{bucket}/?intelligent-tiering`
- **Description**: Set intelligent tiering configuration

### 7.2 Get Bucket Intelligent Tiering Configuration
- **Endpoint**: `GET /{bucket}/?intelligent-tiering&id={ConfigId}`
- **Description**: Get specific intelligent tiering configuration

### 7.3 List Bucket Intelligent Tiering Configurations
- **Endpoint**: `GET /{bucket}/?intelligent-tiering`
- **Description**: List all intelligent tiering configurations

### 7.4 Delete Bucket Intelligent Tiering Configuration
- **Endpoint**: `DELETE /{bucket}/?intelligent-tiering&id={ConfigId}`
- **Description**: Delete intelligent tiering configuration

## 8. Versioning Operations

### 8.1 Put Bucket Versioning
- **Method**: `PUT`
- **Endpoint**: `PUT /{bucket}/?versioning`
- **Description**: Enable/suspend bucket versioning

### 8.2 Get Bucket Versioning
- **Method**: `GET`
- **Endpoint**: `GET /{bucket}/?versioning`
- **Description**: Get bucket versioning status

### 8.3 List Object Versions
- **Method**: `GET`
- **Endpoint**: `GET /{bucket}/?versions`
- **Description**: List all object versions in a bucket

## Storage Classes

The system supports the following storage classes via `x-amz-storage-class` header:

1. **STANDARD**: Default storage class (local disk)
2. **ARCHIVE**: Tape storage (archival)
3. **GLACIER**: Optical/Blu-ray storage
4. **INTELLIGENT**: Intelligent tiering (automatic tier movement)

## Special Features

### Archive Status Checking
Use `HEAD Object` to check archive status:
- **x-amz-restore**: Restore status
  - No field: Data available locally
  - `"archiving"`: Archiving in progress
  - `""` (empty): Archived to external storage, local data deleted
  - `"ongoing-request=true"`: Restore request received and in progress
  - `"ongoing-request=false", expiry-date="..."`: Restore complete, local copy expires at date

### Archive Location Details
- **x_amz_archive_location** (JSON): Detailed location info
  - `library`: Library name
  - `serial_no`: Library serial number
  - `is_primary`: Whether it's primary copy
  - `devices`: Device information including availability status

### Real Storage Class
- **x_amz_real_storageclass**: For intelligent tiering objects, shows current/future storage tier

## Policy Actions Supported

The following actions can be granted via bucket policy:
- `s3:ListBucket`: Head Bucket, List Objects
- `s3:DeleteBucket`: Delete Bucket
- `s3:PutObject`: Put Object, Initiate/Upload/Complete Multipart Upload
- `s3:GetObject`: Head Object, Get Object
- `s3:DeleteObject`: Delete Object
- `s3:RestoreObject`: Restore Object
- `s3:ListBucketMultipartUploads`: List Multipart Uploads
- `s3:ListMultipartUploadParts`: List Parts
- `s3:AbortMultipartUpload`: Abort Multipart Upload
- `s3:PutLifecycleConfiguration`: Put Lifecycle Configuration
- `s3:GetLifecycleConfiguration`: Get Lifecycle Configuration

## Notes
1. All endpoints use HTTP/1.1 protocol
2. Authentication and authorization are required (AWS Signature v4)
3. Maximum objects returned in list operations: 1,000
4. Restore operations support Days parameter (0-365), where 0 means immediate deletion
5. GMT time is used for timestamps (Beijing time = GMT + 8 hours)
