from datetime import datetime, timedelta


LEGACY_EXPIRATION_HOURS = 48


def reservation_expiration_hours(
    configured_hours: int = LEGACY_EXPIRATION_HOURS,
    *,
    contract_created_at: datetime | None = None,
    effective_at: datetime | None = None,
) -> int:
    if configured_hours < 1:
        raise ValueError("configured_hours must be positive")
    if (
        effective_at is None
        or contract_created_at is None
        or contract_created_at < effective_at
    ):
        return LEGACY_EXPIRATION_HOURS
    return configured_hours


def reservation_expiration_deadline(
    entered_at: datetime,
    configured_hours: int = LEGACY_EXPIRATION_HOURS,
    *,
    contract_created_at: datetime | None = None,
    effective_at: datetime | None = None,
) -> datetime:
    """Return the deadline without exposing expiration policy to callers."""
    hours = reservation_expiration_hours(
        configured_hours,
        contract_created_at=contract_created_at,
        effective_at=effective_at,
    )
    return entered_at + timedelta(hours=hours)


def reservation_is_expired(
    now: datetime,
    entered_at: datetime,
    configured_hours: int = LEGACY_EXPIRATION_HOURS,
    *,
    contract_created_at: datetime | None = None,
    effective_at: datetime | None = None,
) -> bool:
    return now >= reservation_expiration_deadline(
        entered_at,
        configured_hours,
        contract_created_at=contract_created_at,
        effective_at=effective_at,
    )
