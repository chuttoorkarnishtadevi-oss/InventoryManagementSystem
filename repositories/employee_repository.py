"""Database operations for employee accounts and profiles.

This module is deliberately UI- and Flask-independent. Tkinter and Flask
should call the shared core service, which in turn calls this repository.
Passwords must be hashed before they are passed to create_employee().
"""

from database import connect_db


ALLOWED_DEPARTMENTS = {"crochet", "jewellery", "general"}
ALLOWED_EMPLOYMENT_STATUSES = {"active", "inactive", "on_leave", "terminated"}


def _row_to_dict(cursor, row):
    """Convert a psycopg tuple row into a dictionary."""
    if row is None:
        return None
    columns = [column.name for column in cursor.description]
    return dict(zip(columns, row))


def create_employee(
    *,
    username,
    password_hash,
    full_name,
    job_title,
    department,
    phone=None,
    email=None,
    date_hired=None,
):
    """Create an employee login and profile in one database transaction.

    password_hash must be produced by the application's password-hashing
    function. This repository never receives or stores a plain-text password.

    Returns:
        dict with user_id and employee_id.

    Raises:
        ValueError for invalid input.
        psycopg database exceptions for database errors (including duplicate
        usernames). The caller should catch and present a friendly message.
    """
    username = (username or "").strip()
    full_name = (full_name or "").strip()
    job_title = (job_title or "").strip()
    department = (department or "").strip().lower()

    if not username:
        raise ValueError("Username is required.")
    if not password_hash:
        raise ValueError("A password hash is required.")
    if not full_name:
        raise ValueError("Employee full name is required.")
    if not job_title:
        raise ValueError("Job title is required.")
    if department not in ALLOWED_DEPARTMENTS:
        raise ValueError("Select a valid department.")

    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO users (username, password_hash, full_name, role, is_active)
                VALUES (%s, %s, %s, 'employee', TRUE)
                RETURNING user_id
                """,
                (username, password_hash, full_name),
            )
            user_id = cursor.fetchone()[0]

            cursor.execute(
                """
                INSERT INTO employee_profiles
                    (user_id, job_title, department, phone, email,
                     employment_status, date_hired)
                VALUES (%s, %s, %s, %s, %s, 'active', %s)
                RETURNING employee_id
                """,
                (
                    user_id,
                    job_title,
                    department,
                    (phone or "").strip() or None,
                    (email or "").strip() or None,
                    date_hired,
                ),
            )
            employee_id = cursor.fetchone()[0]

    return {"user_id": user_id, "employee_id": employee_id}


def get_employee(user_id):
    """Return one employee profile and login status, or None."""
    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    u.user_id,
                    u.username,
                    u.full_name,
                    u.role,
                    u.is_active AS account_is_active,
                    u.created_at AS account_created_at,
                    ep.employee_id,
                    ep.job_title,
                    ep.department,
                    ep.phone,
                    ep.email,
                    ep.employment_status,
                    ep.date_hired,
                    ep.created_at AS profile_created_at,
                    ep.updated_at AS profile_updated_at
                FROM users AS u
                INNER JOIN employee_profiles AS ep ON ep.user_id = u.user_id
                WHERE u.user_id = %s AND u.role = 'employee'
                """,
                (user_id,),
            )
            return _row_to_dict(cursor, cursor.fetchone())


def get_employee_by_username(username):
    """Return an employee profile by username, or None.

    Do not expose password_hash through this method. Authentication should
    use a separate narrowly-scoped query in the authentication service.
    """
    username = (username or "").strip()
    if not username:
        return None

    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    u.user_id,
                    u.username,
                    u.full_name,
                    u.role,
                    u.is_active AS account_is_active,
                    ep.employee_id,
                    ep.job_title,
                    ep.department,
                    ep.phone,
                    ep.email,
                    ep.employment_status,
                    ep.date_hired
                FROM users AS u
                INNER JOIN employee_profiles AS ep ON ep.user_id = u.user_id
                WHERE LOWER(u.username) = LOWER(%s)
                  AND u.role = 'employee'
                """,
                (username,),
            )
            return _row_to_dict(cursor, cursor.fetchone())


def list_employees(
    *,
    department=None,
    employment_status=None,
    search=None,
    include_inactive=True,
):
    """Return employee profiles for the admin directory."""
    conditions = ["u.role = 'employee'"]
    params = []

    if department:
        department = department.strip().lower()
        if department not in ALLOWED_DEPARTMENTS:
            raise ValueError("Invalid department filter.")
        conditions.append("ep.department = %s")
        params.append(department)

    if employment_status:
        employment_status = employment_status.strip().lower()
        if employment_status not in ALLOWED_EMPLOYMENT_STATUSES:
            raise ValueError("Invalid employment status filter.")
        conditions.append("ep.employment_status = %s")
        params.append(employment_status)

    if search and search.strip():
        term = f"%{search.strip()}%"
        conditions.append(
            "(u.full_name ILIKE %s OR u.username ILIKE %s "
            "OR ep.job_title ILIKE %s OR ep.email ILIKE %s)"
        )
        params.extend([term, term, term, term])

    if not include_inactive:
        conditions.append("u.is_active = TRUE")
        conditions.append("ep.employment_status = 'active'")

    query = f"""
        SELECT
            u.user_id,
            u.username,
            u.full_name,
            u.is_active AS account_is_active,
            ep.employee_id,
            ep.job_title,
            ep.department,
            ep.phone,
            ep.email,
            ep.employment_status,
            ep.date_hired,
            ep.created_at AS profile_created_at
        FROM users AS u
        INNER JOIN employee_profiles AS ep ON ep.user_id = u.user_id
        WHERE {" AND ".join(conditions)}
        ORDER BY LOWER(u.full_name), u.user_id
    """

    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(query, params)
            columns = [column.name for column in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]


def update_employee_profile(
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
    """Update an employee's profile and display name.

    This does not change the employee's system role or password.
    """
    full_name = (full_name or "").strip()
    job_title = (job_title or "").strip()
    department = (department or "").strip().lower()
    employment_status = (employment_status or "").strip().lower()

    if not full_name:
        raise ValueError("Employee full name is required.")
    if not job_title:
        raise ValueError("Job title is required.")
    if department not in ALLOWED_DEPARTMENTS:
        raise ValueError("Select a valid department.")
    if employment_status not in ALLOWED_EMPLOYMENT_STATUSES:
        raise ValueError("Select a valid employment status.")

    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                UPDATE users
                SET full_name = %s
                WHERE user_id = %s AND role = 'employee'
                RETURNING user_id
                """,
                (full_name, user_id),
            )
            if cursor.fetchone() is None:
                raise ValueError("Employee account was not found.")

            cursor.execute(
                """
                UPDATE employee_profiles
                SET job_title = %s,
                    department = %s,
                    phone = %s,
                    email = %s,
                    date_hired = %s,
                    employment_status = %s,
                    updated_at = CURRENT_TIMESTAMP
                WHERE user_id = %s
                """,
                (
                    job_title,
                    department,
                    (phone or "").strip() or None,
                    (email or "").strip() or None,
                    date_hired,
                    employment_status,
                    user_id,
                ),
            )

            # Keep login availability aligned with employment status.
            cursor.execute(
                """
                UPDATE users
                SET is_active = %s
                WHERE user_id = %s AND role = 'employee'
                """,
                (employment_status == "active", user_id),
            )

    return get_employee(user_id)


def set_employee_account_active(user_id, is_active):
    """Enable or disable employee login without deleting employee history."""
    if not isinstance(is_active, bool):
        raise ValueError("is_active must be True or False.")

    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                UPDATE users
                SET is_active = %s
                WHERE user_id = %s AND role = 'employee'
                RETURNING user_id
                """,
                (is_active, user_id),
            )
            if cursor.fetchone() is None:
                raise ValueError("Employee account was not found.")

            if not is_active:
                cursor.execute(
                    """
                    UPDATE employee_profiles
                    SET employment_status = 'inactive',
                        updated_at = CURRENT_TIMESTAMP
                    WHERE user_id = %s
                    """,
                    (user_id,),
                )
            else:
                cursor.execute(
                    """
                    UPDATE employee_profiles
                    SET employment_status = 'active',
                        updated_at = CURRENT_TIMESTAMP
                    WHERE user_id = %s
                      AND employment_status = 'inactive'
                    """,
                    (user_id,),
                )

    return get_employee(user_id)


def username_exists(username):
    """Return True if a username is already registered."""
    username = (username or "").strip()
    if not username:
        return False

    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT 1 FROM users WHERE LOWER(username) = LOWER(%s) LIMIT 1",
                (username,),
            )
            return cursor.fetchone() is not None
