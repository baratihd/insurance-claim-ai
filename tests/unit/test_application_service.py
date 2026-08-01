from uuid import uuid4

import pytest

from claims_ai.apps.auth import Actor, Role
from claims_ai.apps.dto import CreateAnalysisCase
from claims_ai.apps.services import AnalysisApplicationService
from claims_ai.core.errors import IdempotencyConflict
from claims_ai.core.models import TenantId, TreatmentServiceType
from claims_ai.infra.memory import FakeObjectStore, MemoryUnitOfWorkFactory


@pytest.mark.asyncio
async def test_create_case_is_idempotent_and_tenant_scoped() -> None:
    factory = MemoryUnitOfWorkFactory()
    service = AnalysisApplicationService(uow_factory=factory, object_store=FakeObjectStore())
    actor = Actor("tenant-client", TenantId(uuid4()), frozenset({Role.CLAIM_SUBMITTER}))
    command = CreateAnalysisCase(
        external_case_id="case-1",
        service_types=(TreatmentServiceType.PHARMACY,),
        integration_id=None,
        contract_version=None,
        service_date=None,
        context={},
    )

    first = await service.create_case(
        actor=actor,
        command=command,
        idempotency_key="same-key",
        request_hash="hash-1",
        trace_id="trace",
    )
    replay = await service.create_case(
        actor=actor,
        command=command,
        idempotency_key="same-key",
        request_hash="hash-1",
        trace_id="trace",
    )

    assert replay.id == first.id
    assert len(factory.state.cases) == 1

    with pytest.raises(IdempotencyConflict):
        await service.create_case(
            actor=actor,
            command=command,
            idempotency_key="same-key",
            request_hash="different-hash",
            trace_id="trace",
        )
