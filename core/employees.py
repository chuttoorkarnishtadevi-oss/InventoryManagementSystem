"""Shared employee business services.

This module is called by the Tkinter admin interface now and can be reused
by Flask routes later. It contains no UI code and no SQL statements.
"""

from datetime import date

from core.security import hash_password
from repositories import employee_repository


VALID_DEPARTMENTS = {"crochet", "jewellery", "general"}
VALID_EMPLOYMENT_STATUSES = {"active", "inactive", "on_leave", "terminated"}


def _required_text(value, field_name, max_length=None):
    value = (value or "").strip()
    if not value:
        raise ValueError(f"{field_name} is required.")
    if max_length and len(value) > max_length:
        raise ValueError(f"{field_name} must be {max_length} characters or fewer.")
    return value


def _optional_text(value, field_name, max_length=None):
    value = (value or "").strip()
    if max_length and len(value) > max_length:
        raise ValueError(f"{field_name} must be {max_length} characters or fewer.")
    return value or None


def _validate_email(email):
    email = _optional_text(email, "Email", 255)
    if email and ("@" not in email or email.startswith("@") or email.endswith("@")):
        raise ValueError("Enter a valid email address.")
    return email


def _validate_date_hired(value):
    if value in (None, ""):
        return None
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value).strip())
    except ValueError:
        raise ValueError("Date hired must use YYYY-MM-DD format.")


def register_employee(
    *,
    username,
    password,
    full_name,
    job_title,
    department,
    phone=None,
    email=None,
    date_hired=None,
):
    """Validate and register an employee login and profile atomically."""
    username = _required_text(username, "Username", 100)
    password = _required_text(password, "Password")
    full_name = _required_text(full_name, "Full name", 255)
    job_title = _required_text(job_title, "Job title", 100)
    department = (department or "").strip().lower()

    if len(password) < 8:
        raise ValueError("Password must contain at least 8 characters.")
    if department not in VALID_DEPARTMENTS:
        raise ValueError("Select Crochet, Jewellery or General as the department.")

    if employee_repository.username_exists(username):
        raise ValueError("That username is already in use.")

    password_hash = hash_password(password)

    return employee_repository.create_employee(
        username=username,
        password_hash=password_hash,
        full_name=full_name,
        job_title=job_title,
        department=department,
        phone=_optional_text(phone, "Phone", 30),
        email=_validate_email(email),
        date_hired=_validate_date_hired(date_hired),
    )


def get_employee(user_id):
    """Get one employee profile by its existing users.user_id."""
    return employee_repository.get_employee(user_id)


def get_employee_by_username(username):
    """Get an employee profile by username, without returning password data."""
    return employee_repository.get_employee_by_username(username)


def list_employees(
    *,
    department=None,
    employment_status=None,
    search=None,
    include_inactive=True,
):
    """Return employee directory results for an authorised admin."""
    return employee_repository.list_employees(
        department=department,
        employment_status=employment_status,
        search=search,
        include_inactive=include_inactive,
    )


def update_employee(
    user_id,
    *,
    full_name,
    job_title,
    department,
    phone=None,
    email=None,
    date_hired=None,
    employment_status="active",
):
    """Validate and update employee profile information."""
    full_name = _required_text(full_name, "Full name", 255)
    job_title = _required_text(job_title, "Job title", 100)
    department = (department or "").strip().lower()
    employment_status = (employment_status or "").strip().lower()

    if department not in VALID_DEPARTMENTS:
        raise ValueError("Select a valid department.")
    if employment_status not in VALID_EMPLOYMENT_STATUSES:
        raise ValueError("Select a valid employment status.")

    return employee_repository.update_employee_profile(
        user_id,
        full_name=full_name,
        job_title=job_title,
        department=department,
        phone=_optional_text(phone, "Phone", 30),
        email=_validate_email(email),
        date_hired=_validate_date_hired(date_hired),
        employment_status=employment_status,
    )


def set_employee_active(user_id, is_active):
    """Enable or disable an employee login without deleting their history."""
    if not isinstance(is_active, bool):
        raise ValueError("Account status must be True or False.")
    return employee_repository.set_employee_account_active(user_id, is_active)
