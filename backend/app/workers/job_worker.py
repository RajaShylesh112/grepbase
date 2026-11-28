from __future__ import annotations

import asyncio
import logging
from uuid import UUID

from app.core.config import get_settings
from app.core.db import create_db_pool, create_redis_client
from app.services.job_service import JOBS_QUEUE_KEY, JobService
from app.services.project_service import ProjectService

logger = logging.getLogger("grepbase.worker")


async def run_worker() -> None:
    """Continuously pop job IDs from Redis and execute them."""
    settings = get_settings()
    pool = await create_db_pool(settings.database_url)
    redis_client = create_redis_client(settings.redis_url)
    job_service = JobService(pool, ProjectService(pool), redis_client)

    logger.info("GrepBase job worker started.")
    try:
        while True:
            item = await redis_client.brpop([JOBS_QUEUE_KEY], timeout=5)
            if item is None:
                continue
            _queue, job_id_raw = item
            try:
                await job_service.process_job(UUID(str(job_id_raw)))
            except Exception:
                logger.exception("Failed processing job %s", job_id_raw)
    finally:
        await redis_client.aclose()
        await pool.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(run_worker())
