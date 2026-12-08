"""Database operations for employee material permissions.

No Tkinter or Flask dependencies. Access policy decisions belong in
core/permissions.py; this module only reads/writes permission records.
"""

from database import connect_db


VALID_DEPARTMENTS = {"crochet", "jewellery", "general"}
VALID_DECISIONS = {"allow", "deny"}


def get_employee_access_context(user_id):
    """Return employee status/profile and all department grants."""
    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    u.user_id,
                    u.role,
                    u.is_active AS account_is_active,
                    ep.employee_id,
                    ep.department AS primary_department,
                    ep.employment_status
                FROM users u
                JOIN employee_profiles ep ON ep.user_id = u.user_id
                WHERE u.user_id = %s
                """,
                (user_id,),
            )
            row = cursor.fetchone()
            if row is None:
                return None
            columns = [c.name for c in cursor.description]
            profile = dict(zip(columns, row))

            cursor.execute(
                """
                SELECT department, can_view, can_record_usage
                FROM employee_department_permissions
                WHERE user_id = %s
                """,
                (user_id,),
            )
            profile["department_permissions"] = {
                department: {
                    "can_view": can_view,
                    "can_record_usage": can_record_usage,
                }
                for department, can_view, can_record_usage in cursor.fetchall()
            }
            return profile


def get_item_permission(user_id, item_id):
    """Return the explicit item permission, or None if no override exists."""
    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT access_decision, can_view, can_record_usage
                FROM employee_item_permissions
                WHERE user_id = %s AND item_id = %s
                """,
                (user_id, item_id),
            )
            row = cursor.fetchone()
            if row is None:
                return None
            return {
                "access_decision": row[0],
                "can_view": row[1],
                "can_record_usage": row[2],
            }


def get_item_department(item_id):
    """Return the assigned department for an inventory item, or None."""
    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT department
                FROM inventory_item_departments
                WHERE item_id = %s
                """,
                (item_id,),
            )
            row = cursor.fetchone()
            return row[0] if row else None


def list_department_permissions(user_id):
    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT permission_id, user_id, department, can_view,
                       can_record_usage, granted_by, granted_at
                FROM employee_department_permissions
                WHERE user_id = %s
                ORDER BY department
                """,
                (user_id,),
            )
            columns = [c.name for c in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]


def list_item_permissions(user_id):
    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    eip.permission_id,
                    eip.user_id,
                    eip.item_id,
                    ii.item_name,
                    ii.category,
                    iid.department,
                    eip.access_decision,
                    eip.can_view,
                    eip.can_record_usage,
                    eip.granted_by,
                    eip.granted_at
                FROM employee_item_permissions eip
                JOIN inventory_items ii ON ii.item_id = eip.item_id
                LEFT JOIN inventory_item_departments iid ON iid.item_id = ii.item_id
                WHERE eip.user_id = %s
                ORDER BY iid.department, ii.item_name
                """,
                (user_id,),
            )
            columns = [c.name for c in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]


def set_item_department(*, item_id, department, assigned_by=None):
    department = (department or "").strip().lower()
    if department not in VALID_DEPARTMENTS:
        raise ValueError("Invalid inventory department.")

    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO inventory_item_departments (item_id, department, assigned_by)
                VALUES (%s, %s, %s)
                ON CONFLICT (item_id)
                DO UPDATE SET department = EXCLUDED.department,
                              assigned_by = EXCLUDED.assigned_by,
                              assigned_at = CURRENT_TIMESTAMP
                RETURNING item_id, department, assigned_by, assigned_at
                """,
                (item_id, department, assigned_by),
            )
            row = cursor.fetchone()
            columns = [c.name for c in cursor.description]
            return dict(zip(columns, row))


def set_department_permission(
    *,
    user_id,
    department,
    can_view=True,
    can_record_usage=True,
    granted_by=None,
):
    department = (department or "").strip().lower()
    if department not in VALID_DEPARTMENTS:
        raise ValueError("Invalid department.")
    if not isinstance(can_view, bool) or not isinstance(can_record_usage, bool):
        raise ValueError("Permission values must be True or False.")
    if can_record_usage and not can_view:
        raise ValueError("Usage permission requires view permission.")

    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO employee_department_permissions
                    (user_id, department, can_view, can_record_usage, granted_by)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (user_id, department)
                DO UPDATE SET
                    can_view = EXCLUDED.can_view,
                    can_record_usage = EXCLUDED.can_record_usage,
                    granted_by = EXCLUDED.granted_by,
                    granted_at = CURRENT_TIMESTAMP
                RETURNING permission_id, user_id, department,
                          can_view, can_record_usage, granted_by, granted_at
                """,
                (user_id, department, can_view, can_record_usage, granted_by),
            )
            row = cursor.fetchone()
            columns = [c.name for c in cursor.description]
            return dict(zip(columns, row))


def set_item_permission(
    *,
    user_id,
    item_id,
    access_decision,
    can_view=True,
    can_record_usage=True,
    granted_by=None,
):
    access_decision = (access_decision or "").strip().lower()
    if access_decision not in VALID_DECISIONS:
        raise ValueError("Access decision must be 'allow' or 'deny'.")
    if not isinstance(can_view, bool) or not isinstance(can_record_usage, bool):
        raise ValueError("Permission values must be True or False.")

    if access_decision == "deny":
        # Matches the database CHECK constraint.
        can_view = False
        can_record_usage = False
    elif can_record_usage and not can_view:
        raise ValueError("Usage permission requires view permission.")

    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO employee_item_permissions
                    (user_id, item_id, access_decision, can_view,
                     can_record_usage, granted_by)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (user_id, item_id)
                DO UPDATE SET
                    access_decision = EXCLUDED.access_decision,
                    can_view = EXCLUDED.can_view,
                    can_record_usage = EXCLUDED.can_record_usage,
                    granted_by = EXCLUDED.granted_by,
                    granted_at = CURRENT_TIMESTAMP
                RETURNING permission_id, user_id, item_id, access_decision,
                          can_view, can_record_usage, granted_by, granted_at
                """,
                (
                    user_id, item_id, access_decision, can_view,
                    can_record_usage, granted_by,
                ),
            )
            row = cursor.fetchone()
            columns = [c.name for c in cursor.description]
            return dict(zip(columns, row))


def remove_department_permission(user_id, department):
    department = (department or "").strip().lower()
    if department not in VALID_DEPARTMENTS:
        raise ValueError("Invalid department.")
    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                DELETE FROM employee_department_permissions
                WHERE user_id = %s AND department = %s
                RETURNING permission_id
                """,
                (user_id, department),
            )
            return cursor.fetchone() is not None


def remove_item_permission(user_id, item_id):
    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                DELETE FROM employee_item_permissions
                WHERE user_id = %s AND item_id = %s
                RETURNING permission_id
                """,
                (user_id, item_id),
            )
            return cursor.fetchone() is not None
