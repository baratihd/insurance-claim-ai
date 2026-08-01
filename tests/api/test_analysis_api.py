from typing import NoReturn

from fastapi.testclient import TestClient

from claims_ai.api.dependencies import AppContainer
from claims_ai.api.main import create_app
from claims_ai.apps.services import AnalysisApplicationService
from claims_ai.infra.memory import FakeObjectStore, MemoryUnitOfWorkFactory
from claims_ai.infra.settings import Settings


class UnusedTokenVerifier:
    async def verify(self, token: str) -> NoReturn:
        raise AssertionError(f"token verifier should not be called: {token}")


def make_client() -> TestClient:
    settings = Settings(environment="test", auth_disabled=True, fake_malware_scanner=True)
    factory = MemoryUnitOfWorkFactory()
    service = AnalysisApplicationService(uow_factory=factory, object_store=FakeObjectStore())
    container = AppContainer(
        settings=settings,
        service=service,
        token_verifier=UnusedTokenVerifier(),
    )
    return TestClient(create_app(container))


def test_analysis_case_and_document_intake_contract() -> None:
    with make_client() as client:
        response = client.post(
            "/v1/analysis-cases",
            headers={"Idempotency-Key": "create-case-001"},
            json={
                "external_case_id": "tenant-case-123",
                "service_types": ["pharmacy"],
                "context": {"service_code": "RX"},
            },
        )
        assert response.status_code == 201, response.text
        analysis_case_id = response.json()["id"]

        replay = client.post(
            "/v1/analysis-cases",
            headers={"Idempotency-Key": "create-case-001"},
            json={
                "external_case_id": "tenant-case-123",
                "service_types": ["pharmacy"],
                "context": {"service_code": "RX"},
            },
        )
        assert replay.json()["id"] == analysis_case_id

        registration = client.post(
            f"/v1/analysis-cases/{analysis_case_id}/documents",
            headers={"Idempotency-Key": "register-doc-001"},
            json={"media_type": "image/png", "size_bytes": 1024},
        )
        assert registration.status_code == 201, registration.text
        document_id = registration.json()["document_id"]
        assert "object-store.invalid" in registration.json()["upload"]["url"]

        completion = client.post(
            f"/v1/analysis-cases/{analysis_case_id}/documents/{document_id}/complete",
            headers={"Idempotency-Key": "complete-doc-001"},
        )
        assert completion.status_code == 202, completion.text
        assert completion.json()["status"] == "quarantined"

        aggregate = client.get(f"/v1/analysis-cases/{analysis_case_id}/result")
        assert aggregate.status_code == 200
        assert aggregate.json()["analysis_case"]["id"] == analysis_case_id
        assert aggregate.json()["documents"][0]["id"] == document_id


def test_cross_tenant_resource_is_not_disclosed() -> None:
    with make_client() as client:
        created = client.post(
            "/v1/analysis-cases",
            headers={"Idempotency-Key": "create-case-002"},
            json={"external_case_id": "case-x", "service_types": ["imaging"]},
        )
        analysis_case_id = created.json()["id"]

        response = client.get(
            f"/v1/analysis-cases/{analysis_case_id}",
            headers={"X-Dev-Tenant-ID": "00000000-0000-0000-0000-000000000002"},
        )

        assert response.status_code == 404
        assert response.json()["error"]["code"] == "RESOURCE_NOT_FOUND"


def test_validation_error_does_not_echo_input() -> None:
    with make_client() as client:
        response = client.post(
            "/v1/analysis-cases",
            headers={"Idempotency-Key": "invalid-case-001"},
            json={"external_case_id": "sensitive-value", "service_types": [], "unknown": "secret"},
        )

        assert response.status_code == 422
        assert "sensitive-value" not in response.text
        assert "secret" not in response.text


def test_openapi_describes_sidecar_contract() -> None:
    with make_client() as client:
        schema = client.get("/openapi.json").json()

    assert "/v1/analysis-cases" in schema["paths"]
    assert "/v1/analysis-cases/{analysis_case_id}/process" in schema["paths"]
    assert "/v1/claims" not in schema["paths"]
