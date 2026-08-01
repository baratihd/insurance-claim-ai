"""MinIO object-store adapter."""

import asyncio
from datetime import UTC, datetime, timedelta

from minio import Minio

from claims_ai.apps.ports import PresignedUpload


class MinioObjectStore:
    def __init__(
        self,
        *,
        endpoint: str,
        access_key: str,
        secret_key: str,
        secure: bool,
        bucket: str,
    ) -> None:
        self.client = Minio(endpoint, access_key=access_key, secret_key=secret_key, secure=secure)
        self.bucket = bucket

    async def create_upload(
        self, *, object_key: str, media_type: str, expires_seconds: int
    ) -> PresignedUpload:
        url = await asyncio.to_thread(
            self.client.presigned_put_object,
            self.bucket,
            object_key,
            timedelta(seconds=expires_seconds),
        )
        return PresignedUpload(
            url=url,
            expires_at=datetime.now(UTC) + timedelta(seconds=expires_seconds),
            required_headers={"Content-Type": media_type},
        )

    async def is_ready(self) -> bool:
        try:
            return await asyncio.to_thread(self.client.bucket_exists, self.bucket)
        except Exception:
            return False
