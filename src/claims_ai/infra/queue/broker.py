"""Shared Dramatiq broker configuration."""

import dramatiq
from dramatiq.brokers.redis import RedisBroker

from claims_ai.infra.settings import get_settings

settings = get_settings()
broker = RedisBroker(url=settings.redis_url)  # type: ignore[no-untyped-call]
dramatiq.set_broker(broker)
