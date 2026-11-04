# 05 — Computer Vision / Machine Learning Specification

## Objective and assumptions

Convert **one adequately framed image of one known shelf** into product-level observations and candidate planogram discrepancies with traceable uncertainty. This is deliberately narrower than "automatically count all inventory in any store."

The camera records **visible front faces**, not hidden stock behind products or on-hand warehouse balances. Planogram compliance requires a known shelf, frozen planogram version, adequate whole-shelf coverage and alignment; when that cannot be established, label result `INCONCLUSIVE`.

## Versioned inference pipeline

```mermaid
flowchart LR
 I[Raw JPEG] --> V[Validate/decode/orient]
 V --> Q[Image quality + shelf coverage]
 Q --> D[Item bounding box detector]
 D --> C[Crop & recognize SKU candidates]
 C --> M[Spatial alignment to slots]
 M --> R[Deterministic rule comparison]
 R --> E[Detections + candidate anomalies + evidence]
 Q -->|poor/incomplete| U[INCONCLUSIVE / capture again]
```

### Stage 0: deterministic fixture adapter (Phase 1)

For known demo fixture image hashes, emit predefined detections and mock anomalies with `inference_source=fixture`. For other inputs, return `MODEL_UNAVAILABLE` / `INCONCLUSIVE` until real model is installed; never invent detections. A demo mode watermark must be visible in the results UI when fixtures are used.

### Stage 1: image validation/quality

- Decode image safely; verify MIME magic number, EXIF orientation, dimensions, size and acceptable color channels.
- Flag blur/glare/occlusion and estimated shelf coverage, with at least a conservative manual framing guide.
- Cropping, resizing and transforms are recorded to remap boxes back to original orientation.
- Reject/mark inconclusive if not all expected shelf zones are visible, shelf is obstructed, or perspective invalid for v1 matching.

### Stage 2: item localization

Use a compact object detector (PyTorch or ONNX backend) trained/evaluated for densely packed products. Predict normalized bounding boxes and detection scores. NMS/hard-case evaluation must handle overlapping adjacent packages. Compare at least baseline detector and tuned detector on held-out data, and measure both mAP and count error.

**Important:** SKU-110K is **single-class** (`object`) bounding-box detection, not per-product SKU labeling. It is research/non-commercial restricted; see `14_DATA_LICENSES_AND_SOURCES.md`. Do not train an SKU-specific classifier using its labels. Do not publish weights/samples unless their license allows it.

### Stage 3: SKU recognition

For MVP use a small curated product set with owned/reference images. Options:

1. **Baseline**: supervised crop classifier on 10–20 demo SKUs + explicit `UNKNOWN` threshold.
2. **Stronger**: image embedding retrieval (e.g. CLIP-style encoder) against curated reference gallery; calibrated similarity and top-k margin; optionally OCR as an independent signal.
3. **Optional research branch**: fine-tuned embedding encoder / metric learning for product confusion cases.

Evaluate leave-image-session-out or leave-store-setup-out split: images of nearly identical shelf arrangements from same capture session must not appear in both train and test. Avoid leakage from image augmentation before splitting. Version SKU catalog + reference set.

### Stage 4: spatial alignment and count

- Each demo shelf has known row/column slots and optional zone polygons mapped with fixed framing reference/markers.
- Assign recognized boxes to projected slot/zone; use order and expected SKU to resolve ambiguities. Keep unmatched boxes as `UNRECOGNIZED_PRODUCT` when supported.
- `observed_facings` counts only matched *visible front-facing objects*, not estimated inventory.
- Candidate missing facings: `max(expected_facings - observed_facings, 0)` for confident, fully observed slot; multiple detections in uncertain zone trigger `INCONCLUSIVE`.
- Misplacement requires high SKU confidence plus credible location mismatch. Never infer missing product when shelf zone is cropped out.
- Confidence bands are calibrated on validation data: `HIGH`, `MEDIUM`, `LOW` with `UNKNOWN` option. Do not call raw classifier score a probability without calibration.

### Stage 5: provenance

Persist original image checksum, preprocessing version, model version, reference gallery version, confidence thresholds, planogram version, bounding boxes, product IDs, evidence links and rule-engine version. `inference_source=fixture` versus `server_model` is mandatory.

## Data strategy

**Controlled collection** (primary product recognition): 10–20 diverse SKUs; permission-cleared package images; lighting, angles, occlusion and shelf backgrounds varied. Keep per-product folders and image-level labels, but store a manifest with `source`, `license`, `capture_session_id`, `store_setup_id`, product ID and hash. Obtain explicit permission for images featuring people; prefer avoiding people entirely.

**Optional research localization benchmark:** SKU-110K only for academic/non-commercial, with source terms checked at use time. It can inform detector comparison but not direct SKU recognition. Consider wholly original images if licensing is unclear or public demonstration is intended.

## Suggested dataset layout

```
ml/data/README.md
ml/data/manifests/images.csv        # URI, checksum, SKU, capture_session, license, split
ml/data/manifests/shelves.csv       # photo, shelf_id, zone/frame annotations
ml/data/annotations/detection/     # boxes for own images
ml/data/annotations/recognition/   # crop labels (including unknown)
ml/data/splits/train.txt
ml/data/splits/val.txt
ml/data/splits/test.txt
ml/experiments/<run_id>/config.yaml
ml/experiments/<run_id>/metrics.json
ml/models/registry.json            # hashes, provenance and supported SKUs
```

Never commit large images/weights or API secrets; use a documented artifact store and checksum manifest.

## Baselines and evaluation

| Task | Baseline | Report | Failure case to inspect |
|---|---|---|---|
| Localize products | general small detector | mAP@50, mAP@50:95, counts MAE | overlap and tiny objects |
| Recognize product SKU | embedding nearest neighbor or small classifier | top-1, macro F1, unknown AUROC/recall | lookalike packaging |
| Verify expected facings | deterministic slot comparison with manually provided boxes | anomaly precision/recall, facing MAE | cropped/incomplete zones |
| End-to-end | full model + rules | false alert/scan, no-alert when inconclusive, p50/p95 latency | busy shelves, glare |

Model comparison must use the *same held-out test set*. Log CPU/GPU, image size, batch size, inference backend and versions. Include failure gallery and ablation table (detector only / +recognizer / +spatial rules / +quality gate).

## Deployment strategy

- **Phase 1/2:** Server inference behind `InferenceEngine` interface; GPU optional; CPU fallback for tiny demo dataset.
- **Phase 3 stretch:** Export compact model to ONNX, test actual `onnxruntime-react-native` compatibility and use Android development build. Do not assume training-time PyTorch ops export or that mobile outputs match server; perform numeric parity tests and benchmark p50/p95 latency, memory and APK size.
- Reject stale/unknown local model versions; never silently blend fixture and real-model metrics.

## Minimum quality gates (targets, not observed results)

- All known image fixture boxes reproduce on repeated runs; deterministic rule engine has 100% golden-case pass rate.
- For recognition: set a class-balanced test-set target (initial proposal macro F1 >= 0.85 on controlled demo SKU set), but do not publish as achieved until measured.
- Candidate high-confidence alerts target precision >= 0.90 on held-out controlled shelf test photos; low-confidence cases must be flagged rather than forced into "missing".
- Model registration requires reproducible data split, confusion matrix, error analysis, eval script, weight checksum, permitted license and model card.
