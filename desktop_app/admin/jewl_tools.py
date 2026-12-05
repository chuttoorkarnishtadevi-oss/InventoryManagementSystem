import tkinter as tk
from tkinter import ttk, messagebox
from decimal import Decimal, InvalidOperation

from database import connect_db


class JewelleryToolsPage:
    """Jewellery tools inventory page backed by Neon PostgreSQL."""

    DEFAULT_TYPES = ("Pliers", "Wire Cutter", "Jewellery Scissors", "Beading Needle", "Measuring Tool")

    def __init__(self, parent, colors):
        self.parent = parent
        self.colors = colors
        self.items = []
        self.expanded_types = set()
        self.create_interface()
        self.load_items()

    def colour(self, key, fallback):
        return self.colors.get(key, fallback)

    def money(self, value):
        return f"Rs {float(value):,.2f}"

    def create_interface(self):
        bg = self.colour("background", "#F8F5F5")
        white = self.colour("white", "#FFFFFF")
        self.main = tk.Frame(self.parent, bg=bg)
        self.main.pack(fill="both", expand=True)

        heading = tk.Frame(self.main, bg=bg)
        heading.pack(fill="x", pady=(0, 18))
        tk.Label(
            heading, text="Jewellery Tools Inventory", font=("Segoe UI", 22, "bold"),
            bg=bg, fg=self.colour("text", "#30292B")
        ).pack(anchor="w")
        tk.Label(
            heading, text="Manage jewellery tool types, conditions and stock quantities.",
            font=("Segoe UI", 10), bg=bg,
            fg=self.colour("muted", "#93898B")
        ).pack(anchor="w", pady=(5, 0))

        self.summary_frame = tk.Frame(self.main, bg=bg)
        self.summary_frame.pack(fill="x", pady=(0, 18))

        toolbar = tk.Frame(self.main, bg=bg)
        toolbar.pack(fill="x", pady=(0, 15))
        self.search_var = tk.StringVar()
        self.search = ttk.Entry(
            toolbar, textvariable=self.search_var, font=("Segoe UI", 10)
        )
        self.search.pack(side="left", fill="x", expand=True, ipady=8)
        self.search.insert(0, "Search jewellery tools...")
        self.search.bind("<FocusIn>", self.clear_placeholder)
        self.search.bind("<KeyRelease>", lambda event: self.refresh_list())

        tk.Button(
            toolbar, text="+ Add Jewellery Tool", command=self.open_add_dialog,
            font=("Segoe UI", 10, "bold"),
            bg=self.colour("burgundy", "#702D40"), fg="#FFFFFF",
            activebackground=self.colour("burgundy_dark", "#542130"),
            activeforeground="#FFFFFF", relief="flat", cursor="hand2",
            padx=20, pady=10
        ).pack(side="right", padx=(12, 0))

        self.list_container = tk.Frame(
            self.main, bg=white,
            highlightbackground=self.colour("border", "#EAE1E3"),
            highlightthickness=1
        )
        self.list_container.pack(fill="both", expand=True)

        titlebar = tk.Frame(self.list_container, bg=white)
        titlebar.pack(fill="x", padx=20, pady=16)
        tk.Label(
            titlebar, text="Jewellery Tool Types", font=("Segoe UI", 13, "bold"),
            bg=white, fg=self.colour("text", "#30292B")
        ).pack(side="left")
        self.type_count = tk.Label(
            titlebar, text="0 types", font=("Segoe UI", 9),
            bg=white, fg=self.colour("muted", "#93898B")
        )
        self.type_count.pack(side="right")

        self.canvas = tk.Canvas(self.list_container, bg=white, highlightthickness=0)
        scrollbar = ttk.Scrollbar(
            self.list_container, orient="vertical", command=self.canvas.yview
        )
        self.canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scroll_frame = tk.Frame(self.canvas, bg=white)
        self.canvas_window = self.canvas.create_window(
            (0, 0), window=self.scroll_frame, anchor="nw"
        )
        self.scroll_frame.bind("<Configure>", self.update_scroll_region)
        self.canvas.bind("<Configure>", self.resize_scroll_frame)

    # ---------------- DATABASE ----------------

    def load_items(self):
        try:
            with connect_db() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT ii.item_id, td.tool_type, td.condition,
                               ii.quantity, ii.unit, ii.unit_cost
                        FROM inventory_items AS ii
                        INNER JOIN jewellery_tool_details AS td
                            ON td.item_id = ii.item_id
                        WHERE ii.category = 'tool'
                        ORDER BY LOWER(td.tool_type),
                                 LOWER(COALESCE(td.condition, ''))
                    """)
                    rows = cursor.fetchall()

            self.items = [{
                "item_id": row[0],
                "tool_type": row[1] or "Other",
                "condition": row[2] or "Not specified",
                "quantity": float(row[3] or 0),
                "unit": row[4] or "pieces",
                "unit_cost": float(row[5] or 0)
            } for row in rows]
            self.refresh_list()
        except Exception as error:
            messagebox.showerror(
                "Database Error", f"Could not load jewellery tools:\n\n{error}",
                parent=self.main.winfo_toplevel()
            )

    def get_tool_types(self):
        values = set(self.DEFAULT_TYPES)
        with connect_db() as conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    SELECT DISTINCT tool_type
                    FROM jewellery_tool_details
                    WHERE tool_type IS NOT NULL
                """)
                values.update(row[0] for row in cursor.fetchall() if row[0])
        return sorted(values, key=str.casefold)

    # ---------------- ADD / EDIT ----------------

    def open_add_dialog(self):
        self.open_form()

    def open_edit_dialog(self, item):
        self.open_form(item)

    def open_form(self, item=None):
        editing = item is not None
        dialog = tk.Toplevel(self.main)
        dialog.title("Edit Jewellery Tool" if editing else "Add Jewellery Tool")
        dialog.geometry("570x650")
        dialog.minsize(520, 560)
        white = self.colour("white", "#FFFFFF")
        burgundy = self.colour("burgundy", "#702D40")
        dialog.configure(bg=white)
        dialog.transient(self.main.winfo_toplevel())
        dialog.grab_set()

        tk.Label(
            dialog, text="Edit Jewellery Tool" if editing else "Add Jewellery Tool",
            font=("Segoe UI", 19, "bold"), bg=white, fg=burgundy
        ).pack(anchor="w", padx=28, pady=(22, 4))
        tk.Label(
            dialog, text="Choose a jewellery tool type and enter its condition and stock.",
            font=("Segoe UI", 9), bg=white,
            fg=self.colour("muted", "#93898B")
        ).pack(anchor="w", padx=28, pady=(0, 14))

        body = tk.Frame(dialog, bg=white)
        body.pack(fill="both", expand=True, padx=28)
        canvas = tk.Canvas(body, bg=white, highlightthickness=0)
        scroll = ttk.Scrollbar(body, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        form = tk.Frame(canvas, bg=white)
        window = canvas.create_window((0, 0), window=form, anchor="nw")
        form.bind(
            "<Configure>",
            lambda event: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        canvas.bind(
            "<Configure>",
            lambda event: canvas.itemconfigure(window, width=event.width)
        )

        def add_label(text, first=False):
            tk.Label(
                form, text=text, font=("Segoe UI", 9, "bold"),
                bg=white, fg=self.colour("text", "#30292B")
            ).pack(anchor="w", pady=(0 if first else 13, 5))

        def add_entry(value=""):
            widget = ttk.Entry(form, font=("Segoe UI", 10))
            widget.pack(fill="x", ipady=6)
            if value not in (None, ""):
                widget.insert(0, str(value))
            return widget

        add_label("Tool Type", first=True)
        type_var = tk.StringVar(
            value=item["tool_type"] if editing else self.DEFAULT_TYPES[0]
        )
        type_combo = ttk.Combobox(
            form, textvariable=type_var, state="readonly",
            values=self.get_tool_types(), font=("Segoe UI", 10)
        )
        type_combo.pack(fill="x", ipady=5)

        new_type_row = tk.Frame(form, bg=white)
        new_type_row.pack(fill="x", pady=(5, 0))
        new_type_var = tk.StringVar()
        ttk.Entry(
            new_type_row, textvariable=new_type_var, font=("Segoe UI", 10)
        ).pack(side="left", fill="x", expand=True, ipady=5)

        def add_new_type():
            name = new_type_var.get().strip()
            if not name:
                messagebox.showwarning(
                    "Missing Type", "Enter a name for the new tool type.",
                    parent=dialog
                )
                return
            current = list(type_combo["values"])
            match = next(
                (value for value in current if value.casefold() == name.casefold()),
                None
            )
            if match:
                type_var.set(match)
            else:
                type_combo.configure(values=current + [name])
                type_var.set(name)
            new_type_var.set("")

        tk.Button(
            new_type_row, text="+ Add New Type", command=add_new_type,
            font=("Segoe UI", 8, "bold"),
            bg=self.colour("pink_light", "#F9F0F2"), fg=burgundy,
            relief="flat", cursor="hand2", padx=10, pady=7
        ).pack(side="right", padx=(8, 0))

        add_label("Condition")
        condition_var = tk.StringVar(
            value=item["condition"] if editing else "New"
        )
        condition_combo = ttk.Combobox(
            form, textvariable=condition_var,
            values=("New", "Good", "Fair", "Damaged"),
            font=("Segoe UI", 10)
        )
        condition_combo.pack(fill="x", ipady=5)

        add_label("Quantity")
        quantity_entry = add_entry(item["quantity"] if editing else "")
        add_label("Unit")
        unit_var = tk.StringVar(value=item["unit"] if editing else "pieces")
        unit_combo = ttk.Combobox(
            form, textvariable=unit_var,
            values=("pieces", "sets", "packs", "pairs"),
            font=("Segoe UI", 10)
        )
        unit_combo.pack(fill="x", ipady=5)
        add_label("Unit Cost (Rs per unit)")
        cost_entry = add_entry(item["unit_cost"] if editing else "")

        def save_tool():
            tool_type = type_var.get().strip()
            condition = condition_var.get().strip() or "Not specified"
            unit = unit_var.get().strip() or "pieces"

            if not tool_type:
                messagebox.showwarning(
                    "Missing Information", "Please select a tool type.",
                    parent=dialog
                )
                return
            try:
                quantity = Decimal(quantity_entry.get().strip())
                unit_cost = Decimal(cost_entry.get().strip())
                if quantity < 0 or unit_cost < 0:
                    raise InvalidOperation
            except (InvalidOperation, ValueError):
                messagebox.showerror(
                    "Invalid Values",
                    "Quantity and unit cost must be valid non-negative numbers.",
                    parent=dialog
                )
                return

            try:
                with connect_db() as conn:
                    with conn.cursor() as cursor:
                        cursor.execute("""
                            SELECT ii.item_id
                            FROM inventory_items AS ii
                            INNER JOIN jewellery_tool_details AS td
                                ON td.item_id = ii.item_id
                            WHERE ii.category = 'tool'
                              AND LOWER(td.tool_type) = LOWER(%s)
                              AND LOWER(COALESCE(td.condition, '')) = LOWER(%s)
                              AND (%s::integer IS NULL OR ii.item_id <> %s)
                        """, (
                            tool_type, condition,
                            item["item_id"] if editing else None,
                            item["item_id"] if editing else None
                        ))
                        if cursor.fetchone():
                            messagebox.showwarning(
                                "Duplicate Jewellery Tool",
                                "A jewellery tool with this type and condition already exists. "
                                "Edit its quantity instead.",
                                parent=dialog
                            )
                            return

                        if editing:
                            difference = quantity - Decimal(str(item["quantity"]))
                            cursor.execute("""
                                UPDATE inventory_items
                                SET item_name = %s, quantity = %s, unit = %s,
                                    unit_cost = %s,
                                    updated_at = CURRENT_TIMESTAMP
                                WHERE item_id = %s AND category = 'tool'
                            """, (
                                tool_type, quantity, unit, unit_cost,
                                item["item_id"]
                            ))
                            cursor.execute("""
                                UPDATE jewellery_tool_details
                                SET tool_type = %s, condition = %s
                                WHERE item_id = %s
                            """, (tool_type, condition, item["item_id"]))
                            if difference != 0:
                                cursor.execute("""
                                    INSERT INTO stock_transactions
                                        (item_id, user_id, movement_type,
                                         quantity, unit_cost, notes)
                                    VALUES (%s, NULL, 'adjustment', %s, %s, %s)
                                """, (
                                    item["item_id"], abs(difference), unit_cost,
                                    "Jewellery tool stock adjusted by editing item."
                                ))
                        else:
                            cursor.execute("""
                                INSERT INTO inventory_items
                                    (category, item_name, quantity, unit, unit_cost)
                                VALUES ('tool', %s, %s, %s, %s)
                                RETURNING item_id
                            """, (tool_type, quantity, unit, unit_cost))
                            new_id = cursor.fetchone()[0]
                            cursor.execute("""
                                INSERT INTO jewellery_tool_details (item_id, tool_type, condition)
                                VALUES (%s, %s, %s)
                            """, (new_id, tool_type, condition))
                            if quantity > 0:
                                cursor.execute("""
                                    INSERT INTO stock_transactions
                                        (item_id, user_id, movement_type,
                                         quantity, unit_cost, notes)
                                    VALUES (%s, NULL, 'stock_in', %s, %s, %s)
                                """, (
                                    new_id, quantity, unit_cost,
                                    "Initial jewellery tool stock recorded."
                                ))

                dialog.destroy()
                self.load_items()
                messagebox.showinfo(
                    "Success",
                    "Tool updated successfully." if editing
                    else "Tool saved successfully!",
                    parent=self.main.winfo_toplevel()
                )
            except Exception as error:
                messagebox.showerror(
                    "Database Error", f"Could not save jewellery tool:\n\n{error}",
                    parent=dialog
                )

        tk.Button(
            dialog, text="SAVE CHANGES" if editing else "SAVE JEWELLERY TOOL",
            command=save_tool, font=("Segoe UI", 10, "bold"),
            bg=burgundy, fg="#FFFFFF",
            activebackground=self.colour("burgundy_dark", "#542130"),
            activeforeground="#FFFFFF", relief="flat",
            cursor="hand2", pady=11
        ).pack(fill="x", padx=28, pady=14)

    # ---------------- DELETE ----------------

    def delete_item(self, item):
        label = f"{item['tool_type']} ({item['condition']})"
        if not messagebox.askyesno(
            "Delete Jewellery Tool", f"Delete {label}?\n\nThis cannot be undone.",
            parent=self.main.winfo_toplevel()
        ):
            return
        try:
            with connect_db() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        DELETE FROM inventory_items
                        WHERE item_id = %s AND category = 'tool'
                    """, (item["item_id"],))
            self.load_items()
        except Exception as error:
            messagebox.showerror(
                "Cannot Delete Jewellery Tool",
                "The jewellery tool may have stock transaction history and cannot be "
                f"deleted.\n\n{error}",
                parent=self.main.winfo_toplevel()
            )

    # ---------------- DISPLAY ----------------

    def clear_placeholder(self, event):
        if self.search_var.get() == "Search jewellery tools...":
            self.search_var.set("")

    def refresh_list(self):
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()

        query = self.search_var.get().strip().casefold()
        if query == "search tools...":
            query = ""
        filtered = [
            item for item in self.items
            if query in item["tool_type"].casefold()
            or query in item["condition"].casefold()
        ]

        grouped = {}
        for item in filtered:
            grouped.setdefault(item["tool_type"], []).append(item)
        self.type_count.config(text=f"{len(grouped)} types")

        if not grouped:
            tk.Label(
                self.scroll_frame, text="No tools found.",
                font=("Segoe UI", 11),
                bg=self.colour("white", "#FFFFFF"),
                fg=self.colour("muted", "#93898B")
            ).pack(pady=60)

        for tool_type in sorted(grouped, key=str.casefold):
            entries = grouped[tool_type]
            section = tk.Frame(
                self.scroll_frame, bg=self.colour("white", "#FFFFFF")
            )
            section.pack(fill="x", padx=18, pady=6)
            expanded = tool_type in self.expanded_types or bool(query)

            header = tk.Frame(
                section, bg=self.colour("pink_light", "#F9F0F2"),
                cursor="hand2"
            )
            header.pack(fill="x")
            tk.Label(
                header, text=f"{'▼' if expanded else '▶'}   {tool_type}",
                font=("Segoe UI", 11, "bold"),
                bg=self.colour("pink_light", "#F9F0F2"),
                fg=self.colour("burgundy", "#702D40"),
                padx=15, pady=14
            ).pack(side="left")
            tk.Label(
                header, text=f"{len(entries)} variants",
                font=("Segoe UI", 9),
                bg=self.colour("pink_light", "#F9F0F2"),
                fg=self.colour("muted", "#93898B"), padx=15
            ).pack(side="right")
            header.bind(
                "<Button-1>",
                lambda event, name=tool_type: self.toggle_type(name)
            )
            for child in header.winfo_children():
                child.bind(
                    "<Button-1>",
                    lambda event, name=tool_type: self.toggle_type(name)
                )

            if expanded:
                details = tk.Frame(
                    section, bg=self.colour("white", "#FFFFFF")
                )
                details.pack(fill="x", padx=12, pady=8)
                for record in sorted(entries, key=lambda value: value["condition"].casefold()):
                    self.create_item_row(details, record)

        self.create_summary_cards()

    def create_summary_cards(self):
        for widget in self.summary_frame.winfo_children():
            widget.destroy()
        total_types = len({item["tool_type"].casefold() for item in self.items})
        total_quantity = sum(item["quantity"] for item in self.items)
        total_value = sum(
            item["quantity"] * item["unit_cost"] for item in self.items
        )
        cards = [
            ("Jewellery Tool Types", total_types),
            ("Tool Variants", len(self.items)),
            ("Total Quantity", f"{total_quantity:,.2f}"),
            ("Inventory Value", self.money(total_value))
        ]
        for title, value in cards:
            card = tk.Frame(
                self.summary_frame, bg=self.colour("white", "#FFFFFF"),
                highlightbackground=self.colour("border", "#EAE1E3"),
                highlightthickness=1
            )
            card.pack(side="left", fill="both", expand=True, padx=(0, 8))
            tk.Label(
                card, text=title, font=("Segoe UI", 9, "bold"),
                bg=self.colour("white", "#FFFFFF"),
                fg=self.colour("muted", "#93898B")
            ).pack(anchor="w", padx=13, pady=(12, 5))
            tk.Label(
                card, text=str(value), font=("Segoe UI", 16, "bold"),
                bg=self.colour("white", "#FFFFFF"),
                fg=self.colour("burgundy", "#702D40")
            ).pack(anchor="w", padx=13, pady=(0, 12))

    def create_item_row(self, parent, item):
        white = self.colour("white", "#FFFFFF")
        row = tk.Frame(
            parent, bg=white,
            highlightbackground=self.colour("border", "#EAE1E3"),
            highlightthickness=1
        )
        row.pack(fill="x", pady=4)
        info = tk.Frame(row, bg=white)
        info.pack(side="left", fill="x", expand=True, padx=12, pady=9)
        tk.Label(
            info, text=item["condition"],
            font=("Segoe UI", 10, "bold"), bg=white,
            fg=self.colour("text", "#30292B")
        ).pack(anchor="w")
        tk.Label(
            info,
            text=(
                f"{item['quantity']:,.2f} {item['unit']}  •  "
                f"{self.money(item['unit_cost'])} per {item['unit']}"
            ),
            font=("Segoe UI", 8), bg=white,
            fg=self.colour("muted", "#93898B")
        ).pack(anchor="w", pady=(3, 0))
        tk.Label(
            row, text=self.money(item["quantity"] * item["unit_cost"]),
            font=("Segoe UI", 10, "bold"), bg=white,
            fg=self.colour("burgundy", "#702D40")
        ).pack(side="left", padx=10)
        actions = tk.Frame(row, bg=white)
        actions.pack(side="right", padx=8)
        tk.Button(
            actions, text="Edit",
            command=lambda selected=item: self.open_edit_dialog(selected),
            font=("Segoe UI", 8, "bold"),
            bg=self.colour("pink_light", "#F9F0F2"),
            fg=self.colour("burgundy", "#702D40"),
            relief="flat", cursor="hand2", padx=9, pady=5
        ).pack(side="left", padx=3)
        tk.Button(
            actions, text="Delete",
            command=lambda selected=item: self.delete_item(selected),
            font=("Segoe UI", 8, "bold"), bg="#F5E8E8",
            fg="#9B3434", relief="flat", cursor="hand2",
            padx=9, pady=5
        ).pack(side="left", padx=3)

    def toggle_type(self, name):
        if name in self.expanded_types:
            self.expanded_types.remove(name)
        else:
            self.expanded_types.add(name)
        self.refresh_list()

    def update_scroll_region(self, event):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def resize_scroll_frame(self, event):
        self.canvas.itemconfigure(self.canvas_window, width=event.width)
