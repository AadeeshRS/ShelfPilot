# 14 — Data Sources, Licenses and Research Notes

**Research checked:** 2026-11-04. Links are external references, not a guarantee that redistribution or commercialization is allowed. Verify terms again before downloading, training or publishing models.

## Dataset and model due diligence

### SKU-110K

Source: https://github.com/eg4000/SKU110K_CVPR19
Reference: https://docs.ultralytics.com/datasets/detect/sku-110k/

- 11,743 densely packed retail images, approximately 1.7M product bounding boxes, 1 class called `object`.
- The name does **not** imply 110k labeled classes in annotations. It helps **localization**, not classification of individual SKU codes.
- Original authors state dataset is for **exclusive academic and non-commercial use**. A resume research prototype may fit academic use, but do **not** assume public commercial deployment, dataset redistribution, publicly hosted model weights, or any transfer is permitted. Obtain rights/legal review where necessary.
- For a public demonstrable product, prioritize **self-captured, permission-cleared** demo imagery and images from product manufacturers only with appropriate rights. Avoid displaying brand packaging without checking permissible use.

### Ultralytics model/code licensing

Source: https://www.ultralytics.com/license

- Current public information describes AGPL-3.0 open-source option and separate Enterprise arrangements for proprietary/commercial use. These terms affect service distribution, code and model-weight provenance; do not assume a model downloaded under one license can be embedded in a proprietary app freely.
- Before public hosted release, choose a legal/compliant open-source stack or obtain needed license; document the model and training code's exact license.

### React Native and mobile inference

- Expo development builds recommended for native dependencies: https://docs.expo.dev/develop/development-builds/introduction/
- Expo Camera: https://docs.expo.dev/versions/latest/sdk/camera/
- ONNX Runtime React Native package: https://onnxruntime.ai/docs/install/
- Android first. Verify actual support for chosen SDK and ONNX operators by running native proof-of-concept; package availability alone does not mean exported model runs efficiently.

### Agent orchestration

- LangGraph interrupts and persisted state: https://docs.langchain.com/oss/python/langgraph/interrupts
- LangGraph persistence: https://docs.langchain.com/oss/python/langgraph/persistence
- Checkpoints/restarts must not replay side effects; approval is a separate atomic domain operation.

### Backend / storage / safety

- pgvector for later embedding retrieval (optional): https://github.com/pgvector/pgvector
- Supabase asymmetric JWT signing / JWKS requirements: https://supabase.com/docs/guides/auth/signing-keys
- AWS S3 presigned URL lifecycle: https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html
- OWASP API Security Top 10: https://owasp.org/API-Security/editions/2023/en/0x11-t10/
- OWASP Top 10 for LLM/GenAI: https://genai.owasp.org/llm-top-10/

## Initial content acquisition checklist

- [ ] All 10–20 demo products have recorded `owner/source/license` in dataset manifest.
- [ ] People/faces avoided; personal metadata stripped from released images.
- [ ] Training/validation/test split is by capture session/setup and frozen.
- [ ] Bounding box labels and per-SKU labels are separately represented.
- [ ] Synthetic/demo data is visibly labeled; no claims of connection to real store inventory.
- [ ] Model weights include architecture, code license, training assets and reproducibility metadata.
- [ ] If using branded items or retail locations, rights and terms checked before public video/web demo.
