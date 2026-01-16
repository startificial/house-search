"""Utility to load users from YAML configuration into the database."""

import logging
from pathlib import Path

import yaml
from sqlalchemy.orm import Session

from src.models import SearchCriteria, User, get_db_session

logger = logging.getLogger(__name__)


def load_users_from_yaml(yaml_path: str | Path) -> list[User]:
    """Load users from a YAML configuration file.

    Returns list of created/updated User objects.
    """
    yaml_path = Path(yaml_path)

    if not yaml_path.exists():
        raise FileNotFoundError(f"Configuration file not found: {yaml_path}")

    with open(yaml_path) as f:
        config = yaml.safe_load(f)

    users_config = config.get("users", [])
    if not users_config:
        logger.warning("No users defined in configuration")
        return []

    created_users: list[User] = []

    with get_db_session() as db:
        for user_config in users_config:
            user = _create_or_update_user(db, user_config)
            if user:
                created_users.append(user)

        db.commit()

    logger.info(f"Loaded {len(created_users)} users from configuration")
    return created_users


def _create_or_update_user(db: Session, config: dict) -> User | None:
    """Create or update a single user from configuration."""
    phone_number = config.get("phone_number")
    if not phone_number:
        logger.warning("User config missing phone_number, skipping")
        return None

    # Check if user exists
    user = db.query(User).filter(User.phone_number == phone_number).first()

    if user:
        logger.info(f"Updating existing user: {phone_number}")
    else:
        logger.info(f"Creating new user: {phone_number}")
        user = User(phone_number=phone_number)
        db.add(user)

    # Update user fields
    user.name = config.get("name", "Unknown")
    user.email = config.get("email")
    user.profile = config.get("profile", {})

    # Notification settings
    notification_settings = config.get("notification_settings", {})
    user.quiet_hours_start = notification_settings.get("quiet_hours_start", 22)
    user.quiet_hours_end = notification_settings.get("quiet_hours_end", 8)
    user.timezone = notification_settings.get("timezone", "America/Los_Angeles")
    user.notifications_enabled = True
    user.is_active = True

    db.flush()  # Get user ID

    # Handle search criteria
    searches = config.get("searches", [])
    _update_search_criteria(db, user, searches)

    return user


def _update_search_criteria(
    db: Session,
    user: User,
    searches: list[dict],
) -> None:
    """Update search criteria for a user."""
    # Deactivate existing criteria
    db.query(SearchCriteria).filter(
        SearchCriteria.user_id == user.id
    ).update({"is_active": False})

    for search_config in searches:
        name = search_config.get("name", "Default Search")

        # Check if criteria with this name exists
        criteria = (
            db.query(SearchCriteria)
            .filter(
                SearchCriteria.user_id == user.id,
                SearchCriteria.name == name,
            )
            .first()
        )

        if not criteria:
            criteria = SearchCriteria(user_id=user.id, name=name)
            db.add(criteria)

        # Update criteria fields
        criteria.cities = search_config.get("cities")
        criteria.zip_codes = search_config.get("zip_codes")
        criteria.neighborhoods = search_config.get("neighborhoods")
        criteria.craigslist_areas = search_config.get("craigslist_areas")
        criteria.min_price = search_config.get("min_price")
        criteria.max_price = search_config.get("max_price")
        criteria.min_bedrooms = search_config.get("min_bedrooms")
        criteria.max_bedrooms = search_config.get("max_bedrooms")
        criteria.min_bathrooms = search_config.get("min_bathrooms")
        criteria.max_bathrooms = search_config.get("max_bathrooms")
        criteria.min_sqft = search_config.get("min_sqft")
        criteria.max_sqft = search_config.get("max_sqft")
        criteria.required_amenities = search_config.get("required_amenities")
        criteria.include_keywords = search_config.get("include_keywords")
        criteria.exclude_keywords = search_config.get("exclude_keywords")
        criteria.has_images = search_config.get("has_images", True)
        criteria.is_active = True

        logger.debug(f"Updated search criteria: {name}")


def main() -> None:
    """CLI entry point for loading users."""
    import sys

    if len(sys.argv) > 1:
        yaml_path = sys.argv[1]
    else:
        yaml_path = "config/users.yaml"

    try:
        users = load_users_from_yaml(yaml_path)
        print(f"Successfully loaded {len(users)} users")
        for user in users:
            print(f"  - {user.name} ({user.phone_number})")
    except Exception as e:
        print(f"Error loading users: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
