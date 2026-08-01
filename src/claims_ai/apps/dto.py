"""Transport-neutral commands."""

from dataclasses import dataclass
from datetime import date

from claims_ai.core.models import TreatmentServiceType

ContextValue = str | int | float | bool | None


@dataclass(frozen=True, slots=True)
class CreateAnalysisCase:
    external_case_id: str
    service_types: tuple[TreatmentServiceType, ...]
    integration_id: str | None
    contract_version: str | None
    service_date: date | None
    context: dict[str, ContextValue]


@dataclass(frozen=True, slots=True)
class RegisterDocument:
    declared_media_type: str
    declared_size_bytes: int
