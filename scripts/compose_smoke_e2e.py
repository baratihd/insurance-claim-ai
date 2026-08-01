"""Exercise the real Compose API, object store, outbox and worker pipeline."""

from __future__ import annotations

import io
import time

import httpx
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFont
from redis import Redis

from claims_ai.api.main import app


def synthetic_invoice() -> bytes:
    image = Image.new("RGB", (1200, 800), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 72)
    draw.text((100, 120), "INVOICE", fill="black", font=font, stroke_width=1)
    draw.text((100, 260), "Total amount: 125000", fill="black", font=font, stroke_width=1)
    draw.line((80, 330, 1100, 330), fill="black", width=4)
    output = io.BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


def main() -> None:
    unique = str(time.time_ns())
    with TestClient(app) as client:
        created = client.post(
            "/v1/analysis-cases",
            headers={"Idempotency-Key": f"create-{unique}"},
            json={
                "external_case_id": f"e2e-{unique}",
                "service_types": ["pharmacy"],
                "integration_id": "compose-smoke",
            },
        )
        created.raise_for_status()
        analysis_case_id = created.json()["id"]
        registration = client.post(
            f"/v1/analysis-cases/{analysis_case_id}/documents",
            headers={"Idempotency-Key": f"register-{unique}"},
            json={"media_type": "image/png", "size_bytes": len(synthetic_invoice())},
        )
        registration.raise_for_status()
        payload = registration.json()
        upload = httpx.put(
            payload["upload"]["url"],
            content=synthetic_invoice(),
            headers=payload["upload"]["required_headers"],
        )
        upload.raise_for_status()
        completed = client.post(
            f"/v1/analysis-cases/{analysis_case_id}/documents/{payload['document_id']}/complete",
            headers={"Idempotency-Key": f"complete-{unique}"},
        )
        completed.raise_for_status()
        requested = client.post(
            f"/v1/analysis-cases/{analysis_case_id}/process",
            headers={"Idempotency-Key": f"process-{unique}"},
        )
        requested.raise_for_status()
        result: dict[str, object] = {}
        for _ in range(60):
            response = client.get(f"/v1/analysis-cases/{analysis_case_id}/result")
            response.raise_for_status()
            result = response.json()
            if result["analysis_case"]["status"] not in {"received", "processing"}:
                break
            time.sleep(1)
        if result.get("analysis_case", {}).get("status") != "incomplete":
            raise RuntimeError(f"Unexpected terminal result: {result}")
        if result["documents"][0]["analysis"]["document_type"] != "invoice":
            raise RuntimeError(f"Document analysis is missing: {result}")

    redis = Redis.from_url("redis://redis:6379/0", decode_responses=True)
    events = redis.xrange("claims_ai.integration_events")
    if not any(fields.get("analysis_case_id") == analysis_case_id for _, fields in events):
        raise RuntimeError("No integration result event was published")
    print(f"analysis_case_id={analysis_case_id} status=incomplete integration_event=published")


if __name__ == "__main__":
    main()
