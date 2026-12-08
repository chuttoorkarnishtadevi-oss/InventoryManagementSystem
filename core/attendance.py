
from datetime import datetime

from repositories import attendance_repository
from repositories import authorization_repository


def _require_active_employee(user_id):
    if not authorization_repository.is_active_employee(user_id):
        raise PermissionError("An active employee account is required.")


def _require_active_admin(admin_user_id):
    if not authorization_repository.is_active_admin(admin_user_id):
        raise PermissionError("Only an active admin can perform this action.")


def clock_in(user_id, employee_notes=None):
    """Start a shift for the authenticated employee."""
    _require_active_employee(user_id)
    if attendance_repository.get_open_attendance(user_id):
        raise ValueError("You already have an open shift.")
    return attendance_repository.clock_in(user_id, employee_notes)


def clock_out(user_id):
    """End the authenticated employee's open shift."""
    _require_active_employee(user_id)
    return attendance_repository.clock_out(user_id)


def start_break(user_id, break_notes=None):
    """Start a break during the employee's open shift."""
    _require_active_employee(user_id)
    if not attendance_repository.get_open_attendance(user_id):
        raise ValueError("You must clock in before starting a break.")
    return attendance_repository.start_break(user_id, break_notes)


def end_break(user_id, break_notes=None):
    """End the authenticated employee's current break."""
    _require_active_employee(user_id)
    return attendance_repository.end_break(user_id, break_notes)


def get_current_attendance(user_id):
    """Get the authenticated employee's current open shift."""
    _require_active_employee(user_id)
    return attendance_repository.get_open_attendance(user_id)


def get_my_attendance(user_id, *, start_date=None, end_date=None, limit=100):
    """Get only the authenticated employee's attendance history."""
    _require_active_employee(user_id)
    return attendance_repository.list_attendance(
        user_id=user_id,
        start_date=start_date,
        end_date=end_date,
        limit=limit,
    )


def get_my_breaks(user_id, attendance_id):
    """Get breaks only when the shift belongs to the authenticated employee."""
    _require_active_employee(user_id)
    records = attendance_repository.list_attendance(
        user_id=user_id,
        limit=5000,
    )
    if not any(row["attendance_id"] == attendance_id for row in records):
        raise PermissionError("You cannot view breaks for this shift.")
    return attendance_repository.list_breaks(attendance_id)


def get_admin_attendance(
    admin_user_id, *, user_id=None, start_date=None, end_date=None, limit=500
):
    """Admin attendance directory/report query."""
    _require_active_admin(admin_user_id)
    return attendance_repository.list_attendance(
        user_id=user_id,
        start_date=start_date,
        end_date=end_date,
        limit=limit,
    )


def correct_attendance(
    admin_user_id,
    *,
    attendance_id,
    field_name,
    new_value,
    reason,
    break_id=None,
):
    """Admin-only correction with an audit record.

    Timestamp fields accept datetime objects (prefer timezone-aware values).
    Status accepts open, completed or needs_review.
    """
    _require_active_admin(admin_user_id)

    if field_name in {"clock_in", "clock_out", "break_start", "break_end"}:
        if not isinstance(new_value, datetime):
            raise ValueError("Attendance timestamps must be datetime values.")
        if new_value.tzinfo is None or new_value.utcoffset() is None:
            raise ValueError("Use a timezone-aware datetime for corrections.")

    if not (reason or "").strip():
        raise ValueError("A reason is required for every attendance correction.")

    return attendance_repository.apply_attendance_correction(
        attendance_id=attendance_id,
        corrected_by=admin_user_id,
        field_name=field_name,
        new_value=new_value,
        reason=reason,
        break_id=break_id,
    )

