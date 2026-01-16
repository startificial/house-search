"""Craigslist scraper for SF Bay Area apartment listings."""

import asyncio
import logging
import re
from datetime import datetime, timezone
from typing import Any

import httpx
from bs4 import BeautifulSoup
from craigslist import CraigslistHousing
from sqlalchemy.orm import Session

from src.config import get_settings
from src.models import Apartment, get_db_session

logger = logging.getLogger(__name__)
settings = get_settings()

# SF Bay Area sub-regions for Craigslist
SFBAY_AREAS = {
    "sfc": "San Francisco",
    "eby": "East Bay",
    "nby": "North Bay",
    "sby": "South Bay",
    "pen": "Peninsula",
}


class CraigslistScraper:
    """Scraper for Craigslist SF Bay Area apartment listings."""

    def __init__(self) -> None:
        self.site = "sfbay"
        self.category = "apa"  # Apartments for rent
        self.delay = settings.scrape_delay_seconds
        self.max_listings = settings.max_listings_per_area

    async def scrape_all_areas(self) -> list[Apartment]:
        """Scrape all SF Bay Area sub-regions."""
        all_apartments: list[Apartment] = []

        for area_code, area_name in SFBAY_AREAS.items():
            logger.info(f"Scraping Craigslist {area_name} ({area_code})...")
            try:
                apartments = await self.scrape_area(area_code)
                all_apartments.extend(apartments)
                logger.info(f"Found {len(apartments)} new listings in {area_name}")
            except Exception as e:
                logger.error(f"Error scraping {area_name}: {e}")
                continue

        return all_apartments

    async def scrape_area(
        self,
        area: str,
        filters: dict[str, Any] | None = None,
    ) -> list[Apartment]:
        """Scrape a specific Craigslist area."""
        default_filters = {
            "has_image": True,
        }
        if filters:
            default_filters.update(filters)

        cl = CraigslistHousing(
            site=self.site,
            area=area,
            category=self.category,
            filters=default_filters,
        )

        apartments: list[Apartment] = []
        count = 0

        for result in cl.get_results(sort_by="newest", limit=self.max_listings):
            # Rate limiting
            await asyncio.sleep(self.delay)
            count += 1

            try:
                apartment = await self._process_listing(result, area)
                if apartment:
                    apartments.append(apartment)
            except Exception as e:
                logger.warning(f"Error processing listing {result.get('id')}: {e}")
                continue

            if count >= self.max_listings:
                break

        return apartments

    async def _process_listing(
        self,
        result: dict[str, Any],
        area: str,
    ) -> Apartment | None:
        """Process a single listing result into an Apartment object."""
        source_id = result.get("id")
        if not source_id:
            return None

        # Check if listing already exists
        with get_db_session() as db:
            existing = db.query(Apartment).filter(
                Apartment.source == "craigslist",
                Apartment.source_id == source_id,
            ).first()

            if existing:
                logger.debug(f"Listing {source_id} already exists, skipping")
                return None

        # Parse price
        price = None
        price_str = result.get("price")
        if price_str:
            price_match = re.search(r"\$?([\d,]+)", str(price_str))
            if price_match:
                price = int(price_match.group(1).replace(",", ""))

        # Parse bedrooms/bathrooms from the listing name
        bedrooms, bathrooms = self._parse_beds_baths(result.get("name", ""))

        # Get more details from the listing page
        listing_url = result.get("url", "")
        reply_email = None
        description = None
        images: list[str] = []

        if listing_url:
            try:
                details = await self._fetch_listing_details(listing_url)
                reply_email = details.get("reply_email")
                description = details.get("description")
                images = details.get("images", [])
            except Exception as e:
                logger.warning(f"Could not fetch details for {listing_url}: {e}")

        # Parse location
        where = result.get("where") or ""
        geotag = result.get("geotag")

        # Create apartment object
        apartment = Apartment(
            source="craigslist",
            source_id=source_id,
            url=listing_url,
            title=result.get("name", "")[:500],
            price=price,
            bedrooms=bedrooms,
            bathrooms=bathrooms,
            neighborhood=where,
            city=SFBAY_AREAS.get(area, ""),
            state="CA",
            latitude=geotag[0] if geotag else None,
            longitude=geotag[1] if geotag else None,
            description=description,
            images=images if images else None,
            reply_email=reply_email,
            date_posted=self._parse_datetime(result.get("datetime")),
            raw_data=result,
        )

        # Save to database
        with get_db_session() as db:
            db.add(apartment)
            db.commit()
            db.refresh(apartment)
            logger.info(f"Saved new listing: {apartment.title[:50]}... (${apartment.price})")
            return apartment

        return None

    def _parse_beds_baths(self, name: str) -> tuple[int | None, float | None]:
        """Parse bedrooms and bathrooms from listing title."""
        bedrooms = None
        bathrooms = None

        # Match patterns like "2br / 1ba", "2BR/1BA", "2 bed 1 bath"
        bed_match = re.search(r"(\d+)\s*(?:br|bed|bedroom)", name, re.IGNORECASE)
        if bed_match:
            bedrooms = int(bed_match.group(1))

        bath_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:ba|bath|bathroom)", name, re.IGNORECASE)
        if bath_match:
            bathrooms = float(bath_match.group(1))

        return bedrooms, bathrooms

    def _parse_datetime(self, dt_str: str | None) -> datetime | None:
        """Parse datetime string from Craigslist."""
        if not dt_str:
            return None
        try:
            # Craigslist typically uses format like "2025-01-15 14:30"
            return datetime.fromisoformat(dt_str.replace(" ", "T")).replace(tzinfo=timezone.utc)
        except (ValueError, AttributeError):
            return None

    async def _fetch_listing_details(self, url: str) -> dict[str, Any]:
        """Fetch additional details from the listing page."""
        details: dict[str, Any] = {}

        async with httpx.AsyncClient() as client:
            response = await client.get(url, timeout=10.0)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")

            # Get description
            desc_section = soup.find("section", {"id": "postingbody"})
            if desc_section:
                # Remove the "QR Code Link to This Post" text
                for qr in desc_section.find_all("div", {"class": "print-information"}):
                    qr.decompose()
                details["description"] = desc_section.get_text(strip=True)

            # Get reply email (Craigslist anonymous relay)
            reply_link = soup.find("a", {"class": "reply-button"})
            if reply_link:
                # The actual email is typically revealed after clicking
                # We can try to find it in the page or construct it
                email_span = soup.find("span", {"class": "reply_options"})
                if email_span:
                    email_match = re.search(
                        r"[\w\.\-]+@[\w\.\-]+\.craigslist\.org",
                        str(email_span),
                    )
                    if email_match:
                        details["reply_email"] = email_match.group(0)

            # Get images
            images = []
            gallery = soup.find("div", {"id": "thumbs"})
            if gallery:
                for img in gallery.find_all("a"):
                    href = img.get("href")
                    if href and "images" in href:
                        images.append(href)

            # Fallback to main image
            if not images:
                main_img = soup.find("img", {"class": "slide"})
                if main_img and main_img.get("src"):
                    images.append(main_img["src"])

            details["images"] = images

        return details


async def run_scrape() -> list[Apartment]:
    """Run a full scrape of all areas."""
    scraper = CraigslistScraper()
    return await scraper.scrape_all_areas()


def get_new_listings_for_notification(db: Session) -> list[Apartment]:
    """Get listings that haven't been notified yet."""
    return (
        db.query(Apartment)
        .filter(Apartment.is_active == True, Apartment.notified == False)
        .order_by(Apartment.date_scraped.desc())
        .all()
    )
