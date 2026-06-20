"""Object storage abstraction (Ports & Adapters).

`StorageService` is the port. In production it is backed by S3; when AWS is not
configured (local dev / CI) it transparently falls back to the local filesystem
so the upload→parse→analyze pipeline runs end-to-end without cloud credentials.
"""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Protocol

import structlog

from app.core.config import settings

logger = structlog.get_logger("storage")


class StoragePort(Protocol):
    async def put(self, key: str, data: bytes, content_type: str) -> str: ...
    async def get(self, key: str) -> bytes: ...
    def url(self, key: str) -> str: ...


class LocalStorage(StoragePort):
    """Filesystem-backed storage for local/dev/test."""

    def __init__(self, root: str = "uploads") -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    async def put(self, key: str, data: bytes, content_type: str) -> str:
        path = self.root / key
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return key

    async def get(self, key: str) -> bytes:
        return (self.root / key).read_bytes()

    def url(self, key: str) -> str:
        return f"/files/{key}"


class S3Storage(StoragePort):
    """AWS S3 / S3-compatible (MinIO) storage."""

    def __init__(self) -> None:
        import boto3

        self._bucket = settings.S3_BUCKET
        self._client = boto3.client(
            "s3",
            region_name=settings.AWS_REGION,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            endpoint_url=settings.S3_ENDPOINT_URL or None,
        )

    async def put(self, key: str, data: bytes, content_type: str) -> str:
        # boto3 is sync; for high throughput move to aioboto3. Fine at current scale.
        self._client.put_object(Bucket=self._bucket, Key=key, Body=data, ContentType=content_type)
        return key

    async def get(self, key: str) -> bytes:
        obj = self._client.get_object(Bucket=self._bucket, Key=key)
        return obj["Body"].read()

    def url(self, key: str) -> str:
        return self._client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self._bucket, "Key": key},
            ExpiresIn=3600,
        )


def _build_storage() -> StoragePort:
    if settings.AWS_ACCESS_KEY_ID and settings.AWS_SECRET_ACCESS_KEY:
        logger.info("storage_backend", backend="s3", bucket=settings.S3_BUCKET)
        return S3Storage()
    logger.info("storage_backend", backend="local")
    return LocalStorage()


storage: StoragePort = _build_storage()


def new_key(user_id: uuid.UUID, prefix: str, filename: str) -> str:
    """Generate a collision-free storage key namespaced by user + feature."""
    return f"{prefix}/{user_id}/{uuid.uuid4().hex}_{filename}"
