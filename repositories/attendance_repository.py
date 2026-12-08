"""Database operations for employee attendance and break records.

This module contains persistence logic only. It has no Tkinter or Flask
dependencies. The shared core attendance service must enforce who is allowed
to call admin correction operations and apply business rules.

All timestamps are stored as TIMESTAMPTZ. Convert to the user's display
timezone in the interface layer; do not store local-formatted timestamp text.
"""

from database import connect_db


def _dict_row(cursor, row):
    if row is None:
        return None
    return {
        column.name: value
        for column, value in zip(cursor.description, row)
    }


def get_open_attendance(user_id):
    """Return the employee's currently open shift, or None."""
    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT attendance_id, user_id, clock_in, clock_out,
                       status, employee_notes, created_at, updated_at
                FROM attendance_records
                WHERE user_id = %s AND clock_out IS NULL
                ORDER BY clock_in DESC
                LIMIT 1
                """,
                (user_id,),
            )
            return _dict_row(cursor, cursor.fetchone())


def clock_in(user_id, employee_notes=None):
    """Create an attendance record for a new shift.

    The partial unique index in the database prevents multiple open shifts.
    """
    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO attendance_records
                    (user_id, clock_in, status, employee_notes)
                VALUES (%s, CURRENT_TIMESTAMP, 'open', %s)
                RETURNING attendance_id, user_id, clock_in, clock_out,
                          status, employee_notes, created_at, updated_at
                """,
                (user_id, (employee_notes or "").strip() or None),
            )
            return _dict_row(cursor, cursor.fetchone())


def clock_out(user_id):
    """Close the employee's open shift if there is no open break.

    Returns the updated attendance row. Raises ValueError if there is no
    open shift or a break has not been ended.
    """
    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT attendance_id
                FROM attendance_records
                WHERE user_id = %s AND clock_out IS NULL
                ORDER BY clock_in DESC
                LIMIT 1
                FOR UPDATE
                """,
                (user_id,),
            )
            row = cursor.fetchone()
            if row is None:
                raise ValueError("There is no active shift to clock out from.")

            attendance_id = row[0]
            cursor.execute(
                """
                SELECT 1
                FROM attendance_breaks
                WHERE attendance_id = %s AND break_end IS NULL
                LIMIT 1
                """,
                (attendance_id,),
            )
            if cursor.fetchone():
                raise ValueError("End the active break before clocking out.")

            cursor.execute(
                """
                UPDATE attendance_records
                SET clock_out = CURRENT_TIMESTAMP,
                    status = 'completed',
                    updated_at = CURRENT_TIMESTAMP
                WHERE attendance_id = %s
                RETURNING attendance_id, user_id, clock_in, clock_out,
                          status, employee_notes, created_at, updated_at
                """,
                (attendance_id,),
            )
            return _dict_row(cursor, cursor.fetchone())


def start_break(user_id, break_notes=None):
    """Start a break for the employee's active shift."""
    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT attendance_id
                FROM attendance_records
                WHERE user_id = %s AND clock_out IS NULL
                ORDER BY clock_in DESC
                LIMIT 1
                FOR UPDATE
                """,
                (user_id,),
            )
            row = cursor.fetchone()
            if row is None:
                raise ValueError("You must clock in before starting a break.")

            attendance_id = row[0]
            cursor.execute(
                """
                SELECT 1 FROM attendance_breaks
                WHERE attendance_id = %s AND break_end IS NULL
                LIMIT 1
                """,
                (attendance_id,),
            )
            if cursor.fetchone():
                raise ValueError("A break is already in progress.")

            cursor.execute(
                """
                INSERT INTO attendance_breaks
                    (attendance_id, break_start, break_notes)
                VALUES (%s, CURRENT_TIMESTAMP, %s)
                RETURNING break_id, attendance_id, break_start, break_end,
                          break_notes, created_at
                """,
                (attendance_id, (break_notes or "").strip() or None),
            )
            return _dict_row(cursor, cursor.fetchone())


def end_break(user_id, break_notes=None):
    """End the employee's currently open break."""
    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT ar.attendance_id, ab.break_id
                FROM attendance_records ar
                JOIN attendance_breaks ab
                  ON ab.attendance_id = ar.attendance_id
                WHERE ar.user_id = %s
                  AND ar.clock_out IS NULL
                  AND ab.break_end IS NULL
                ORDER BY ab.break_start DESC
                LIMIT 1
                FOR UPDATE OF ar, ab
                """,
                (user_id,),
            )
            row = cursor.fetchone()
            if row is None:
                raise ValueError("There is no active break to end.")

            attendance_id, break_id = row
            cursor.execute(
                """
                UPDATE attendance_breaks
                SET break_end = CURRENT_TIMESTAMP,
                    break_notes = COALESCE(%s, break_notes)
                WHERE break_id = %s
                RETURNING break_id, attendance_id, break_start, break_end,
                          break_notes, created_at
                """,
                ((break_notes or "").strip() or None, break_id),
            )
            return _dict_row(cursor, cursor.fetchone())


def list_attendance(
    *,
    user_id=None,
    start_date=None,
    end_date=None,
    limit=500,
):
    """List shifts with calculated gross, break and net durations.

    Dates may be date objects. Durations are returned as PostgreSQL intervals.
    """
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        raise ValueError("limit must be an integer.")
    if not 1 <= limit <= 5000:
        raise ValueError("limit must be between 1 and 5000.")

    conditions = []
    params = []
    if user_id is not None:
        conditions.append("ar.user_id = %s")
        params.append(user_id)
    if start_date is not None:
        conditions.append("(ar.clock_in AT TIME ZONE 'Indian/Mauritius')::date >= %s")
        params.append(start_date)
    if end_date is not None:
        conditions.append("(ar.clock_in AT TIME ZONE 'Indian/Mauritius')::date <= %s")
        params.append(end_date)

    where_clause = ("WHERE " + " AND ".join(conditions)) if conditions else ""
    query = f"""
        SELECT
            ar.attendance_id,
            ar.user_id,
            u.full_name,
            ar.clock_in,
            ar.clock_out,
            ar.status,
            COUNT(ab.break_id)::INTEGER AS break_count,
            COALESCE(
                SUM(
                    CASE WHEN ab.break_end IS NOT NULL
                         THEN ab.break_end - ab.break_start
                         ELSE CURRENT_TIMESTAMP - ab.break_start
                    END
                ),
                INTERVAL '0'
            ) AS total_break_time,
            CASE WHEN ar.clock_out IS NOT NULL
                 THEN ar.clock_out - ar.clock_in
                 ELSE CURRENT_TIMESTAMP - ar.clock_in
            END AS gross_time,
            CASE WHEN ar.clock_out IS NOT NULL
                 THEN (ar.clock_out - ar.clock_in) - COALESCE(
                     SUM(
                         CASE WHEN ab.break_end IS NOT NULL
                              THEN ab.break_end - ab.break_start
                              ELSE CURRENT_TIMESTAMP - ab.break_start
                         END
                     ), INTERVAL '0'
                 )
                 ELSE (CURRENT_TIMESTAMP - ar.clock_in) - COALESCE(
                     SUM(
                         CASE WHEN ab.break_end IS NOT NULL
                              THEN ab.break_end - ab.break_start
                              ELSE CURRENT_TIMESTAMP - ab.break_start
                         END
                     ), INTERVAL '0'
                 )
            END AS net_work_time
        FROM attendance_records ar
        JOIN users u ON u.user_id = ar.user_id
        LEFT JOIN attendance_breaks ab ON ab.attendance_id = ar.attendance_id
        {where_clause}
        GROUP BY ar.attendance_id, u.full_name
        ORDER BY ar.clock_in DESC
        LIMIT %s
    """
    params.append(limit)

    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(query, params)
            columns = [column.name for column in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]


def list_breaks(attendance_id):
    """Return all breaks belonging to one shift."""
    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT break_id, attendance_id, break_start, break_end,
                       break_notes, created_at
                FROM attendance_breaks
                WHERE attendance_id = %s
                ORDER BY break_start
                """,
                (attendance_id,),
            )
            columns = [column.name for column in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]


def add_attendance_correction(
    *,
    attendance_id,
    corrected_by,
    field_name,
    old_value,
    new_value,
    reason,
    break_id=None,
):
    """Append an audit record for a correction.

    This records the correction only; the core service must first validate
    admin authority, validate the requested change, update the target
    attendance/break row, and insert this audit record in the SAME transaction.
    Use apply_attendance_correction() below for an atomic update + audit.
    """
    raise NotImplementedError(
        "Use apply_attendance_correction() so the data change and audit record "
        "are committed together."
    )


def apply_attendance_correction(
    *,
    attendance_id,
    corrected_by,
    field_name,
    new_value,
    reason,
    break_id=None,
):
    """Apply an attendance correction and append its audit entry atomically.

    The caller must enforce that corrected_by is an authorised admin.
    field_name is one of: clock_in, clock_out, status, break_start, break_end.
    new_value must be a datetime for timestamp fields or an allowed status.
    """
    reason = (reason or "").strip()
    allowed_attendance_fields = {"clock_in", "clock_out", "status"}
    allowed_break_fields = {"break_start", "break_end"}

    if not reason:
        raise ValueError("A correction reason is required.")
    if field_name not in allowed_attendance_fields | allowed_break_fields:
        raise ValueError("Unsupported attendance correction field.")
    if field_name in allowed_break_fields and break_id is None:
        raise ValueError("A break_id is required for break corrections.")
    if field_name in allowed_attendance_fields and break_id is not None:
        raise ValueError("Do not provide break_id for a shift correction.")
    if field_name == "status" and new_value not in {"open", "completed", "needs_review"}:
        raise ValueError("Invalid attendance status.")

    with connect_db() as conn:
        with conn.cursor() as cursor:
            if field_name in allowed_attendance_fields:
                cursor.execute(
                    "SELECT clock_in, clock_out, status FROM attendance_records "
                    "WHERE attendance_id = %s FOR UPDATE",
                    (attendance_id,),
                )
                old_row = cursor.fetchone()
                if old_row is None:
                    raise ValueError("Attendance record was not found.")
                old_value = old_row[{"clock_in": 0, "clock_out": 1, "status": 2}[field_name]]

                if field_name == "clock_in":
                    cursor.execute(
                        "UPDATE attendance_records SET clock_in = %s, updated_at = CURRENT_TIMESTAMP "
                        "WHERE attendance_id = %s",
                        (new_value, attendance_id),
                    )
                elif field_name == "clock_out":
                    cursor.execute(
                        "UPDATE attendance_records SET clock_out = %s, updated_at = CURRENT_TIMESTAMP "
                        "WHERE attendance_id = %s",
                        (new_value, attendance_id),
                    )
                else:
                    cursor.execute(
                        "UPDATE attendance_records SET status = %s, updated_at = CURRENT_TIMESTAMP "
                        "WHERE attendance_id = %s",
                        (new_value, attendance_id),
                    )
            else:
                cursor.execute(
                    "SELECT break_start, break_end FROM attendance_breaks "
                    "WHERE break_id = %s AND attendance_id = %s FOR UPDATE",
                    (break_id, attendance_id),
                )
                old_row = cursor.fetchone()
                if old_row is None:
                    raise ValueError("Break record was not found for this shift.")
                old_value = old_row[0 if field_name == "break_start" else 1]
                cursor.execute(
                    f"UPDATE attendance_breaks SET {field_name} = %s WHERE break_id = %s",
                    (new_value, break_id),
                )

            cursor.execute(
                """
                INSERT INTO attendance_corrections
                    (attendance_id, break_id, corrected_by, field_name,
                     old_value, new_value, reason)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                RETURNING correction_id, corrected_at
                """,
                (
                    attendance_id,
                    break_id,
                    corrected_by,
                    field_name,
                    str(old_value) if old_value is not None else None,
                    str(new_value) if new_value is not None else None,
                    reason,
                ),
            )
            correction_id, corrected_at = cursor.fetchone()

    return {
        "correction_id": correction_id,
        "attendance_id": attendance_id,
        "break_id": break_id,
        "field_name": field_name,
        "old_value": old_value,
        "new_value": new_value,
        "corrected_at": corrected_at,
    }
