"""Pure policy rules for EventFy reservation and service domain behavior."""

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta

RESERVATION_RESPONSE_SLA = timedelta(hours=48)

CONTRACT_POLICY_CUTOVER = datetime(2026, 12, 2, tzinfo=UTC)
CONTRACT_POLICY_LEGACY = "pma-45d-v1"
CONTRACT_POLICY_CURRENT = "pma-60d-v2"
CONTRACT_DAYS_LEGACY = 45
CONTRACT_DAYS_CURRENT = 60

RESERVATION_TRANSITIONS = {
    "SOLICITADA": frozenset({"EM_ANALISE", "CANCELADA", "EXPIRADA"}),
    "EM_ANALISE": frozenset({"APROVADA", "RECUSADA", "CANCELADA", "EXPIRADA"}),
    "APROVADA": frozenset({"CONFIRMADA", "CANCELADA", "EXPIRADA"}),
    "CONFIRMADA": frozenset({"CANCELADA", "FINALIZADA"}),
    "RECUSADA": frozenset(),
    "CANCELADA": frozenset(),
    "EXPIRADA": frozenset(),
    "FINALIZADA": frozenset(),
}


def can_transition(current_status: str, next_status: str) -> bool:
    return next_status in RESERVATION_TRANSITIONS.get(current_status, frozenset())


def can_cancel_reservation(user_role: str, status: str) -> bool:
    if user_role == "ORGANIZADOR":
        return can_transition(status, "CANCELADA")
    return user_role == "PRESTADOR" and status == "CONFIRMADA"


def cancellation_window_is_open(event_start: datetime, now: datetime) -> bool:
    return now < event_start


def contract_term_policy(
    contract_created_at: datetime,
    effective_at: datetime = CONTRACT_POLICY_CUTOVER,
) -> tuple[str, int]:
    if contract_created_at.tzinfo is None or contract_created_at.utcoffset() is None:
        raise ValueError("contract_created_at must include timezone")
    if effective_at.tzinfo is None or effective_at.utcoffset() is None:
        raise ValueError("effective_at must include timezone")
    if contract_created_at < effective_at:
        return CONTRACT_POLICY_LEGACY, CONTRACT_DAYS_LEGACY
    return CONTRACT_POLICY_CURRENT, CONTRACT_DAYS_CURRENT


def contract_term_deadline(
    contract_created_at: datetime,
    effective_at: datetime = CONTRACT_POLICY_CUTOVER,
) -> datetime:
    _, days = contract_term_policy(contract_created_at, effective_at)
    return contract_created_at + timedelta(days=days)


def reservation_expiration_due(
    status: str,
    state_entered_at: datetime,
    now: datetime,
) -> bool:
    return (
        status in {"SOLICITADA", "EM_ANALISE", "APROVADA"}
        and now >= state_entered_at + RESERVATION_RESPONSE_SLA
    )


def service_period_is_available(
    requested_start: datetime,
    requested_end: datetime,
    available_periods: Sequence[tuple[datetime, datetime]],
    blocking_periods: Sequence[tuple[datetime, datetime]],
) -> bool:
    if requested_end <= requested_start:
        return False

    covered = any(
        available_start <= requested_start and available_end >= requested_end
        for available_start, available_end in available_periods
    )
    overlaps_block = any(
        block_start < requested_end and block_end > requested_start
        for block_start, block_end in blocking_periods
    )
    return covered and not overlaps_block


def can_evaluate_reservation(
    user_role: str,
    status: str,
    *,
    is_organizer_owner: bool,
    already_evaluated: bool,
) -> bool:
    return (
        user_role == "ORGANIZADOR"
        and is_organizer_owner
        and status == "FINALIZADA"
        and not already_evaluated
    )
