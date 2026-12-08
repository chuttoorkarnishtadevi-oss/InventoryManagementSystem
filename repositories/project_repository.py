"""Database repository for Craft Stock projects/products."""

from database import connect_db


VALID_DEPARTMENTS = {"crochet", "jewellery", "general"}
VALID_STATUSES = {"active", "completed", "on_hold", "cancelled"}


def create_project(*, project_name, description=None, department=None, created_by=None):
    name = (project_name or "").strip()
    if not name:
        raise ValueError("Project name is required.")
    if len(name) > 150:
        raise ValueError("Project name must be 150 characters or fewer.")

    department = (department or "").strip().lower() or None
    if department is not None and department not in VALID_DEPARTMENTS:
        raise ValueError("Invalid project department.")

    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO projects (project_name, description, department, created_by)
                VALUES (%s, %s, %s, %s)
                RETURNING project_id, project_name, description, department,
                          status, created_by, created_at
                """,
                (name, (description or "").strip() or None, department, created_by),
            )
            row = cursor.fetchone()
            columns = [c.name for c in cursor.description]
            return dict(zip(columns, row))


def get_project(project_id):
    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT project_id, project_name, description, department,
                       status, created_by, created_at
                FROM projects
                WHERE project_id = %s
                """,
                (project_id,),
            )
            row = cursor.fetchone()
            if row is None:
                return None
            columns = [c.name for c in cursor.description]
            return dict(zip(columns, row))


def list_projects(*, department=None, status=None, search=None, limit=500):
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        raise ValueError("limit must be an integer.")
    if not 1 <= limit <= 5000:
        raise ValueError("limit must be between 1 and 5000.")

    conditions = []
    params = []
    if department:
        department = department.strip().lower()
        if department not in VALID_DEPARTMENTS:
            raise ValueError("Invalid project department.")
        conditions.append("department = %s")
        params.append(department)
    if status:
        status = status.strip().lower()
        if status not in VALID_STATUSES:
            raise ValueError("Invalid project status.")
        conditions.append("status = %s")
        params.append(status)
    if search and search.strip():
        conditions.append("(project_name ILIKE %s OR description ILIKE %s)")
        term = f"%{search.strip()}%"
        params.extend([term, term])

    where_clause = ("WHERE " + " AND ".join(conditions)) if conditions else ""
    params.append(limit)
    query = f"""
        SELECT project_id, project_name, description, department,
               status, created_by, created_at
        FROM projects
        {where_clause}
        ORDER BY created_at DESC, project_id DESC
        LIMIT %s
    """

    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(query, params)
            columns = [c.name for c in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]


def update_project(project_id, *, project_name, description=None,
                   department=None, status="active"):
    name = (project_name or "").strip()
    department = (department or "").strip().lower() or None
    status = (status or "").strip().lower()

    if not name:
        raise ValueError("Project name is required.")
    if len(name) > 150:
        raise ValueError("Project name must be 150 characters or fewer.")
    if department is not None and department not in VALID_DEPARTMENTS:
        raise ValueError("Invalid project department.")
    if status not in VALID_STATUSES:
        raise ValueError("Invalid project status.")

    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                UPDATE projects
                SET project_name = %s,
                    description = %s,
                    department = %s,
                    status = %s
                WHERE project_id = %s
                RETURNING project_id, project_name, description, department,
                          status, created_by, created_at
                """,
                (
                    name,
                    (description or "").strip() or None,
                    department,
                    status,
                    project_id,
                ),
            )
            row = cursor.fetchone()
            if row is None:
                raise ValueError("Project was not found.")
            columns = [c.name for c in cursor.description]
            return dict(zip(columns, row))
