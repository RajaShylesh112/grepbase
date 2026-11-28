# object-storage Specification

## Purpose

Provides S3-compatible object storage buckets, file upload/download, public/private bucket access control, and presigned URLs backed by RustFS.

## Requirements

### Requirement: Bucket lifecycle and visibility
The system SHALL allow project owners to create (`POST /api/v1/projects/{id}/storage/buckets`), list (`GET /api/v1/projects/{id}/storage/buckets`), and delete (`DELETE /api/v1/projects/{id}/storage/buckets/{bucket}`) storage buckets marked as `public` or `private`.

#### Scenario: Create public and private buckets
- **WHEN** a project owner creates a bucket named `"avatars"` with `public: true`
- **THEN** the bucket is created in the S3 backend, recorded in `public.storage_buckets`, and returned with HTTP 201

### Requirement: File upload, download, and deletion
The system SHALL support uploading (`POST /api/v1/projects/{id}/storage/buckets/{bucket}/objects`), listing, downloading (`GET /api/v1/projects/{id}/storage/buckets/{bucket}/objects/{path}`), and deleting (`DELETE ...`) objects.

#### Scenario: Upload and download a file
- **WHEN** an authorized caller uploads a file to `"avatars/user1.png"` and requests it back
- **THEN** the upload returns HTTP 201 and the download streams the exact file bytes and content type

#### Scenario: Private bucket blocks unauthenticated download
- **WHEN** an unauthenticated caller requests an object from a `private` bucket
- **THEN** the system returns HTTP 401 or 403 without leaking the object

### Requirement: Presigned download URLs
The system SHALL generate time-limited presigned URLs at `POST /api/v1/projects/{id}/storage/buckets/{bucket}/sign/{path}` for objects in private buckets.

#### Scenario: Generate presigned URL
- **WHEN** an authorized caller requests a signed URL with `expires_in: 60`
- **THEN** the system returns HTTP 200 containing a valid S3 presigned `signed_url`
