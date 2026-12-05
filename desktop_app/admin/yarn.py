import tkinter as tk
from tkinter import ttk, messagebox
from decimal import Decimal, InvalidOperation

from database import connect_db


class YarnPage:
    """
    Yarn inventory page.

    Yarn stock is recorded in weight groups:
      - weight_grams: weight of one roll
      - roll_count: number of rolls with that weight

    inventory_items.quantity stores total grams across all roll groups.
    inventory_items.unit_cost stores cost per roll.
    """

    def __init__(self, parent, colors):
        self.parent = parent
        self.colors = colors
        self.yarn_items = []
        self.expanded_types = set()
        self.create_interface()
        self.load_yarn_items()

    # ==========================================================
    # GENERAL HELPERS
    # ==========================================================

    def colour(self, key, fallback):
        return self.colors.get(key, fallback)

    def money(self, value):
        return f"Rs {float(value):,.2f}"

    def create_interface(self):
        background = self.colour("background", "#F7F5F5")

        self.main = tk.Frame(self.parent, bg=background)
        self.main.pack(fill="both", expand=True)

        heading = tk.Frame(self.main, bg=background)
        heading.pack(fill="x", pady=(0, 18))

        tk.Label(
            heading,
            text="Yarn Inventory",
            font=("Segoe UI", 22, "bold"),
            bg=background,
            fg=self.colour("text", "#292526")
        ).pack(anchor="w")

        tk.Label(
            heading,
            text="Manage yarn types, colours, roll quantities and weights.",
            font=("Segoe UI", 10),
            bg=background,
            fg=self.colour("muted", "#898181")
        ).pack(anchor="w", pady=(5, 0))

        self.summary_frame = tk.Frame(self.main, bg=background)
        self.summary_frame.pack(fill="x", pady=(0, 18))

        toolbar = tk.Frame(self.main, bg=background)
        toolbar.pack(fill="x", pady=(0, 15))

        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(
            toolbar,
            textvariable=self.search_var,
            font=("Segoe UI", 10)
        )
        self.search_entry.pack(
            side="left", fill="x", expand=True, ipady=8
        )
        self.search_entry.insert(0, "Search yarn or colour...")
        self.search_entry.bind("<FocusIn>", self.clear_search_placeholder)
        self.search_entry.bind(
            "<KeyRelease>", lambda event: self.refresh_yarn_list()
        )

        self.add_button = tk.Button(
            toolbar,
            text="+ Add Yarn Item",
            command=self.open_add_dialog,
            font=("Segoe UI", 10, "bold"),
            bg=self.colour("burgundy", "#702D40"),
            fg="#FFFFFF",
            activebackground=self.colour("burgundy_dark", "#542130"),
            activeforeground="#FFFFFF",
            relief="flat",
            cursor="hand2",
            padx=20,
            pady=10
        )
        self.add_button.pack(side="right", padx=(12, 0))

        self.list_container = tk.Frame(
            self.main,
            bg=self.colour("white", "#FFFFFF"),
            highlightbackground=self.colour("border", "#E5DEDC"),
            highlightthickness=1
        )
        self.list_container.pack(fill="both", expand=True)

        title_bar = tk.Frame(
            self.list_container,
            bg=self.colour("white", "#FFFFFF")
        )
        title_bar.pack(fill="x", padx=20, pady=16)

        tk.Label(
            title_bar,
            text="Yarn Types",
            font=("Segoe UI", 13, "bold"),
            bg=self.colour("white", "#FFFFFF"),
            fg=self.colour("text", "#292526")
        ).pack(side="left")

        self.type_count = tk.Label(
            title_bar,
            text="0 types",
            font=("Segoe UI", 9),
            bg=self.colour("white", "#FFFFFF"),
            fg=self.colour("muted", "#898181")
        )
        self.type_count.pack(side="right")

        self.canvas = tk.Canvas(
            self.list_container,
            bg=self.colour("white", "#FFFFFF"),
            highlightthickness=0
        )
        self.scrollbar = ttk.Scrollbar(
            self.list_container,
            orient="vertical",
            command=self.canvas.yview
        )
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.scroll_frame = tk.Frame(
            self.canvas,
            bg=self.colour("white", "#FFFFFF")
        )
        self.canvas_window = self.canvas.create_window(
            (0, 0), window=self.scroll_frame, anchor="nw"
        )
        self.scroll_frame.bind("<Configure>", self.update_scroll_region)
        self.canvas.bind("<Configure>", self.resize_scroll_frame)

    def type_key(self, value):
        """Normalise type names for grouping and duplicate detection."""
        return "".join(character for character in value.casefold() if character.isalnum())

    def get_existing_yarn_types(self):
        """Return one display name for each existing yarn type."""
        names = {}
        for entry in self.yarn_items:
            name = entry["yarn_type"].strip()
            key = self.type_key(name)
            if not key:
                continue
            # Prefer the established spelling when legacy duplicates exist.
            if key == "tshirt":
                names[key] = "T-shirt"
            else:
                names.setdefault(key, name)
        return sorted(names.values(), key=str.casefold)

    # ==========================================================
    # DATABASE LOAD
    # ==========================================================

    def load_yarn_items(self):
        try:
            with connect_db() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT
                            ii.item_id,
                            yd.yarn_type,
                            yd.colour_type,
                            yd.colour_1,
                            yd.colour_2,
                            ii.quantity,
                            ii.unit_cost
                        FROM inventory_items AS ii
                        INNER JOIN yarn_details AS yd
                            ON yd.item_id = ii.item_id
                        WHERE ii.category = 'yarn'
                        ORDER BY LOWER(yd.yarn_type)
                    """)
                    rows = cursor.fetchall()

                    items = []
                    for row in rows:
                        cursor.execute("""
                            SELECT weight_grams, roll_count
                            FROM yarn_roll_groups
                            WHERE item_id = %s
                            ORDER BY weight_grams ASC
                        """, (row[0],))
                        groups = [
                            {
                                "weight_grams": float(group[0]),
                                "roll_count": int(group[1])
                            }
                            for group in cursor.fetchall()
                        ]

                        items.append({
                            "item_id": row[0],
                            "yarn_type": row[1],
                            "colour_type": row[2],
                            "colour_1": row[3],
                            "colour_2": row[4],
                            "total_grams": float(row[5]),
                            "unit_cost": float(row[6]),
                            "roll_groups": groups
                        })

            self.yarn_items = items
            self.refresh_yarn_list()
            print(f"Loaded {len(self.yarn_items)} yarn items from Neon.")

        except Exception as error:
            messagebox.showerror(
                "Database Error",
                f"Could not load yarn inventory:\n\n{error}",
                parent=self.main.winfo_toplevel()
            )

    # ==========================================================
    # SUMMARY CARDS
    # ==========================================================

    def create_summary_cards(self):
        for widget in self.summary_frame.winfo_children():
            widget.destroy()

        total_types = len({
            item["yarn_type"].casefold() for item in self.yarn_items
        })
        total_variants = len(self.yarn_items)
        total_rolls = sum(
            group["roll_count"]
            for item in self.yarn_items
            for group in item["roll_groups"]
        )
        total_value = sum(
            sum(group["roll_count"] for group in item["roll_groups"]) * item["unit_cost"]
            for item in self.yarn_items
        )

        cards = [
            ("Yarn Types", total_types),
            ("Colour Variants", total_variants),
            ("Total Rolls", total_rolls),
            ("Inventory Value", self.money(total_value))
        ]

        for title, value in cards:
            card = tk.Frame(
                self.summary_frame,
                bg=self.colour("white", "#FFFFFF"),
                highlightbackground=self.colour("border", "#E5DEDC"),
                highlightthickness=1
            )
            card.pack(side="left", fill="both", expand=True, padx=(0, 8))

            tk.Label(
                card,
                text=title,
                font=("Segoe UI", 9, "bold"),
                bg=self.colour("white", "#FFFFFF"),
                fg=self.colour("muted", "#898181")
            ).pack(anchor="w", padx=13, pady=(12, 5))

            tk.Label(
                card,
                text=str(value),
                font=("Segoe UI", 16, "bold"),
                bg=self.colour("white", "#FFFFFF"),
                fg=self.colour("burgundy", "#702D40")
            ).pack(anchor="w", padx=13, pady=(0, 12))

    # ==========================================================
    # ADD / EDIT FORM
    # ==========================================================

    def open_add_dialog(self):
        self.open_yarn_form()

    def open_edit_dialog(self, item):
        self.open_yarn_form(item)

    def open_yarn_form(self, item=None):
        editing = item is not None

        dialog = tk.Toplevel(self.main)
        dialog.title("Edit Yarn Item" if editing else "Add Yarn Item")
        dialog.geometry("560x760")
        dialog.minsize(520, 620)
        dialog.configure(bg=self.colour("white", "#FFFFFF"))
        dialog.transient(self.main.winfo_toplevel())
        dialog.grab_set()

        white = self.colour("white", "#FFFFFF")
        burgundy = self.colour("burgundy", "#702D40")
        text_colour = self.colour("text", "#292526")
        muted = self.colour("muted", "#898181")

        tk.Label(
            dialog,
            text="Edit Yarn Item" if editing else "Add Yarn Item",
            font=("Segoe UI", 19, "bold"),
            bg=white,
            fg=burgundy
        ).pack(anchor="w", padx=28, pady=(20, 4))

        tk.Label(
            dialog,
            text="Enter yarn details and stock grouped by individual roll weight.",
            font=("Segoe UI", 9),
            bg=white,
            fg=muted
        ).pack(anchor="w", padx=28, pady=(0, 12))

        # Scrollable form body
        body = tk.Frame(dialog, bg=white)
        body.pack(fill="both", expand=True, padx=28)

        form_canvas = tk.Canvas(body, bg=white, highlightthickness=0)
        form_scroll = ttk.Scrollbar(
            body, orient="vertical", command=form_canvas.yview
        )
        form_canvas.configure(yscrollcommand=form_scroll.set)
        form_scroll.pack(side="right", fill="y")
        form_canvas.pack(side="left", fill="both", expand=True)

        form = tk.Frame(form_canvas, bg=white)
        form_window = form_canvas.create_window(
            (0, 0), window=form, anchor="nw"
        )

        form.bind(
            "<Configure>",
            lambda event: form_canvas.configure(
                scrollregion=form_canvas.bbox("all")
            )
        )
        form_canvas.bind(
            "<Configure>",
            lambda event: form_canvas.itemconfigure(
                form_window, width=event.width
            )
        )

        def add_label(text, top=(10, 5)):
            tk.Label(
                form,
                text=text,
                font=("Segoe UI", 9, "bold"),
                bg=white,
                fg=text_colour
            ).pack(anchor="w", pady=top)

        def add_entry():
            entry = ttk.Entry(form, font=("Segoe UI", 10))
            entry.pack(fill="x", ipady=6)
            return entry

        add_label("Yarn Type", (0, 5))

        # Reuse existing yarn types instead of creating spelling variants.
        existing_types = self.get_existing_yarn_types()
        create_new_option = "+ Add New Type"
        matching_existing_type = None
        if editing:
            matching_existing_type = next(
                (
                    existing_type for existing_type in existing_types
                    if self.type_key(existing_type) == self.type_key(item["yarn_type"])
                ),
                None
            )

        type_var = tk.StringVar(
            value=matching_existing_type if editing and matching_existing_type else (
                existing_types[0] if existing_types else create_new_option
            )
        )
        type_combo = ttk.Combobox(
            form,
            textvariable=type_var,
            values=existing_types + [create_new_option],
            state="readonly",
            font=("Segoe UI", 10)
        )
        type_combo.pack(fill="x", ipady=5)

        new_type_entry = ttk.Entry(form, font=("Segoe UI", 10))
        if not existing_types:
            type_var.set(create_new_option)
            new_type_entry.pack(fill="x", ipady=6, pady=(6, 0))
            if editing:
                new_type_entry.insert(0, item["yarn_type"])

        def update_type_fields(event=None):
            if type_var.get() == create_new_option:
                if not new_type_entry.winfo_manager():
                    new_type_entry.pack(fill="x", ipady=6, pady=(6, 0))
            else:
                new_type_entry.pack_forget()

        type_combo.bind("<<ComboboxSelected>>", update_type_fields)

        add_label("Colour Type", (12, 5))
        colour_type = tk.StringVar(
            value=item["colour_type"] if editing else "single"
        )

        radio_frame = tk.Frame(form, bg=white)
        radio_frame.pack(anchor="w")

        colour2_label = None
        colour2_entry = None

        colour1_label = tk.Label(
            form, text="Colour 1", font=("Segoe UI", 9, "bold"),
            bg=white, fg=text_colour
        )
        colour1_label.pack(anchor="w", pady=(10, 5))
        colour1_entry = add_entry()

        colour2_label = tk.Label(
            form, text="Colour 2", font=("Segoe UI", 9, "bold"),
            bg=white, fg=text_colour
        )
        colour2_entry = ttk.Entry(form, font=("Segoe UI", 10))

        def update_colour_fields():
            if colour_type.get() == "mixed":
                if not colour2_label.winfo_manager():
                    colour2_label.pack(anchor="w", pady=(10, 5))
                    colour2_entry.pack(fill="x", ipady=6)
            else:
                colour2_label.pack_forget()
                colour2_entry.pack_forget()

        tk.Radiobutton(
            radio_frame,
            text="Single Colour",
            variable=colour_type,
            value="single",
            bg=white,
            activebackground=white,
            command=update_colour_fields
        ).pack(side="left")

        tk.Radiobutton(
            radio_frame,
            text="Mixed Colours",
            variable=colour_type,
            value="mixed",
            bg=white,
            activebackground=white,
            command=update_colour_fields
        ).pack(side="left", padx=15)

        update_colour_fields()

        # Stock is entered as weight groups, not one generic quantity.
        add_label("Stock by Weight", (18, 4))

        tk.Label(
            form,
            text="Enter the weight of one roll and how many rolls have that weight.",
            font=("Segoe UI", 8),
            bg=white,
            fg=muted
        ).pack(anchor="w", pady=(0, 8))

        groups_container = tk.Frame(form, bg=white)
        groups_container.pack(fill="x")

        group_rows = []

        def add_weight_group(weight="", count=""):
            row = tk.Frame(
                groups_container,
                bg=self.colour("pink_light", "#F9E7ED"),
                padx=8,
                pady=7
            )
            row.pack(fill="x", pady=3)

            tk.Label(
                row, text="Weight (g)", bg=self.colour("pink_light", "#F9E7ED"),
                fg=text_colour, font=("Segoe UI", 8, "bold")
            ).grid(row=0, column=0, sticky="w", padx=(0, 8))

            tk.Label(
                row, text="Number of rolls", bg=self.colour("pink_light", "#F9E7ED"),
                fg=text_colour, font=("Segoe UI", 8, "bold")
            ).grid(row=0, column=1, sticky="w", padx=(0, 8))

            weight_entry = ttk.Entry(row, width=15, font=("Segoe UI", 10))
            weight_entry.grid(row=1, column=0, sticky="ew", padx=(0, 8), ipady=4)
            weight_entry.insert(0, str(weight) if weight != "" else "")

            count_entry = ttk.Entry(row, width=15, font=("Segoe UI", 10))
            count_entry.grid(row=1, column=1, sticky="ew", padx=(0, 8), ipady=4)
            count_entry.insert(0, str(count) if count != "" else "")

            row.columnconfigure(0, weight=1)
            row.columnconfigure(1, weight=1)

            def remove_row():
                if len(group_rows) == 1:
                    messagebox.showinfo(
                        "At least one group",
                        "Keep at least one weight group.",
                        parent=dialog
                    )
                    return
                group_rows.remove(row_data)
                row.destroy()

            remove_button = tk.Button(
                row,
                text="Remove",
                command=remove_row,
                bg="#F5E8E8",
                fg="#9B3434",
                relief="flat",
                cursor="hand2"
            )
            remove_button.grid(row=1, column=2, padx=(4, 0), ipady=3)

            row_data = {
                "frame": row,
                "weight_entry": weight_entry,
                "count_entry": count_entry
            }
            group_rows.append(row_data)

        add_group_button = tk.Button(
            form,
            text="+ Add another weight group",
            command=lambda: add_weight_group(),
            font=("Segoe UI", 9, "bold"),
            bg=self.colour("pink_light", "#F9E7ED"),
            fg=burgundy,
            relief="flat",
            cursor="hand2",
            pady=7
        )
        add_group_button.pack(fill="x", pady=(7, 10))

        if editing and item["roll_groups"]:
            for group in item["roll_groups"]:
                add_weight_group(
                    group["weight_grams"], group["roll_count"]
                )
        else:
            add_weight_group()

        add_label("Unit Cost (Rs per roll)", (12, 5))
        cost_entry = add_entry()

        if editing:
            colour1_entry.insert(0, item["colour_1"])
            if item["colour_2"]:
                colour2_entry.insert(0, item["colour_2"])
            cost_entry.insert(0, str(item["unit_cost"]))

        def save_item():
            if type_var.get() == create_new_option:
                yarn_type = new_type_entry.get().strip()
            else:
                yarn_type = type_var.get().strip()

            colour1 = colour1_entry.get().strip()
            colour2 = colour2_entry.get().strip()
            selected_colour_type = colour_type.get()

            if not yarn_type or not colour1:
                messagebox.showwarning(
                    "Missing Information",
                    "Please enter the yarn type and first colour.",
                    parent=dialog
                )
                return

            if selected_colour_type == "mixed" and not colour2:
                messagebox.showwarning(
                    "Missing Information",
                    "Please enter the second colour.",
                    parent=dialog
                )
                return

            if selected_colour_type == "single":
                colour2 = None

            try:
                unit_cost = Decimal(cost_entry.get().strip())
                if unit_cost < 0:
                    raise InvalidOperation
            except (InvalidOperation, ValueError):
                messagebox.showerror(
                    "Invalid Cost",
                    "Cost per roll must be a valid non-negative number.",
                    parent=dialog
                )
                return

            parsed_groups = []
            seen_weights = set()

            for row_data in group_rows:
                weight_text = row_data["weight_entry"].get().strip()
                count_text = row_data["count_entry"].get().strip()

                if not weight_text and not count_text:
                    continue

                try:
                    weight = Decimal(weight_text)
                    count = int(count_text)

                    if weight <= 0 or count <= 0:
                        raise ValueError

                    if weight in seen_weights:
                        messagebox.showwarning(
                            "Duplicate Weight",
                            "Each weight should appear only once. Combine the roll counts for identical weights.",
                            parent=dialog
                        )
                        return

                    seen_weights.add(weight)
                    parsed_groups.append((weight, count))

                except (InvalidOperation, ValueError):
                    messagebox.showerror(
                        "Invalid Weight Group",
                        "Enter a positive weight in grams and a positive whole number of rolls for each group.",
                        parent=dialog
                    )
                    return

            if not parsed_groups:
                messagebox.showwarning(
                    "Missing Stock",
                    "Add at least one weight group.",
                    parent=dialog
                )
                return

            parsed_groups.sort(key=lambda group: group[0])
            total_grams = sum(
                weight * count for weight, count in parsed_groups
            )

            try:
                with connect_db() as conn:
                    with conn.cursor() as cursor:
                        # Prevent duplicate yarn type/colour variants.
                        cursor.execute("""
                            SELECT ii.item_id
                            FROM inventory_items AS ii
                            INNER JOIN yarn_details AS yd
                                ON yd.item_id = ii.item_id
                            WHERE ii.category = 'yarn'
                              AND REGEXP_REPLACE(LOWER(yd.yarn_type), '[^a-z0-9]', '', 'g')
                                  = REGEXP_REPLACE(LOWER(%s), '[^a-z0-9]', '', 'g')
                              AND yd.colour_type = %s
                              AND LOWER(yd.colour_1) = LOWER(%s)
                              AND LOWER(COALESCE(yd.colour_2, ''))
                                  = LOWER(COALESCE(%s, ''))
                              AND (%s::integer IS NULL OR ii.item_id <> %s)
                        """, (
                            yarn_type,
                            selected_colour_type,
                            colour1,
                            colour2,
                            item["item_id"] if editing else None,
                            item["item_id"] if editing else None
                        ))

                        if cursor.fetchone():
                            messagebox.showwarning(
                                "Duplicate Item",
                                "This yarn type and colour combination already exists.",
                                parent=dialog
                            )
                            return

                        if editing:
                            old_total = Decimal(str(item["total_grams"]))
                            difference = total_grams - old_total

                            cursor.execute("""
                                UPDATE inventory_items
                                SET item_name = %s,
                                    quantity = %s,
                                    unit = 'g',
                                    unit_cost = %s,
                                    updated_at = CURRENT_TIMESTAMP
                                WHERE item_id = %s
                                  AND category = 'yarn'
                            """, (
                                yarn_type,
                                total_grams,
                                unit_cost,
                                item["item_id"]
                            ))

                            cursor.execute("""
                                UPDATE yarn_details
                                SET yarn_type = %s,
                                    colour_type = %s,
                                    colour_1 = %s,
                                    colour_2 = %s
                                WHERE item_id = %s
                            """, (
                                yarn_type,
                                selected_colour_type,
                                colour1,
                                colour2,
                                item["item_id"]
                            ))

                            cursor.execute("""
                                DELETE FROM yarn_roll_groups
                                WHERE item_id = %s
                            """, (item["item_id"],))

                            for weight, count in parsed_groups:
                                cursor.execute("""
                                    INSERT INTO yarn_roll_groups
                                        (item_id, weight_grams, roll_count)
                                    VALUES (%s, %s, %s)
                                """, (item["item_id"], weight, count))

                            if difference != 0:
                                cursor.execute("""
                                    INSERT INTO stock_transactions (
                                        item_id, user_id, movement_type,
                                        quantity, unit_cost, notes
                                    )
                                    VALUES (%s, NULL, 'adjustment', %s, %s, %s)
                                """, (
                                    item["item_id"],
                                    abs(difference),
                                    unit_cost,
                                    "Yarn stock adjusted by editing weight groups."
                                ))

                        else:
                            cursor.execute("""
                                INSERT INTO inventory_items (
                                    category, item_name, quantity, unit, unit_cost
                                )
                                VALUES ('yarn', %s, %s, 'g', %s)
                                RETURNING item_id
                            """, (yarn_type, total_grams, unit_cost))

                            new_item_id = cursor.fetchone()[0]

                            cursor.execute("""
                                INSERT INTO yarn_details (
                                    item_id, yarn_type, colour_type,
                                    colour_1, colour_2
                                )
                                VALUES (%s, %s, %s, %s, %s)
                            """, (
                                new_item_id,
                                yarn_type,
                                selected_colour_type,
                                colour1,
                                colour2
                            ))

                            for weight, count in parsed_groups:
                                cursor.execute("""
                                    INSERT INTO yarn_roll_groups
                                        (item_id, weight_grams, roll_count)
                                    VALUES (%s, %s, %s)
                                """, (new_item_id, weight, count))

                            cursor.execute("""
                                INSERT INTO stock_transactions (
                                    item_id, user_id, movement_type,
                                    quantity, unit_cost, notes
                                )
                                VALUES (%s, NULL, 'stock_in', %s, %s, %s)
                            """, (
                                new_item_id,
                                total_grams,
                                unit_cost,
                                "Initial yarn stock recorded by weight group."
                            ))

                dialog.destroy()
                self.load_yarn_items()

                messagebox.showinfo(
                    "Success",
                    "Yarn item updated successfully in Neon."
                    if editing
                    else "Yarn item saved successfully to Neon!",
                    parent=self.main.winfo_toplevel()
                )

            except Exception as error:
                messagebox.showerror(
                    "Database Error",
                    f"Could not save yarn item:\n\n{error}",
                    parent=dialog
                )

        tk.Button(
            dialog,
            text="SAVE CHANGES" if editing else "SAVE YARN ITEM",
            command=save_item,
            font=("Segoe UI", 10, "bold"),
            bg=burgundy,
            fg="#FFFFFF",
            activebackground=self.colour("burgundy_dark", "#542130"),
            activeforeground="#FFFFFF",
            relief="flat",
            cursor="hand2",
            pady=11
        ).pack(fill="x", padx=28, pady=14)

    # ==========================================================
    # DELETE
    # ==========================================================

    def delete_yarn_item(self, item):
        colour_name = item["colour_1"]
        if item["colour_2"]:
            colour_name += " + " + item["colour_2"]

        confirmed = messagebox.askyesno(
            "Delete Yarn Item",
            f"Delete {item['yarn_type']} - {colour_name}?\n\n"
            "This cannot be undone.",
            parent=self.main.winfo_toplevel()
        )

        if not confirmed:
            return

        try:
            with connect_db() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        DELETE FROM inventory_items
                        WHERE item_id = %s
                          AND category = 'yarn'
                    """, (item["item_id"],))

            self.load_yarn_items()
            messagebox.showinfo(
                "Deleted",
                "Yarn item deleted successfully.",
                parent=self.main.winfo_toplevel()
            )

        except Exception as error:
            messagebox.showerror(
                "Cannot Delete Item",
                "This yarn item could not be deleted.\n\n"
                "It may have stock transaction history. Keep the record "
                "so the transaction history remains accurate.\n\n"
                f"Database message: {error}",
                parent=self.main.winfo_toplevel()
            )

    # ==========================================================
    # SEARCH AND DISPLAY
    # ==========================================================

    def clear_search_placeholder(self, event):
        if self.search_var.get() == "Search yarn or colour...":
            self.search_var.set("")

    def refresh_yarn_list(self):
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()

        query = self.search_var.get().strip().casefold()
        if query == "search yarn or colour...":
            query = ""

        filtered = [
            item for item in self.yarn_items
            if query in item["yarn_type"].casefold()
            or query in item["colour_1"].casefold()
            or query in (item["colour_2"] or "").casefold()
        ]

        groups = {}
        type_labels = {}
        for item in filtered:
            key = self.type_key(item["yarn_type"])
            groups.setdefault(key, []).append(item)
            if key == "tshirt":
                type_labels[key] = "T-shirt"
            else:
                type_labels.setdefault(key, item["yarn_type"].strip())

        self.type_count.config(text=f"{len(groups)} types")

        if not groups:
            tk.Label(
                self.scroll_frame,
                text="No yarn items found.",
                font=("Segoe UI", 11),
                bg=self.colour("white", "#FFFFFF"),
                fg=self.colour("muted", "#898181")
            ).pack(pady=60)
            self.create_summary_cards()
            return

        for type_key in sorted(groups, key=lambda key: type_labels[key].casefold()):
            items = groups[type_key]
            yarn_type = type_labels[type_key]
            section = tk.Frame(
                self.scroll_frame,
                bg=self.colour("white", "#FFFFFF")
            )
            section.pack(fill="x", padx=18, pady=6)

            is_expanded = type_key in self.expanded_types or bool(query)

            header = tk.Frame(
                section,
                bg=self.colour("pink_light", "#F9E7ED"),
                cursor="hand2"
            )
            header.pack(fill="x")

            arrow = "▼" if is_expanded else "▶"

            tk.Label(
                header,
                text=f"{arrow}   {yarn_type}",
                font=("Segoe UI", 11, "bold"),
                bg=self.colour("pink_light", "#F9E7ED"),
                fg=self.colour("burgundy", "#702D40"),
                padx=15,
                pady=14
            ).pack(side="left")

            tk.Label(
                header,
                text=f"{len(items)} variants",
                font=("Segoe UI", 9),
                bg=self.colour("pink_light", "#F9E7ED"),
                fg=self.colour("muted", "#898181"),
                padx=15
            ).pack(side="right")

            header.bind(
                "<Button-1>",
                lambda event, name=type_key: self.toggle_type(name)
            )
            for child in header.winfo_children():
                child.bind(
                    "<Button-1>",
                    lambda event, name=type_key: self.toggle_type(name)
                )

            if is_expanded:
                details = tk.Frame(
                    section,
                    bg=self.colour("white", "#FFFFFF")
                )
                details.pack(fill="x", padx=12, pady=8)

                single_items = sorted(
                    [i for i in items if i["colour_type"] == "single"],
                    key=lambda i: i["colour_1"].casefold()
                )
                mixed_items = sorted(
                    [i for i in items if i["colour_type"] == "mixed"],
                    key=lambda i: (
                        i["colour_1"].casefold(),
                        (i["colour_2"] or "").casefold()
                    )
                )

                if single_items:
                    self.create_group_heading(details, "SINGLE COLOURS")
                    for yarn_item in single_items:
                        self.create_item_row(details, yarn_item)

                if mixed_items:
                    self.create_group_heading(details, "MIXED COLOURS")
                    for yarn_item in mixed_items:
                        self.create_item_row(details, yarn_item)

        self.create_summary_cards()

    def create_group_heading(self, parent, heading):
        tk.Label(
            parent,
            text=heading,
            font=("Segoe UI", 8, "bold"),
            bg=self.colour("white", "#FFFFFF"),
            fg=self.colour("gold", "#B69A62")
        ).pack(anchor="w", pady=(10, 6))

    def create_item_row(self, parent, item):
        white = self.colour("white", "#FFFFFF")

        row = tk.Frame(
            parent,
            bg=white,
            highlightbackground=self.colour("border", "#E5DEDC"),
            highlightthickness=1
        )
        row.pack(fill="x", pady=4)

        colour_name = item["colour_1"]
        if item["colour_2"]:
            colour_name += " + " + item["colour_2"]

        information = tk.Frame(row, bg=white)
        information.pack(
            side="left", fill="x", expand=True, padx=12, pady=9
        )

        total_rolls = sum(group["roll_count"] for group in item["roll_groups"])
        if total_rolls <= 5:
            tk.Label(row, text="●", font=("Segoe UI", 12, "bold"),
                     fg="#D62828", bg=white).pack(side="left", padx=(10, 0))

        tk.Label(
            information,
            text=colour_name,
            font=("Segoe UI", 10, "bold"),
            bg=white,
            fg=self.colour("text", "#292526")
        ).pack(anchor="w")

        tk.Label(
            information,
            text=(
                f"{total_rolls} rolls  •  "
                f"{item['total_grams']:,.2f} g total  •  "
                f"{self.money(item['unit_cost'])} per roll"
            ),
            font=("Segoe UI", 8),
            bg=white,
            fg=self.colour("muted", "#898181")
        ).pack(anchor="w", pady=(3, 4))

        weight_text = "  |  ".join(
            f"{group['weight_grams']:g} g × {group['roll_count']}"
            for group in sorted(
                item["roll_groups"],
                key=lambda group: group["weight_grams"]
            )
        )

        tk.Label(
            information,
            text=weight_text or "No weight groups recorded",
            font=("Segoe UI", 8),
            bg=white,
            fg=self.colour("muted", "#898181"),
            wraplength=520,
            justify="left"
        ).pack(anchor="w")

        value = total_rolls * item["unit_cost"]

        tk.Label(
            row,
            text=self.money(value),
            font=("Segoe UI", 10, "bold"),
            bg=white,
            fg=self.colour("burgundy", "#702D40")
        ).pack(side="left", padx=10)

        actions = tk.Frame(row, bg=white)
        actions.pack(side="right", padx=8)

        tk.Button(
            actions,
            text="Edit",
            command=lambda selected=item: self.open_edit_dialog(selected),
            font=("Segoe UI", 8, "bold"),
            bg=self.colour("pink_light", "#F9E7ED"),
            fg=self.colour("burgundy", "#702D40"),
            relief="flat",
            cursor="hand2",
            padx=9,
            pady=5
        ).pack(side="left", padx=3)

        tk.Button(
            actions,
            text="Delete",
            command=lambda selected=item: self.delete_yarn_item(selected),
            font=("Segoe UI", 8, "bold"),
            bg="#F5E8E8",
            fg="#9B3434",
            relief="flat",
            cursor="hand2",
            padx=9,
            pady=5
        ).pack(side="left", padx=3)

    # ==========================================================
    # EXPAND / COLLAPSE
    # ==========================================================

    def toggle_type(self, yarn_type):
        if yarn_type in self.expanded_types:
            self.expanded_types.remove(yarn_type)
        else:
            self.expanded_types.add(yarn_type)

        self.refresh_yarn_list()

    # ==========================================================
    # SCROLLING
    # ==========================================================

    def update_scroll_region(self, event):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def resize_scroll_frame(self, event):
        self.canvas.itemconfigure(self.canvas_window, width=event.width)
