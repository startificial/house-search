"""Scheduler service for periodic scraping jobs using APScheduler."""

import asyncio
import logging
from datetime import datetime

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from src.models import Apartment, User, get_db_session
from src.scraper.craigslist import run_scrape
from src.services.filter_service import filter_apartments_for_users
from src.services.notification_service import send_notifications_for_matches

logger = logging.getLogger(__name__)


class SchedulerService:
    """Service for managing scheduled scraping jobs."""

    def __init__(self) -> None:
        self.scheduler = AsyncIOScheduler()
        self._setup_jobs()

    def _setup_jobs(self) -> None:
        """Set up the scheduled jobs."""
        # Scrape at 8 AM, 2 PM, and 8 PM Pacific Time
        scrape_hours = [8, 14, 20]

        for hour in scrape_hours:
            self.scheduler.add_job(
                scrape_and_notify,
                CronTrigger(
                    hour=hour,
                    minute=0,
                    timezone="America/Los_Angeles",
                ),
                id=f"scrape_{hour:02d}00",
                name=f"Scrape job at {hour}:00",
                replace_existing=True,
            )

        logger.info(f"Scheduled scrape jobs at hours: {scrape_hours}")

    def start(self) -> None:
        """Start the scheduler."""
        self.scheduler.start()
        logger.info("Scheduler started")

    def stop(self) -> None:
        """Stop the scheduler."""
        self.scheduler.shutdown()
        logger.info("Scheduler stopped")

    def get_jobs(self) -> list[dict]:
        """Get list of scheduled jobs."""
        jobs = []
        for job in self.scheduler.get_jobs():
            jobs.append({
                "id": job.id,
                "name": job.name,
                "next_run": job.next_run_time.isoformat() if job.next_run_time else None,
            })
        return jobs


async def scrape_and_notify() -> dict:
    """Run scrape and send notifications - main scheduled task."""
    logger.info("Starting scheduled scrape and notify job")
    start_time = datetime.now()

    results = {
        "start_time": start_time.isoformat(),
        "apartments_scraped": 0,
        "notifications_sent": 0,
        "errors": [],
    }

    try:
        # Run the scrape
        logger.info("Running Craigslist scrape...")
        new_apartments = await run_scrape()
        results["apartments_scraped"] = len(new_apartments)
        logger.info(f"Scraped {len(new_apartments)} new apartments")

        if not new_apartments:
            logger.info("No new apartments found")
            return results

        # Filter and notify users
        with get_db_session() as db:
            # Get fresh references to apartments from this session
            apartment_ids = [apt.id for apt in new_apartments]
            apartments = db.query(Apartment).filter(Apartment.id.in_(apartment_ids)).all()

            # Filter for each user
            user_matches = filter_apartments_for_users(db, apartments)

            # Send notifications
            for user_id, matches in user_matches.items():
                user = db.query(User).filter(User.id == user_id).first()
                if not user:
                    continue

                apartments_for_user = [apt for apt, _ in matches]
                sent = send_notifications_for_matches(db, user, apartments_for_user)
                results["notifications_sent"] += sent

            db.commit()

    except Exception as e:
        logger.error(f"Error in scrape_and_notify: {e}")
        results["errors"].append(str(e))

    end_time = datetime.now()
    results["end_time"] = end_time.isoformat()
    results["duration_seconds"] = (end_time - start_time).total_seconds()

    logger.info(
        f"Scrape complete: {results['apartments_scraped']} scraped, "
        f"{results['notifications_sent']} notifications sent"
    )

    return results


async def run_manual_scrape() -> dict:
    """Run a manual scrape (for testing or admin trigger)."""
    return await scrape_and_notify()


def run_scrape_sync() -> dict:
    """Synchronous wrapper for running scrape (for CLI use)."""
    return asyncio.run(scrape_and_notify())
