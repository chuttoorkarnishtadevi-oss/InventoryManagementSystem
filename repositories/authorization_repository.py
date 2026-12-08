from database import connect_db


def is_active_admin(user_id):
    """Return True only for an active account whose system role is admin."""
    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT 1
                FROM users
                WHERE user_id = %s
                  AND role = 'admin'
                  AND is_active = TRUE
                LIMIT 1
                """,
                (user_id,),
            )
            return cursor.fetchone() is not None


def is_active_employee(user_id):
    """Return True only for an active employee account and active profile."""
    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT 1
                FROM users u
                JOIN employee_profiles ep ON ep.user_id = u.user_id
                WHERE u.user_id = %s
                  AND u.role = 'employee'
                  AND u.is_active = TRUE
                  AND ep.employment_status = 'active'
                LIMIT 1
                """,
                (user_id,),
            )
            return cursor.fetchone() is not None