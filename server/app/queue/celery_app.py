"""
Celery application configuration.
"""
from celery import Celery
from kombu import Queue

from app.core.config import settings

# Create Celery app
celery_app = Celery(
    "rag_platform",
    broker=settings.celery_broker_url or settings.redis_url,
    backend=settings.celery_result_backend_url or settings.celery_broker_url or settings.redis_url,
)

# Celery configuration
celery_app.conf.update(
    # Task settings
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    
    # Task execution settings
    task_acks_late=True,  # Acknowledge after task completes
    task_reject_on_worker_lost=True,  # Requeue if worker dies
    # Enrichment can legitimately take tens of minutes for large multimodal
    # documents. Keep the Redis lease above the one-hour hard task limit so a
    # still-running task is not delivered a second time.
    broker_transport_options={"visibility_timeout": 7200},
    result_backend_transport_options={"visibility_timeout": 7200},
    task_time_limit=3600,  # 1 hour hard limit
    task_soft_time_limit=3300,  # 55 min soft limit
    
    # Worker settings
    worker_prefetch_multiplier=1,  # One task at a time per worker
    worker_concurrency=4,  # Number of concurrent workers
    
    # Result backend settings
    result_expires=86400,  # Results expire after 24 hours
    result_extended=True,  # Store additional task metadata
    
    # Retry settings
    task_default_retry_delay=60,  # 1 minute default retry delay
    task_max_retries=3,  # Max 3 retries
    broker_connection_retry_on_startup=True,
    
    # Task routing
    task_routes={
        "app.queue.tasks.ocr.*": {"queue": "ocr"},
        "app.queue.tasks.index.*": {"queue": "index"},
        "app.queue.tasks.enrichment.*": {"queue": "enrichment"},
        "app.queue.tasks.study.*": {"queue": "study"},
        "app.queue.tasks.memori_tasks.*": {"queue": "memori"},
        "app.queue.tasks.agentic.*": {"queue": "agentic"},
    },
    
    # Queue definitions
    task_queues=(
        Queue("default", routing_key="default"),
        Queue("ocr", routing_key="ocr"),
        Queue("index", routing_key="index"),
        Queue("enrichment", routing_key="enrichment"),
        Queue("study", routing_key="study"),
        Queue("memori", routing_key="memori"),
        Queue("agentic", routing_key="agentic"),
    ),
    
    # Default queue
    task_default_queue="default",
    task_default_routing_key="default",
)

# Keep autodiscovery for future app-level task packages. Docker workers use
# --include for their own queue modules so each process has a small import set.
celery_app.autodiscover_tasks(["app"])


# Each prefork child owns its exporter; never share a parent thread/connection.
from celery.signals import worker_process_init, worker_process_shutdown


@worker_process_init.connect
def start_execution_exporter(**kwargs):
    from app.services.conversation.execution_exporter import get_exporter
    get_exporter()


@worker_process_shutdown.connect
def stop_execution_exporter(**kwargs):
    from app.services.conversation.execution_exporter import close_exporter
    close_exporter()
