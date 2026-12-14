from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from shelfpilot_api.config import MAX_IMAGE_BYTES
from shelfpilot_api.domain import Planogram

ScanStatus = Literal["CREATED", "UPLOADED", "QUEUED", "PROCESSING", "ANALYZED", "FAILED"]
Source = Literal["fixture", "server_model"]
Quality = Literal["OK", "LOW_QUALITY", "INCONCLUSIVE"]
QualityReason = Literal[
    "LOW_IMAGE_QUALITY",
    "INCOMPLETE_COVERAGE",
    "ALIGNMENT_UNRELIABLE",
    "RECOGNITION_UNRELIABLE",
    "UNSUPPORTED_FIXTURE",
    "UNKNOWN_PRODUCT",
]
Confidence = Literal["HIGH", "MEDIUM", "LOW", "UNKNOWN"]
AnomalyType = Literal["MISSING_FACINGS", "MISPLACED_PRODUCT", "UNRECOGNIZED_PRODUCT"]
AnomalyStatus = Literal["OPEN", "CONFIRMED", "DISMISSED", "RESOLVED"]


class UploadComplete(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sha256: str = Field(pattern="^[A-Fa-f0-9]{64}$")

    @field_validator("sha256")
    @classmethod
    def normalize_sha(cls, value: str) -> str:
        return value.lower()


class ImageInput(UploadComplete):
    content_type: Literal["image/jpeg"]
    size_bytes: int = Field(strict=True, ge=1, le=MAX_IMAGE_BYTES)


class CreateScan(BaseModel):
    model_config = ConfigDict(extra="forbid")
    shelf_id: UUID
    image: ImageInput


class ImageAccess(BaseModel):
    url: str
    expires_at: datetime


class UploadIntent(ImageAccess):
    method: Literal["PUT"] = "PUT"
    required_headers: dict[str, str]


class CreatedScan(BaseModel):
    scan_id: UUID
    status: Literal["CREATED"] = "CREATED"
    upload: UploadIntent
    version: int = 1


class Evidence(BaseModel):
    oriented_image_width: int
    oriented_image_height: int
    quality_reason_codes: list[QualityReason]
    preprocessing_version: str
    rule_version: str
    reference_gallery_version: str | None
    planogram_snapshot: Planogram


class Scan(BaseModel):
    id: UUID
    store_id: UUID
    shelf_id: UUID
    actor_user_id: UUID
    planogram_version_id: UUID
    status: ScanStatus
    quality_status: Quality | None
    inference_source: Source | None
    model_version: str | None
    anomaly_count: int
    version: int
    created_at: datetime
    updated_at: datetime
    error_code: str | None
    evidence_metadata: Evidence | None


class Detection(BaseModel):
    id: UUID
    scan_id: UUID
    sku_id: UUID | None
    bbox_normalized: tuple[float, float, float, float]
    detection_score: float
    sku_confidence: float | None
    is_unknown: bool
    source: Source
    model_version: str
    confidence_band: Confidence


class DetectionList(BaseModel):
    items: list[Detection]


class Anomaly(BaseModel):
    id: UUID
    scan_id: UUID
    type: AnomalyType
    status: AnomalyStatus
    planogram_slot_id: UUID | None
    expected_facings: int | None
    observed_facings: int | None
    confidence_band: Confidence
    evidence_detection_ids: list[UUID]
    version: int
