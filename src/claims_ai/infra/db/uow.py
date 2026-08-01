"""Async SQLAlchemy unit of work with transaction-local tenant context."""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from claims_ai.apps.ports import UnitOfWork
from claims_ai.core.models import TenantId
from claims_ai.infra.db.repositories import (
    SQLAnalysisCaseRepository,
    SQLAuditRepository,
    SQLDocumentRepository,
    SQLIdempotencyRepository,
    SQLOutboxRepository,
)


class SQLAlchemyUnitOfWork(UnitOfWork):
    def __init__(
        self, session_factory: async_sessionmaker[AsyncSession], tenant_id: TenantId
    ) -> None:
        self._session_factory = session_factory
        self._tenant_id = tenant_id
        self._session: AsyncSession | None = None

    async def __aenter__(self) -> SQLAlchemyUnitOfWork:
        self._session = self._session_factory()
        await self._session.begin()
        await self._session.execute(
            text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
            {"tenant_id": str(self._tenant_id)},
        )
        self.cases = SQLAnalysisCaseRepository(self._session, self._tenant_id)
        self.documents = SQLDocumentRepository(self._session, self._tenant_id)
        self.audits = SQLAuditRepository(self._session, self._tenant_id)
        self.idempotency = SQLIdempotencyRepository(self._session, self._tenant_id)
        self.outbox = SQLOutboxRepository(self._session, self._tenant_id)
        return self

    async def __aexit__(self, exc_type: object, exc: object, tb: object) -> None:
        if self._session is None:
            return
        try:
            if exc_type is None:
                await self._session.commit()
            else:
                await self._session.rollback()
        finally:
            await self._session.close()


class SQLAlchemyUnitOfWorkFactory:
    def __init__(self, database_url: str, *, use_null_pool: bool = False) -> None:
        if use_null_pool:
            self.engine = create_async_engine(database_url, poolclass=NullPool)
        else:
            self.engine = create_async_engine(database_url, pool_pre_ping=True)
        self.session_factory = async_sessionmaker(self.engine, expire_on_commit=False)

    def __call__(self, tenant_id: TenantId) -> SQLAlchemyUnitOfWork:
        return SQLAlchemyUnitOfWork(self.session_factory, tenant_id)

    async def dispose(self) -> None:
        await self.engine.dispose()
