import base64
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from io import BytesIO
from uuid import UUID

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from PIL import Image, ImageOps, UnidentifiedImageError

from shelfpilot_api.config import Settings
from shelfpilot_api.errors import ApiError
from shelfpilot_api.scan_models import ImageAccess, UploadIntent

JPEG = "image/jpeg"
UPLOAD_TTL = 300
READ_TTL = 90


def scan_prefix(tenant: UUID, store: UUID, scan: UUID) -> str:
    return f"tenant/{tenant}/store/{store}/scans/{scan}"


def digest_matches(data: bytes, size: int, digest: str) -> bool:
    return len(data) == size and sha256(data).hexdigest() == digest


def oriented_jpeg(data: bytes, max_pixels: int) -> tuple[bytes, int, int]:
    if not data.startswith(b"\xff\xd8\xff") or not data.endswith(b"\xff\xd9"):
        raise ApiError(422, reason_code="INVALID_JPEG")
    try:
        with Image.open(BytesIO(data), formats=["JPEG"]) as source:
            if source.width * source.height > max_pixels:
                raise ApiError(422, reason_code="IMAGE_DIMENSIONS_EXCEEDED")
            image = ImageOps.exif_transpose(source).convert("RGB")
            result = BytesIO()
            image.save(result, format="JPEG", quality=90)
            return result.getvalue(), image.width, image.height
    except (
        UnidentifiedImageError,
        OSError,
        ValueError,
        OverflowError,
        Image.DecompressionBombError,
        SyntaxError,
    ):
        raise ApiError(422, reason_code="INVALID_JPEG") from None


class Storage:
    def __init__(self, settings: Settings) -> None:
        key, secret = settings.s3_access_key, settings.s3_secret_key
        if not (settings.s3_endpoint and key and secret):
            raise ApiError(503, retryable=True)
        self.bucket = settings.s3_bucket
        config = Config(
            signature_version="s3v4",
            s3={"addressing_style": "path"},
            connect_timeout=2,
            read_timeout=5,
            retries={"total_max_attempts": 1},
        )
        session = boto3.Session(
            aws_access_key_id=key.get_secret_value(),
            aws_secret_access_key=secret.get_secret_value(),
            region_name=settings.s3_region,
        )
        internal = str(settings.s3_endpoint).rstrip("/")
        external = str(settings.s3_public_endpoint or settings.s3_endpoint).rstrip("/")
        self.client = session.client("s3", endpoint_url=internal, config=config)
        self.signer = (
            session.client("s3", endpoint_url=external, config=config)
            if external != internal
            else self.client
        )

    def upload_intent(self, prefix: str, digest: str, size: int) -> UploadIntent:
        checksum = base64.b64encode(bytes.fromhex(digest)).decode("ascii")
        headers = {"Content-Type": JPEG, "x-amz-checksum-sha256": checksum}
        url = self.signer.generate_presigned_url(
            "put_object",
            Params={
                "Bucket": self.bucket,
                "Key": prefix + "/incoming.jpg",
                "ContentType": JPEG,
                "ChecksumSHA256": checksum,
                "ContentLength": size,
            },
            ExpiresIn=UPLOAD_TTL,
        )
        return UploadIntent(
            url=url,
            required_headers=headers,
            expires_at=datetime.now(UTC) + timedelta(seconds=UPLOAD_TTL),
        )

    def image_access(self, prefix: str) -> ImageAccess:
        url = self.signer.generate_presigned_url(
            "get_object",
            Params={"Bucket": self.bucket, "Key": prefix + "/oriented.jpg"},
            ExpiresIn=READ_TTL,
        )
        return ImageAccess(url=url, expires_at=datetime.now(UTC) + timedelta(seconds=READ_TTL))

    def read(self, key: str, size: int, *, incoming: bool = False) -> bytes:
        try:
            response = self.client.get_object(Bucket=self.bucket, Key=key)
            with response["Body"] as body:
                if response["ContentLength"] != size or response.get("ContentType") != JPEG:
                    raise ApiError(422, reason_code="IMAGE_METADATA_MISMATCH")
                return body.read(size + 1)
        except ClientError as error:
            if incoming and error.response.get("ResponseMetadata", {}).get("HTTPStatusCode") == 404:
                raise ApiError(422, reason_code="UPLOAD_MISSING") from None
            raise ApiError(503, retryable=True) from None
        except (BotoCoreError, OSError):
            raise ApiError(503, retryable=True) from None

    def write(self, key: str, data: bytes) -> None:
        try:
            self.client.put_object(
                Bucket=self.bucket,
                Key=key,
                Body=data,
                ContentType=JPEG,
                CacheControl="private, no-store",
            )
        except (BotoCoreError, ClientError, OSError):
            raise ApiError(503, retryable=True) from None
