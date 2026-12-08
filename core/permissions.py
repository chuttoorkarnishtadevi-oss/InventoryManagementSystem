"""Shared employee material permission policy.

Employee access:
1. The account must be an active employee with an active employee profile.
2. The inventory item must have an explicit department assignment.
3. The employee must have department-level can_view=True.
4. An item-level deny overrides department access.
5. An item-level allow can customise item permissions but cannot bypass
   department-level view access.
6. Item-level allow can enable usage for selected items when department
   access is view-only.

Administrative permission changes:
Every grant, deny, assignment, or removal requires admin_user_id and checks
that the account is an active admin in the shared core layer. Do not rely
only on Tkinter or Flask route checks.
"""

from repositories import permissions_repository
from repositories import inventory_repository
from repositories import authorization_repository


def _require_active_employee(user_id):
    context = permissions_repository.get_employee_access_context(user_id)
    if context is None:
        return None
    if context["role"] != "employee":
        return None
    if not context["account_is_active"]:
        return None
    if context["employment_status"] != "active":
        return None
    return context


def _require_active_admin(admin_user_id):
    """Raise PermissionError unless the supplied account is an active admin."""
    if admin_user_id is None:
        raise PermissionError("An authenticated admin account is required.")

    if not authorization_repository.is_active_admin(admin_user_id):
        raise PermissionError("Only an active admin can change permissions.")


def get_item_access(user_id, item_id):
    """Return effective access for one employee/item pair."""
    context = _require_active_employee(user_id)
    if context is None:
        return {
            "can_view": False,
            "can_record_usage": False,
            "reason": "Employee account is inactive or not authorised.",
        }

    department = permissions_repository.get_item_department(item_id)
    if department is None:
        return {
            "can_view": False,
            "can_record_usage": False,
            "reason": "Inventory item has no department assignment.",
        }

    department_grant = context["department_permissions"].get(department)
    if not department_grant or not department_grant["can_view"]:
        return {
            "can_view": False,
            "can_record_usage": False,
            "reason": "No view permission for this department.",
        }

    item_grant = permissions_repository.get_item_permission(user_id, item_id)
    if item_grant and item_grant["access_decision"] == "deny":
        return {
            "can_view": False,
            "can_record_usage": False,
            "reason": "This material is explicitly restricted.",
        }

    if item_grant and item_grant["access_decision"] == "allow":
        can_view = bool(item_grant["can_view"])
        can_use = can_view and bool(item_grant["can_record_usage"])
    else:
        can_view = True
        can_use = bool(department_grant["can_record_usage"])

    return {
        "can_view": can_view,
        "can_record_usage": can_use,
        "department": department,
        "reason": None if can_view else "This material is not permitted.",
    }


def can_view_item(user_id, item_id):
    return get_item_access(user_id, item_id)["can_view"]


def can_record_usage(user_id, item_id):
    return get_item_access(user_id, item_id)["can_record_usage"]


def require_item_view(user_id, item_id):
    """Raise PermissionError unless the employee can view the item."""
    access = get_item_access(user_id, item_id)
    if not access["can_view"]:
        raise PermissionError(access["reason"] or "Material access denied.")
    return access


def require_item_usage(user_id, item_id):
    """Raise PermissionError unless the employee can record usage."""
    access = get_item_access(user_id, item_id)
    if not access["can_record_usage"]:
        raise PermissionError(
            access["reason"] or "Material usage is not allowed."
        )
    return access


def list_accessible_inventory(
    user_id,
    *,
    category=None,
    search=None,
    include_zero_stock=False,
    limit=1000,
):
    """Return only inventory items the employee is permitted to view."""
    context = _require_active_employee(user_id)
    if context is None:
        raise PermissionError("Employee account is inactive or not authorised.")

    items = inventory_repository.list_inventory_items(
        category=category,
        search=search,
        include_zero_stock=include_zero_stock,
        limit=limit,
    )

    accessible = []
    for item in items:
        access = get_item_access(user_id, item["item_id"])
        if access["can_view"]:
            item["can_record_usage"] = access["can_record_usage"]
            accessible.append(item)
    return accessible


def grant_department_access(
    *,
    admin_user_id,
    user_id,
    department,
    can_view=True,
    can_record_usage=True,
):
    """Grant/update department access; active admin authority is mandatory."""
    _require_active_admin(admin_user_id)
    return permissions_repository.set_department_permission(
        user_id=user_id,
        department=department,
        can_view=can_view,
        can_record_usage=can_record_usage,
        granted_by=admin_user_id,
    )


def grant_item_access(
    *,
    admin_user_id,
    user_id,
    item_id,
    can_view=True,
    can_record_usage=True,
):
    """Create an item-level allow override; active admin authority is mandatory."""
    _require_active_admin(admin_user_id)
    return permissions_repository.set_item_permission(
        user_id=user_id,
        item_id=item_id,
        access_decision="allow",
        can_view=can_view,
        can_record_usage=can_record_usage,
        granted_by=admin_user_id,
    )


def deny_item_access(*, admin_user_id, user_id, item_id):
    """Create an item-level deny override; active admin authority is mandatory."""
    _require_active_admin(admin_user_id)
    return permissions_repository.set_item_permission(
        user_id=user_id,
        item_id=item_id,
        access_decision="deny",
        granted_by=admin_user_id,
    )


def assign_item_department(*, admin_user_id, item_id, department):
    """Assign an inventory item to Crochet/Jewellery/General."""
    _require_active_admin(admin_user_id)
    return permissions_repository.set_item_department(
        item_id=item_id,
        department=department,
        assigned_by=admin_user_id,
    )


def remove_department_access(*, admin_user_id, user_id, department):
    """Remove department access; active admin authority is mandatory."""
    _require_active_admin(admin_user_id)
    return permissions_repository.remove_department_permission(
        user_id, department
    )


def remove_item_override(*, admin_user_id, user_id, item_id):
    """Remove an item override; active admin authority is mandatory."""
    _require_active_admin(admin_user_id)
    return permissions_repository.remove_item_permission(user_id, item_id)
