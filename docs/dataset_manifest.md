# Dataset manifest contract

Images and PDFs are never committed to Git. Each JSONL line describes one
synthetic or demonstrably licensed public asset:

```json
{"asset_id":"demo-prescription-001","object_path":"datasets/assets/demo-prescription-001.png","sha256":"64-lowercase-hex-characters","source_url":"https://example.invalid/source","license":"CC-BY-4.0","synthetic":true,"document_type":"prescription","language":"fa","page_count":1,"labels":{},"group_key":"template-prescription-a","captured_at":"2026-07-31"}
```

Required rules:

- `source_url` and `license` cannot be empty.
- `synthetic=false` still requires an explicit license allowing model training.
- Identifiable or leaked health documents are forbidden.
- `group_key` identifies the source/template/entity and is used to prevent
  leakage between future train, validation and test splits.
- Initial document types are `prescription`, `invoice`, `receipt`,
  `laboratory_report` and `imaging_report`.

Validate a manifest with:

```bash
uv run python scripts/validate_dataset_manifest.py datasets/manifests/example.jsonl
```
