import os

from celery import Celery

redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
broker_url = os.getenv("CELERY_BROKER_URL", redis_url)
result_backend_url = os.getenv("CELERY_RESULT_BACKEND", redis_url)

celery = Celery(
    "worker",
    include=["app.workers.task"],
    broker=broker_url,
    backend=result_backend_url
)

celery.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    broker_connection_retry_on_startup=True,
    broker_connection_max_retries=None,
    redis_retry_on_timeout=True,
    redis_socket_keepalive=True,
    result_backend_always_retry=True,
    result_backend_max_retries=None,
    result_backend_transport_options={
        "retry_policy": {
            "max_retries": None,
            "interval_start": 0,
            "interval_step": 0.2,
            "interval_max": 1,
        }
    },
)

celery.autodiscover_tasks(["app.workers"])