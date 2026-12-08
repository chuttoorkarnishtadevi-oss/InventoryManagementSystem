"""Shared employee material-usage business services."""

from repositories import authorization_repository
from repositories import inventory_repository
from repositories import project_repository
from core import permissions


def record_usage(
    user_id,
    *,
    item_id,
    quantity,
    project_id=None,
    usage_notes=None,
):
    """Validate employee access/project, then atomically deduct and log stock.

    user_id must come from the authenticated session, never from form input.
    """
    if not authorization_repository.is_active_employee(user_id):
        raise PermissionError("An active employee account is required.")

    # Enforce both department and individual material permissions.
    permissions.require_item_usage(user_id, item_id)

    if project_id is not None:
        project = project_repository.get_project(project_id)
        if project is None:
            raise ValueError("The selected project does not exist.")
        if project["status"] != "active":
            raise ValueError("Material cannot be recorded against an inactive project.")

        item = inventory_repository.get_inventory_item(item_id)
        if item is None:
            raise ValueError("The selected inventory item does not exist.")

        item_department = item.get("department")
        project_department = project.get("department")
        if (
            project_department
            and item_department
            and project_department != item_department
        ):
            raise ValueError(
                "The selected material does not belong to the project's department."
            )

    return inventory_repository.record_material_usage(
        user_id=user_id,
        item_id=item_id,
        quantity=quantity,
        project_id=project_id,
        usage_notes=usage_notes,
    )


def get_my_usage_history(user_id, *, start_date=None, end_date=None, limit=100):
    """Return usage records only for the authenticated employee."""
    if not authorization_repository.is_active_employee(user_id):
        raise PermissionError("An active employee account is required.")
    return inventory_repository.list_material_usage(
        user_id=user_id,
        start_date=start_date,
        end_date=end_date,
        limit=limit,
    )


def get_admin_usage_history(
    admin_user_id, *, user_id=None, item_id=None,
    start_date=None, end_date=None, limit=500
):
    """Return usage records for an authorised admin report."""
    if not authorization_repository.is_active_admin(admin_user_id):
        raise PermissionError("Only an active admin can view all employee usage.")
    return inventory_repository.list_material_usage(
        user_id=user_id,
        item_id=item_id,
        start_date=start_date,
        end_date=end_date,
        limit=limit,
    )
