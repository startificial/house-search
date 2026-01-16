"""Main entry point for the Housing Automation application."""

import asyncio
import logging
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI

from src.api.health import router as health_router
from src.api.webhooks import router as webhooks_router
from src.config import get_settings
from src.services.scheduler_service import SchedulerService, run_manual_scrape

settings = get_settings()

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
    ],
)

logger = logging.getLogger(__name__)

# Global scheduler instance
scheduler: SchedulerService | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    global scheduler

    logger.info("Starting Housing Automation service...")

    # Start scheduler
    scheduler = SchedulerService()
    scheduler.start()

    logger.info("Scheduler started with jobs:")
    for job in scheduler.get_jobs():
        logger.info(f"  - {job['name']}: next run at {job['next_run']}")

    yield

    # Shutdown
    logger.info("Shutting down Housing Automation service...")
    if scheduler:
        scheduler.stop()


# Create FastAPI app
app = FastAPI(
    title="Housing Automation API",
    description="Automated apartment search with SMS notifications and AI-powered outreach",
    version="0.1.0",
    lifespan=lifespan,
)

# Include routers
app.include_router(health_router)
app.include_router(webhooks_router, prefix="/webhooks")


@app.post("/admin/scrape")
async def trigger_manual_scrape() -> dict:
    """Manually trigger a scrape (for testing/admin use)."""
    logger.info("Manual scrape triggered")
    result = await run_manual_scrape()
    return result


@app.get("/admin/jobs")
async def list_scheduled_jobs() -> list[dict]:
    """List all scheduled jobs."""
    if scheduler:
        return scheduler.get_jobs()
    return []


def main() -> None:
    """Run the application."""
    import uvicorn

    uvicorn.run(
        "src.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.app_env == "development",
    )


if __name__ == "__main__":
    main()
