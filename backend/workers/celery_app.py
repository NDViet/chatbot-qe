"""
Celery application configuration.
"""

import os
from celery import Celery
from kombu import Exchange, Queue

# Get configuration from environment
REDIS_URL = os.getenv('CELERY_BROKER_URL', 'redis://localhost:6379/0')
RESULT_BACKEND = os.getenv('CELERY_RESULT_BACKEND', 'redis://localhost:6379/0')

# Initialize Celery app
celery_app = Celery(
    'chatbot_workers',
    broker=REDIS_URL,
    backend=RESULT_BACKEND,
    include=[
        'workers.git_ingestion_worker',
    ]
)

# Celery configuration
celery_app.conf.update(
    # Serialization
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    
    # Timezone
    timezone='UTC',
    enable_utc=True,
    
    # Task execution
    task_track_started=True,
    task_time_limit=3600,  # 1 hour max per task
    task_soft_time_limit=3300,  # Soft limit at 55 minutes
    task_acks_late=True,  # Acknowledge after task completion
    worker_prefetch_multiplier=1,  # Fetch one task at a time
    worker_max_tasks_per_child=50,  # Restart worker after 50 tasks
    
    # Result backend
    result_expires=86400,  # Results expire after 24 hours
    result_persistent=True,
    
    # Task routing
    task_default_queue='default',
    task_queues=(
        Queue('default', Exchange('default'), routing_key='default'),
        Queue('git_ingestion', Exchange('git_ingestion'), routing_key='git.#'),
        Queue('document_processing', Exchange('document_processing'), routing_key='doc.#'),
        Queue('embedding', Exchange('embedding'), routing_key='embed.#'),
    ),
    task_routes={
        'workers.ingest_git_repo': {'queue': 'git_ingestion'},
        'workers.process_document': {'queue': 'document_processing'},
        'workers.embed_and_index': {'queue': 'embedding'},
    },
    
    # Monitoring
    worker_send_task_events=True,
    task_send_sent_event=True,
)

# Beat schedule for periodic tasks
celery_app.conf.beat_schedule = {
    'sync-repos-every-hour': {
        'task': 'workers.sync_all_repositories',
        'schedule': 3600.0,  # Every hour
        'options': {'queue': 'git_ingestion'}
    },
    'cleanup-old-tasks-hourly': {
        'task': 'workers.cleanup_old_tasks',
        'schedule': 3600.0,  # Every hour (clean temp dirs older than 1 hour)
        'options': {'queue': 'default'}
    },
}

if __name__ == '__main__':
    celery_app.start()
