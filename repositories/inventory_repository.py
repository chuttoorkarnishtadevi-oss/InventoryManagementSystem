"""Inventory persistence operations used by employee material-usage services.

This module is UI-independent and Flask-independent. Permission checks belong
in core/permissions.py and must happen before record_material_usage() is called.

Important:
- The item row is locked during usage recording.
- Stock deduction, stock_transactions insertion and material_usage insertion
  occur in one PostgreSQL transaction.
- The unit and unit cost are read from the database, never trusted from a form.
"""

from database import connect_db


def get_inventory_item(item_id):
    """Return one inventory item and its assigned department, or None."""
    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    ii.item_id,
                    ii.category,
                    ii.item_name,
                    ii.quantity,
                    ii.unit,
                    ii.unit_cost,
                    iid.department
                FROM inventory_items AS ii
                LEFT JOIN inventory_item_departments AS iid
                    ON iid.item_id = ii.item_id
                WHERE ii.item_id = %s
                """,
                (item_id,),
            )
            row = cursor.fetchone()
            if row is None:
                return None
            columns = [column.name for column in cursor.description]
            return dict(zip(columns, row))


def list_inventory_items(*, department=None, category=None, search=None,
                         include_zero_stock=True, limit=1000):
    """List inventory items for admin/service use.

    This function does not apply employee permissions. The core service must
    filter/authorize employee access before returning results to a portal.
    """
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
        if department not in {"crochet", "jewellery", "general"}:
            raise ValueError("Invalid department.")
        conditions.append("iid.department = %s")
        params.append(department)

    if category:
        conditions.append("ii.category = %s")
        params.append(category.strip().lower())

    if search and search.strip():
        term = f"%{search.strip()}%"
        conditions.append(
            "(ii.item_name ILIKE %s OR ii.category ILIKE %s)"
        )
        params.extend([term, term])

    if not include_zero_stock:
        conditions.append("ii.quantity > 0")

    where_clause = ("WHERE " + " AND ".join(conditions)) if conditions else ""
    query = f"""
        SELECT
            ii.item_id,
            ii.category,
            ii.item_name,
            ii.quantity,
            ii.unit,
            ii.unit_cost,
            iid.department
        FROM inventory_items AS ii
        LEFT JOIN inventory_item_departments AS iid
            ON iid.item_id = ii.item_id
        {where_clause}
        ORDER BY LOWER(ii.category), LOWER(ii.item_name), ii.item_id
        LIMIT %s
    """
    params.append(limit)

    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(query, params)
            columns = [column.name for column in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]


def record_material_usage(*, user_id, item_id, quantity, project_id=None,
                          usage_notes=None):
    """Deduct stock and record usage + stock movement atomically.

    The caller must already have authenticated user_id and checked the
    employee's active status, department permission, item-level permission,
    and (if supplied) project access.

    quantity is expressed in the inventory item's current unit. The unit and
    unit_cost are fetched from the locked inventory row, not accepted from
    the browser/client.

    Returns a dictionary containing the usage, stock transaction and updated
    stock information. Raises ValueError for invalid input or insufficient
    stock. Database errors are allowed to propagate to the service layer.
    """
    from decimal import Decimal, InvalidOperation

    try:
        amount = Decimal(str(quantity))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError("Enter a valid usage quantity.")

    if not amount.is_finite() or amount <= 0:
        raise ValueError("Usage quantity must be a finite number greater than zero.")

    notes = (usage_notes or "").strip() or None

    with connect_db() as conn:
        with conn.cursor() as cursor:
            # Lock the inventory row so concurrent requests cannot spend the
            # same available stock at the same time.
            cursor.execute(
                """
                SELECT item_id, item_name, quantity, unit, unit_cost
                FROM inventory_items
                WHERE item_id = %s
                FOR UPDATE
                """,
                (item_id,),
            )
            item = cursor.fetchone()
            if item is None:
                raise ValueError("The selected inventory item does not exist.")

            db_item_id, item_name, current_quantity, unit, unit_cost = item
            current_quantity = Decimal(str(current_quantity))
            amount = amount.quantize(Decimal("0.01"))

            if amount <= 0:
                raise ValueError("Usage quantity must be greater than zero.")
            if current_quantity < amount:
                raise ValueError(
                    f"Insufficient stock for {item_name}. "
                    f"Available: {current_quantity} {unit}."
                )

            new_quantity = current_quantity - amount

            cursor.execute(
                """
                UPDATE inventory_items
                SET quantity = %s,
                    updated_at = CURRENT_TIMESTAMP
                WHERE item_id = %s
                  AND quantity >= %s
                RETURNING quantity
                """,
                (new_quantity, db_item_id, amount),
            )
            updated_row = cursor.fetchone()
            if updated_row is None:
                # Defensive check in addition to the row lock.
                raise ValueError("Stock changed during the request. Please retry.")

            cursor.execute(
                """
                INSERT INTO stock_transactions
                    (item_id, user_id, movement_type, quantity, unit_cost, notes)
                VALUES (%s, %s, 'stock_out', %s, %s, %s)
                RETURNING transaction_id, transaction_date
                """,
                (
                    db_item_id,
                    user_id,
                    amount,
                    unit_cost,
                    f"Employee material usage: {notes}" if notes else
                    "Employee material usage.",
                ),
            )
            transaction_id, transaction_date = cursor.fetchone()

            cursor.execute(
                """
                INSERT INTO material_usage
                    (user_id, item_id, project_id, quantity, unit,
                     usage_notes, stock_transaction_id, used_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP)
                RETURNING usage_id, used_at
                """,
                (
                    user_id,
                    db_item_id,
                    project_id,
                    amount,
                    unit,
                    notes,
                    transaction_id,
                ),
            )
            usage_id, used_at = cursor.fetchone()

    return {
        "usage_id": usage_id,
        "user_id": user_id,
        "item_id": db_item_id,
        "item_name": item_name,
        "quantity_used": amount,
        "unit": unit,
        "remaining_quantity": new_quantity,
        "unit_cost": unit_cost,
        "project_id": project_id,
        "usage_notes": notes,
        "stock_transaction_id": transaction_id,
        "transaction_date": transaction_date,
        "used_at": used_at,
    }


def list_material_usage(*, user_id=None, item_id=None, start_date=None,
                        end_date=None, limit=500):
    """List material usage records for employee history/admin reports."""
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        raise ValueError("limit must be an integer.")
    if not 1 <= limit <= 5000:
        raise ValueError("limit must be between 1 and 5000.")

    conditions = []
    params = []

    if user_id is not None:
        conditions.append("mu.user_id = %s")
        params.append(user_id)
    if item_id is not None:
        conditions.append("mu.item_id = %s")
        params.append(item_id)
    if start_date is not None:
        conditions.append("(mu.used_at AT TIME ZONE 'Indian/Mauritius')::date >= %s")
        params.append(start_date)
    if end_date is not None:
        conditions.append("(mu.used_at AT TIME ZONE 'Indian/Mauritius')::date <= %s")
        params.append(end_date)

    where_clause = ("WHERE " + " AND ".join(conditions)) if conditions else ""
    query = f"""
        SELECT
            mu.usage_id,
            mu.user_id,
            u.full_name,
            mu.item_id,
            ii.item_name,
            ii.category,
            mu.quantity,
            mu.unit,
            mu.project_id,
            p.project_name,
            mu.usage_notes,
            mu.stock_transaction_id,
            mu.used_at
        FROM material_usage AS mu
        JOIN users AS u ON u.user_id = mu.user_id
        JOIN inventory_items AS ii ON ii.item_id = mu.item_id
        LEFT JOIN projects AS p ON p.project_id = mu.project_id
        {where_clause}
        ORDER BY mu.used_at DESC
        LIMIT %s
    """
    params.append(limit)

    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(query, params)
            columns = [column.name for column in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]
