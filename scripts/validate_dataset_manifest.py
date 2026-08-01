"""Validate the safe handoff manifest before any model work begins."""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, StringConstraints, ValidationError


class DatasetAsset(BaseModel):
    model_config = ConfigDict(extra="forbid")

    asset_id: Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_.:-]+$")]
    object_path: str
    sha256: Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
    source_url: HttpUrl
    license: Annotated[str, StringConstraints(min_length=1, max_length=200)]
    synthetic: bool
    document_type: Literal[
        "prescription", "invoice", "receipt", "laboratory_report", "imaging_report"
    ]
    language: Literal["fa", "en", "fa-en"]
    page_count: int = Field(ge=1, le=100)
    labels: dict[str, Any]
    group_key: Annotated[str, StringConstraints(min_length=1, max_length=200)]
    captured_at: date


def validate(path: Path) -> int:
    failures = 0
    identifiers: set[str] = set()
    with path.open(encoding="utf-8") as manifest:
        for line_number, raw_line in enumerate(manifest, start=1):
            try:
                asset = DatasetAsset.model_validate(json.loads(raw_line))
                if asset.asset_id in identifiers:
                    raise ValueError("duplicate asset_id")
                identifiers.add(asset.asset_id)
            except (json.JSONDecodeError, ValidationError, ValueError) as exc:
                failures += 1
                print(f"line {line_number}: {exc}", file=sys.stderr)
    print(f"validated={len(identifiers)} failures={failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: validate_dataset_manifest.py MANIFEST.jsonl")
    raise SystemExit(validate(Path(sys.argv[1])))
