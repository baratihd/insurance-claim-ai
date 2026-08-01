"""Transactional-outbox polling process."""

from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime

from redis.asyncio import Redis
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from claims_ai.infra.db.models import OutboxRow
from claims_ai.infra.logging import configure_logging
from claims_ai.infra.queue.actors import process_analysis_case, validate_document
from claims_ai.infra.settings import get_settings

logger = logging.getLogger(__name__)


async def dispatch_forever() -> None:
    settings = get_settings()
    configure_logging(settings.log_level)
    engine = create_async_engine(settings.migration_database_url, pool_pre_ping=True)
    redis = Redis.from_url(settings.redis_url, decode_responses=True)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    try:
        while True:
            dispatched = 0
            async with sessions.begin() as session:
                rows = (
                    await session.scalars(
                        select(OutboxRow)
                        .where(OutboxRow.published.is_(False))
                        .order_by(OutboxRow.created_at)
                        .with_for_update(skip_locked=True)
                        .limit(100)
                    )
                ).all()
                for row in rows:
                    try:
                        args = (str(row.id), str(row.tenant_id), str(row.aggregate_id))
                        if row.topic == "document.validation.requested.v1":
                            validate_document.send(*args)
                        elif row.topic == "analysis.processing.requested.v1":
                            process_analysis_case.send(*args)
                        elif row.topic == "analysis.result.ready.v1":
                            await redis.xadd(
                                settings.integration_stream,
                                {
                                    "event_id": str(row.id),
                                    "event_type": row.topic,
                                    "tenant_id": str(row.tenant_id),
                                    **row.payload,  # type: ignore[dict-item]
                                },
                            )
                        else:
                            raise ValueError(f"Unsupported outbox topic: {row.topic}")
                        row.published = True
                        row.published_at = datetime.now(UTC)
                        row.attempts += 1
                        dispatched += 1
                    except Exception as exc:
                        row.attempts += 1
                        row.last_error = type(exc).__name__
                        logger.exception({"event": "outbox.publish_failed", "topic": row.topic})
            if not dispatched:
                await asyncio.sleep(0.5)
    finally:
        await redis.aclose()
        await engine.dispose()


def run() -> None:
    asyncio.run(dispatch_forever())
