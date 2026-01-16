"""Filtering service to match apartments against user search criteria."""

import logging
import re
from typing import Sequence

from sqlalchemy.orm import Session

from src.models import Apartment, SearchCriteria, User

logger = logging.getLogger(__name__)


class FilterService:
    """Service to filter apartments based on user search criteria."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_matching_apartments(
        self,
        user: User,
        apartments: Sequence[Apartment],
    ) -> list[tuple[Apartment, SearchCriteria]]:
        """Get apartments matching any of the user's search criteria.

        Returns a list of (apartment, matching_criteria) tuples.
        """
        if not user.is_active or not user.notifications_enabled:
            return []

        criteria_list = (
            self.db.query(SearchCriteria)
            .filter(
                SearchCriteria.user_id == user.id,
                SearchCriteria.is_active == True,
            )
            .all()
        )

        if not criteria_list:
            logger.warning(f"No active search criteria for user {user.id}")
            return []

        matches: list[tuple[Apartment, SearchCriteria]] = []
        seen_apartments: set[int] = set()

        for apartment in apartments:
            if apartment.id in seen_apartments:
                continue

            for criteria in criteria_list:
                if self._matches_criteria(apartment, criteria):
                    matches.append((apartment, criteria))
                    seen_apartments.add(apartment.id)
                    break  # Only match each apartment once

        return matches

    def _matches_criteria(
        self,
        apartment: Apartment,
        criteria: SearchCriteria,
    ) -> bool:
        """Check if an apartment matches the given search criteria."""
        # Price range check
        if criteria.min_price and apartment.price:
            if apartment.price < criteria.min_price:
                return False
        if criteria.max_price and apartment.price:
            if apartment.price > criteria.max_price:
                return False

        # Bedroom check
        if criteria.min_bedrooms and apartment.bedrooms:
            if apartment.bedrooms < criteria.min_bedrooms:
                return False
        if criteria.max_bedrooms and apartment.bedrooms:
            if apartment.bedrooms > criteria.max_bedrooms:
                return False

        # Bathroom check
        if criteria.min_bathrooms and apartment.bathrooms:
            if apartment.bathrooms < criteria.min_bathrooms:
                return False
        if criteria.max_bathrooms and apartment.bathrooms:
            if apartment.bathrooms > criteria.max_bathrooms:
                return False

        # Square footage check
        if criteria.min_sqft and apartment.square_feet:
            if apartment.square_feet < criteria.min_sqft:
                return False
        if criteria.max_sqft and apartment.square_feet:
            if apartment.square_feet > criteria.max_sqft:
                return False

        # City check (case-insensitive)
        if criteria.cities:
            if not apartment.city:
                return False
            if apartment.city.lower() not in [c.lower() for c in criteria.cities]:
                return False

        # Zip code check
        if criteria.zip_codes:
            if not apartment.zip_code:
                return False
            if apartment.zip_code not in criteria.zip_codes:
                return False

        # Neighborhood check (case-insensitive partial match)
        if criteria.neighborhoods:
            if not apartment.neighborhood:
                return False
            neighborhood_lower = apartment.neighborhood.lower()
            if not any(n.lower() in neighborhood_lower for n in criteria.neighborhoods):
                return False

        # Image requirement
        if criteria.has_images:
            if not apartment.images or len(apartment.images) == 0:
                return False

        # Keyword checks on title and description
        searchable_text = f"{apartment.title or ''} {apartment.description or ''}".lower()

        # Include keywords (any match)
        if criteria.include_keywords:
            if not any(kw.lower() in searchable_text for kw in criteria.include_keywords):
                return False

        # Exclude keywords (none should match)
        if criteria.exclude_keywords:
            if any(kw.lower() in searchable_text for kw in criteria.exclude_keywords):
                return False

        # Required amenities check
        if criteria.required_amenities:
            if not self._has_required_amenities(apartment, criteria.required_amenities):
                return False

        return True

    def _has_required_amenities(
        self,
        apartment: Apartment,
        required: list[str],
    ) -> bool:
        """Check if apartment has all required amenities."""
        # Check in explicit amenities list
        apt_amenities = set()
        if apartment.amenities:
            apt_amenities = {a.lower() for a in apartment.amenities}

        # Also search in description for common amenities
        description = (apartment.description or "").lower()
        title = (apartment.title or "").lower()
        searchable = f"{title} {description}"

        # Common amenity patterns
        amenity_patterns = {
            "laundry": [r"laundry", r"washer", r"dryer", r"w/d"],
            "parking": [r"parking", r"garage", r"carport"],
            "pet": [r"pet[\s-]?friendly", r"cats?\s*ok", r"dogs?\s*ok"],
            "dishwasher": [r"dishwasher", r"d/w"],
            "ac": [r"a/?c", r"air\s*condition"],
            "gym": [r"gym", r"fitness"],
            "pool": [r"pool"],
            "balcony": [r"balcony", r"patio", r"deck"],
            "hardwood": [r"hardwood", r"wood\s*floor"],
        }

        for amenity in required:
            amenity_lower = amenity.lower()

            # Direct match in amenities list
            if amenity_lower in apt_amenities:
                continue

            # Pattern match in description
            patterns = amenity_patterns.get(amenity_lower, [amenity_lower])
            found = False
            for pattern in patterns:
                if re.search(pattern, searchable):
                    found = True
                    break

            if not found:
                return False

        return True


def filter_apartments_for_users(
    db: Session,
    apartments: list[Apartment],
) -> dict[int, list[tuple[Apartment, SearchCriteria]]]:
    """Filter apartments for all active users.

    Returns a dict mapping user_id to list of (apartment, criteria) tuples.
    """
    users = db.query(User).filter(User.is_active == True).all()
    filter_service = FilterService(db)

    results: dict[int, list[tuple[Apartment, SearchCriteria]]] = {}

    for user in users:
        matches = filter_service.get_matching_apartments(user, apartments)
        if matches:
            results[user.id] = matches
            logger.info(f"User {user.name}: {len(matches)} matching apartments")

    return results
