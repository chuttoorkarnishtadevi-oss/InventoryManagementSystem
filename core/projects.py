"""Shared project business services for Tkinter and Flask."""

from repositories import project_repository
from repositories import authorization_repository


def _require_admin(admin_user_id):
    if not authorization_repository.is_active_admin(admin_user_id):
        raise PermissionError("Only an active admin can manage projects.")


def create_project(admin_user_id, *, project_name, description=None, department=None):
    _require_admin(admin_user_id)
    return project_repository.create_project(
        project_name=project_name,
        description=description,
        department=department,
        created_by=admin_user_id,
    )


def get_project(project_id):
    return project_repository.get_project(project_id)


def list_projects(*, department=None, status="active", search=None, limit=500):
    return project_repository.list_projects(
        department=department,
        status=status,
        search=search,
        limit=limit,
    )


def update_project(
    admin_user_id,
    project_id,
    *,
    project_name,
    description=None,
    department=None,
    status="active",
):
    _require_admin(admin_user_id)
    return project_repository.update_project(
        project_id,
        project_name=project_name,
        description=description,
        department=department,
        status=status,
    )
