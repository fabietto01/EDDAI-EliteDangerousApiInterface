from collections.abc import Generator
from health_check.views import HealthCheckView
from health_check.base import HealthCheck
from health_check.contrib.redis import Redis
from django.conf import settings
from django.db import transaction
from django.http import HttpResponseForbidden
from django.utils.decorators import method_decorator
from redis.asyncio import Redis as RedisClient


class CustomHealthCheckView(HealthCheckView):
    @method_decorator(transaction.non_atomic_requests)
    async def dispatch(self, request, *args, **kwargs):
        if request.META.get("REMOTE_ADDR") not in {"127.0.0.1", "::1"}:
            return HttpResponseForbidden()
        return await super().dispatch(request, *args, **kwargs)

    checks = [
        "health_check.Cache",
        "health_check.Database",
        "health_check.Mail",
        "health_check.contrib.celery.Ping",
        (
            "health_check.contrib.rabbitmq.RabbitMQ",
            {"amqp_url": settings.CELERY_BROKER_URL},
        ),
        (
            "health_check.contrib.redis.Redis",
            {
                "client_factory": lambda: RedisClient.from_url(
                    settings.CELERY_RESULT_BACKEND
                )
            },
        ),
        (
            "health_check.contrib.redis.Redis",
            {
                "client_factory": lambda: RedisClient.from_url(
                    settings.CACHEOPS_REDIS
                )
            }
        )
    ]