# /// script
# requires-python = ">=3.12"
# dependencies = ["jsonschema==4.26.0", "Pillow==12.2.0", "PyYAML==6.0.3"]
# ///
"""Validate synthetic request and response examples against the public contract."""

import hashlib
import json
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator
from PIL import Image

CONTRACT = Path(__file__).resolve().parents[1] / "openapi.yaml"
NOW = "2026-11-04T12:00:00Z"
FIXTURES = Path(__file__).resolve().parent


def demo_id(index: int) -> str:
    return f"00000000-0000-4000-8000-{index:012d}"


def validate_fixture_assets(components: dict) -> None:
    manifest = json.loads((FIXTURES / "seed_manifest.json").read_text(encoding="utf-8"))
    seed = manifest["seed_ids"]
    assert len(set(seed.values())) == len(seed)
    full, cropped = manifest["images"]
    for entry in (full, cropped):
        path = FIXTURES / entry["file"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == entry["sha256"], path.name
        expected = entry["expected"]
        for key, schema in (
            ("scan", "Scan"),
            ("detections", "DetectionList"),
            ("anomalies", "AnomalyList"),
        ):
            Draft202012Validator(
                {"$ref": f"#/components/schemas/{schema}", "components": components},
                format_checker=Draft202012Validator.FORMAT_CHECKER,
            ).validate(expected[key])

        scan = expected["scan"]
        meta = scan["evidence_metadata"]
        with Image.open(path) as photo:
            photo.load()
            assert photo.format == "JPEG"
            assert photo.getexif().get(274, 1) == 1
            assert photo.size == (meta["oriented_image_width"], meta["oriented_image_height"])
        assert scan["model_version"] == manifest["fixture_version"]
        assert scan["inference_source"] == "fixture"
        detections = expected["detections"]["items"]
        detection_ids = {item["id"] for item in detections}
        assert len(detection_ids) == len(detections)
        for item in detections:
            x1, y1, x2, y2 = item["bbox_normalized"]
            assert x1 < x2 and y1 < y2
            assert item["scan_id"] == scan["id"]
            assert item["source"] == "fixture"
            assert item["model_version"] == manifest["fixture_version"]
        anomalies = expected["anomalies"]["items"]
        assert len(anomalies) == scan["anomaly_count"]
        for item in anomalies:
            assert item["scan_id"] == scan["id"]
            assert set(item["evidence_detection_ids"]) <= detection_ids

    assert full["expected"]["scan"]["id"] == seed["GOLDEN_SCAN"]
    assert full["expected"]["scan"]["quality_status"] == "OK"
    items = full["expected"]["detections"]["items"]
    assert sum(item["sku_id"] == seed["PRODUCT_01"] for item in items) == 2
    assert sum(item["sku_id"] == seed["PRODUCT_02"] for item in items) == 3
    (alert,) = full["expected"]["anomalies"]["items"]
    assert alert["type"] == "MISSING_FACINGS" and alert["status"] == "OPEN"
    assert alert["planogram_slot_id"] == seed["SLOT_A"]
    assert (alert["expected_facings"], alert["observed_facings"]) == (4, 2)
    assert cropped["expected"]["scan"]["quality_status"] == "INCONCLUSIVE"
    assert cropped["expected"]["scan"]["evidence_metadata"]["quality_reason_codes"] == [
        "INCOMPLETE_COVERAGE"
    ]
    assert cropped["expected"]["anomalies"]["items"] == []
    print("2 canonical JPEG digests, dimensions and fixture results passed")


def main() -> None:
    document = yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))
    components = document["components"]
    slot = {
        "id": demo_id(5),
        "row_no": 0,
        "col_no": 0,
        "product_id": demo_id(6),
        "expected_facings": 4,
        "zone_polygon": [[0, 0], [1, 0], [1, 1], [0, 1]],
    }
    scan = {
        "id": demo_id(1),
        "store_id": demo_id(2),
        "shelf_id": demo_id(3),
        "actor_user_id": demo_id(4),
        "planogram_version_id": demo_id(7),
        "status": "CREATED",
        "quality_status": None,
        "inference_source": None,
        "model_version": None,
        "anomaly_count": 0,
        "version": 1,
        "created_at": NOW,
        "updated_at": NOW,
        "error_code": None,
        "evidence_metadata": None,
    }
    analyzed = scan | {
        "status": "ANALYZED",
        "quality_status": "INCONCLUSIVE",
        "inference_source": "fixture",
        "model_version": "fixture-1",
        "evidence_metadata": {
            "oriented_image_width": 640,
            "oriented_image_height": 480,
            "quality_reason_codes": ["UNSUPPORTED_FIXTURE"],
            "preprocessing_version": "1",
            "rule_version": "1",
            "reference_gallery_version": None,
            "planogram_snapshot": {
                "id": demo_id(7),
                "shelf_id": demo_id(3),
                "version_number": 1,
                "slots": [slot],
            },
        },
    }
    full_shelf = analyzed | {
        "quality_status": "OK",
        "anomaly_count": 1,
        "evidence_metadata": analyzed["evidence_metadata"] | {"quality_reason_codes": []},
    }
    cropped_shelf = analyzed | {
        "evidence_metadata": analyzed["evidence_metadata"]
        | {"oriented_image_width": 480, "quality_reason_codes": ["INCOMPLETE_COVERAGE"]},
    }
    detection = {
        "id": demo_id(13),
        "scan_id": demo_id(1),
        "sku_id": demo_id(6),
        "bbox_normalized": [0.1, 0.3, 0.2, 0.7],
        "detection_score": 0.9,
        "sku_confidence": 0.9,
        "confidence_band": "HIGH",
        "is_unknown": False,
        "source": "fixture",
        "model_version": "fixture-1",
    }
    run = {
        "id": demo_id(8),
        "anomaly_id": demo_id(9),
        "status": "QUEUED",
        "model": None,
        "prompt_version": None,
        "proposal_id": None,
        "error_code": None,
        "created_at": NOW,
        "result_kind": None,
        "summary": None,
        "evidence_refs": [],
        "execution_source": "fixture",
        "provider": None,
        "started_at": None,
        "completed_at": None,
        "tool_call_summaries": [],
    }
    abstained = run | {
        "status": "COMPLETED",
        "result_kind": "NEEDS_STOCK_CHECK",
        "summary": "No current stock evidence.",
        "started_at": NOW,
        "completed_at": NOW,
        "evidence_refs": [f"scan:{demo_id(1)}"],
        "tool_call_summaries": [
            {
                "tool_name": "get_inventory_snapshot",
                "evidence_refs": [],
                "elapsed_ms": 1,
                "status": "SUCCESS",
            }
        ],
    }
    proposal = {
        "id": demo_id(10),
        "agent_run_id": demo_id(8),
        "anomaly_id": demo_id(9),
        "status": "PENDING_APPROVAL",
        "product_id": demo_id(6),
        "shelf_id": demo_id(3),
        "quantity": 2,
        "priority": "NORMAL",
        "reason": "Two verified missing facings.",
        "evidence_refs": [f"inventory_snapshot:{demo_id(11)}"],
        "uncertainties": [],
        "inventory": {
            "snapshot_id": demo_id(11),
            "on_hand": 3,
            "reserved": 0,
            "observed_at": NOW,
            "source": "synthetic",
            "freshness": "FRESH",
        },
        "expires_at": "2026-11-04T12:30:00Z",
        "version": 1,
    }
    error = {
        "code": "CONFLICT",
        "message": "Refresh the record.",
        "request_id": "contract-example",
        "details": {"current_version": 2},
    }
    photo = {"content_type": "image/jpeg", "size_bytes": 8388608, "sha256": "a" * 64}
    decision = {
        "action": "RESOLVE",
        "reason": "Verified visible facings.",
        "verification_acknowledged": True,
    }

    cases = [
        ("created", "Scan", scan, True),
        ("processing", "Scan", scan | {"status": "PROCESSING"}, True),
        ("failed", "Scan", scan | {"status": "FAILED", "error_code": "MODEL_UNAVAILABLE"}, True),
        ("failure without error", "Scan", scan | {"status": "FAILED"}, False),
        ("unsupported fixture hash", "Scan", analyzed, True),
        ("complete shelf fixture", "Scan", full_shelf, True),
        ("cropped shelf fixture", "Scan", cropped_shelf, True),
        (
            "server result",
            "Scan",
            full_shelf | {"inference_source": "server_model", "model_version": "detector-1"},
            True,
        ),
        ("result missing provenance", "Scan", analyzed | {"inference_source": None}, False),
        ("unknown quality", "Scan", analyzed | {"quality_status": "POOR"}, False),
        ("recognized product", "Detection", detection, True),
        (
            "unknown recognition",
            "Detection",
            detection
            | {
                "sku_id": None,
                "sku_confidence": None,
                "confidence_band": "UNKNOWN",
                "is_unknown": True,
            },
            True,
        ),
        ("unknown recognition with a SKU", "Detection", detection | {"is_unknown": True}, False),
        ("pending agent", "AgentRun", run, True),
        ("grounded abstention", "AgentRun", abstained, True),
        ("abstention with proposal", "AgentRun", abstained | {"proposal_id": demo_id(10)}, False),
        ("pending proposal", "Proposal", proposal, True),
        (
            "proposal missing inventory",
            "Proposal",
            {k: v for k, v in proposal.items() if k != "inventory"},
            False,
        ),
        ("authorized conflict", "ErrorEnvelope", {"error": error}, True),
        (
            "unsafe details",
            "ErrorEnvelope",
            {"error": error | {"details": {"trace": "internal"}}},
            False,
        ),
        ("unknown code", "ErrorEnvelope", {"error": error | {"code": "OTHER"}}, False),
        ("upload size limit", "ImageInput", photo, True),
        ("oversized upload", "ImageInput", photo | {"size_bytes": 8388609}, False),
        ("assignment", "TaskUpdateRequest", {"assignee_user_id": demo_id(4)}, True),
        ("unassignment", "TaskUpdateRequest", {"assignee_user_id": None}, True),
        ("progress", "TaskUpdateRequest", {"status": "IN_PROGRESS"}, True),
        ("empty patch", "TaskUpdateRequest", {}, False),
        ("note without change", "TaskUpdateRequest", {"note": "Check later"}, False),
        (
            "missing acknowledgement",
            "AnomalyDecisionRequest",
            {"action": "RESOLVE", "reason": "Seen"},
            False,
        ),
        ("verified resolution", "AnomalyDecisionRequest", decision, True),
        (
            "invalid dismissal",
            "AnomalyDecisionRequest",
            {"action": "DISMISS", "reason": "  "},
            False,
        ),
        (
            "approved task",
            "ProposalDecisionResponse",
            {
                "proposal_id": demo_id(10),
                "status": "EXECUTED",
                "task_id": demo_id(12),
                "version": 2,
            },
            True,
        ),
        (
            "rejected task",
            "ProposalDecisionResponse",
            {
                "proposal_id": demo_id(10),
                "status": "REJECTED",
                "task_id": demo_id(12),
                "version": 2,
            },
            False,
        ),
        ("last page", "ScanList", {"items": [], "next_cursor": None}, True),
        ("missing page cursor", "ScanList", {"items": []}, False),
        (
            "off-frame polygon",
            "PlanogramSlot",
            slot | {"zone_polygon": [[0, 0], [2, 0], [1, 1]]},
            False,
        ),
    ]
    for label, schema, value, expected in cases:
        validator = Draft202012Validator(
            {"$ref": f"#/components/schemas/{schema}", "components": components},
            format_checker=Draft202012Validator.FORMAT_CHECKER,
        )
        assert validator.is_valid(value) == expected, label

    headers = components["parameters"]
    key = Draft202012Validator(headers["IdempotencyKey"]["schema"])
    assert key.is_valid("checkout-1")
    assert not key.is_valid("checkout-\u2603")
    assert "503" in document["paths"]["/readyz"]["get"]["responses"]
    assert (
        "202"
        in document["paths"]["/v1/stores/{store_id}/scans/{scan_id}/upload-complete"]["post"][
            "responses"
        ]
    )
    print(f"{len(cases)} contract examples and 4 operation/header assertions passed")
    validate_fixture_assets(components)


if __name__ == "__main__":
    main()
