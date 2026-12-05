import tkinter as tk
from tkinter import ttk, messagebox
from decimal import Decimal, InvalidOperation

from database import connect_db


class BeadsPage:
    """Jewellery bead inventory: packed stock and individually stocked beads."""

    DEFAULT_TYPES = ("Seed Beads", "Pearl Beads", "Crystal Beads", "Wooden Beads")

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
        tk.Label(heading, text="Beads Inventory", font=("Segoe UI", 22, "bold"),
                 bg=bg, fg=self.colour("text", "#30292B")).pack(anchor="w")
        tk.Label(heading,
                 text="Manage bead types, materials, colours, sizes and stock.",
                 font=("Segoe UI", 10), bg=bg,
                 fg=self.colour("muted", "#93898B")).pack(anchor="w", pady=(5, 0))

        self.summary_frame = tk.Frame(self.main, bg=bg)
        self.summary_frame.pack(fill="x", pady=(0, 18))

        toolbar = tk.Frame(self.main, bg=bg)
        toolbar.pack(fill="x", pady=(0, 15))
        self.search_var = tk.StringVar()
        self.search = ttk.Entry(toolbar, textvariable=self.search_var,
                                font=("Segoe UI", 10))
        self.search.pack(side="left", fill="x", expand=True, ipady=8)
        self.search.insert(0, "Search beads, material or colour...")
        self.search.bind("<FocusIn>", self.clear_placeholder)
        self.search.bind("<KeyRelease>", lambda event: self.refresh_list())
        tk.Button(toolbar, text="+ Add Bead", command=self.open_add_dialog,
                  font=("Segoe UI", 10, "bold"),
                  bg=self.colour("burgundy", "#702D40"), fg="#FFFFFF",
                  activebackground=self.colour("burgundy_dark", "#542130"),
                  relief="flat", cursor="hand2", padx=20, pady=10
                  ).pack(side="right", padx=(12, 0))

        self.list_container = tk.Frame(
            self.main, bg=white,
            highlightbackground=self.colour("border", "#EAE1E3"),
            highlightthickness=1)
        self.list_container.pack(fill="both", expand=True)

        titlebar = tk.Frame(self.list_container, bg=white)
        titlebar.pack(fill="x", padx=20, pady=16)
        tk.Label(titlebar, text="Bead Types", font=("Segoe UI", 13, "bold"),
                 bg=white, fg=self.colour("text", "#30292B")).pack(side="left")
        self.type_count = tk.Label(titlebar, text="0 types",
                                   font=("Segoe UI", 9), bg=white,
                                   fg=self.colour("muted", "#93898B"))
        self.type_count.pack(side="right")

        self.canvas = tk.Canvas(self.list_container, bg=white, highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.list_container, orient="vertical",
                                  command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scroll_frame = tk.Frame(self.canvas, bg=white)
        self.canvas_window = self.canvas.create_window(
            (0, 0), window=self.scroll_frame, anchor="nw")
        self.scroll_frame.bind("<Configure>", self.update_scroll_region)
        self.canvas.bind("<Configure>", self.resize_scroll_frame)

    def load_items(self):
        try:
            with connect_db() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        SELECT ii.item_id, bd.bead_type, bd.material, bd.colour,
                               bd.shape, bd.size, bd.stock_format, bd.pack_quantity,
                               ii.quantity, ii.unit, ii.unit_cost
                        FROM inventory_items AS ii
                        JOIN bead_details AS bd ON bd.item_id = ii.item_id
                        WHERE ii.category = 'bead'
                        ORDER BY LOWER(bd.bead_type), LOWER(bd.material),
                                 LOWER(bd.colour), LOWER(bd.size)
                    """)
                    rows = cur.fetchall()

            self.items = [{
                "item_id": r[0], "bead_type": r[1], "material": r[2] or "",
                "colour": r[3] or "", "shape": r[4] or "", "size": r[5] or "",
                "stock_format": r[6], "pack_quantity": int(r[7] or 0),
                "quantity": float(r[8] or 0), "unit": r[9] or "",
                "unit_cost": float(r[10] or 0)
            } for r in rows]
            self.refresh_list()
        except Exception as exc:
            messagebox.showerror(
                "Database Error",
                f"Could not load beads:\n\n{exc}",
                parent=self.main.winfo_toplevel()
            )

    def bead_types(self):
        values = set(self.DEFAULT_TYPES)
        values.update(item["bead_type"] for item in self.items if item["bead_type"])
        return sorted(values, key=str.casefold)

    def open_add_dialog(self):
        self.open_form()

    def open_edit_dialog(self, item):
        self.open_form(item)

    def open_form(self, item=None):
        editing = item is not None
        dialog = tk.Toplevel(self.main)
        dialog.title("Edit Bead" if editing else "Add Bead")
        dialog.geometry("570x790")
        dialog.minsize(520, 650)
        white = self.colour("white", "#FFFFFF")
        burgundy = self.colour("burgundy", "#702D40")
        dialog.configure(bg=white)
        dialog.transient(self.main.winfo_toplevel())
        dialog.grab_set()

        tk.Label(dialog, text="Edit Bead" if editing else "Add Bead",
                 font=("Segoe UI", 19, "bold"), bg=white, fg=burgundy
                 ).pack(anchor="w", padx=28, pady=(20, 4))
        tk.Label(dialog,
                 text="Choose how the beads are stocked, then enter their details.",
                 font=("Segoe UI", 9), bg=white,
                 fg=self.colour("muted", "#93898B")
                 ).pack(anchor="w", padx=28, pady=(0, 12))

        body = tk.Frame(dialog, bg=white)
        body.pack(fill="both", expand=True, padx=28)
        canvas = tk.Canvas(body, bg=white, highlightthickness=0)
        scroll = ttk.Scrollbar(body, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        form = tk.Frame(canvas, bg=white)
        win = canvas.create_window((0, 0), window=form, anchor="nw")
        form.bind("<Configure>", lambda e: canvas.configure(
            scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(
            win, width=e.width))

        def label(text, first=False):
            tk.Label(form, text=text, font=("Segoe UI", 9, "bold"),
                     bg=white, fg=self.colour("text", "#30292B")
                     ).pack(anchor="w", pady=(0 if first else 11, 5))

        def entry(value=""):
            widget = ttk.Entry(form, font=("Segoe UI", 10))
            widget.pack(fill="x", ipady=6)
            if value not in (None, ""):
                widget.insert(0, str(value))
            return widget

        label("Bead Type / Name", True)
        type_var = tk.StringVar(value=item["bead_type"] if editing else self.DEFAULT_TYPES[0])
        type_combo = ttk.Combobox(form, textvariable=type_var, values=self.bead_types(),
                                  font=("Segoe UI", 10))
        type_combo.pack(fill="x", ipady=5)
        type_combo.configure(state="normal")

        label("Material")
        material_entry = entry(item["material"] if editing else "")
        label("Colour")
        colour_entry = entry(item["colour"] if editing else "")
        label("Shape")
        shape_entry = entry(item["shape"] if editing else "")
        label("Size (e.g. 4 mm)")
        size_entry = entry(item["size"] if editing else "")

        label("Stock Format")
        format_var = tk.StringVar(value=item["stock_format"] if editing else "Packs")
        format_combo = ttk.Combobox(form, textvariable=format_var,
                                    values=("Packs", "Individual"),
                                    state="readonly", font=("Segoe UI", 10))
        format_combo.pack(fill="x", ipady=5)

        label("Number of Packs / Individual Beads")
        quantity_entry = entry(item["quantity"] if editing else "")
        pack_label = tk.Label(form, text="Number of beads in each pack",
                              font=("Segoe UI", 9, "bold"), bg=white,
                              fg=self.colour("text", "#30292B"))
        pack_entry = ttk.Entry(form, font=("Segoe UI", 10))
        if editing and item["stock_format"] == "Packs":
            pack_entry.insert(0, str(item["pack_quantity"]))

        label("Unit Cost (Rs per pack / bead)")
        cost_entry = entry(item["unit_cost"] if editing else "")

        def update_format_fields(*_):
            if format_var.get() == "Packs":
                if not pack_label.winfo_manager():
                    pack_label.pack(anchor="w", pady=(11, 5))
                    pack_entry.pack(fill="x", ipady=6)
            else:
                pack_label.pack_forget()
                pack_entry.pack_forget()

        format_combo.bind("<<ComboboxSelected>>", update_format_fields)
        update_format_fields()

        if editing:
            quantity_entry.delete(0, "end")
            quantity_entry.insert(0, str(item["quantity"]))

        def save_item():
            bead_type = type_var.get().strip()
            material = material_entry.get().strip()
            colour = colour_entry.get().strip()
            shape = shape_entry.get().strip()
            size = size_entry.get().strip()
            stock_format = format_var.get()

            if not bead_type or not material or not colour:
                messagebox.showwarning(
                    "Missing Information",
                    "Bead type, material and colour are required.",
                    parent=dialog)
                return
            try:
                quantity = Decimal(quantity_entry.get().strip())
                unit_cost = Decimal(cost_entry.get().strip())
                if quantity < 0 or unit_cost < 0:
                    raise InvalidOperation
                if stock_format == "Packs":
                    pack_quantity = int(pack_entry.get().strip())
                    if pack_quantity <= 0:
                        raise InvalidOperation
                    unit = "packs"
                else:
                    pack_quantity = 0
                    unit = "pieces"
                if quantity != quantity.to_integral_value():
                    raise InvalidOperation
            except (InvalidOperation, ValueError):
                messagebox.showerror(
                    "Invalid Values",
                    "Enter a whole-number stock quantity, a valid pack size (for packs), "
                    "and a non-negative unit cost.",
                    parent=dialog)
                return

            try:
                with connect_db() as conn:
                    with conn.cursor() as cur:
                        cur.execute("""
                            SELECT ii.item_id
                            FROM inventory_items AS ii
                            JOIN bead_details AS bd ON bd.item_id = ii.item_id
                            WHERE ii.category = 'bead'
                              AND LOWER(bd.bead_type) = LOWER(%s)
                              AND LOWER(COALESCE(bd.material, '')) = LOWER(%s)
                              AND LOWER(COALESCE(bd.colour, '')) = LOWER(%s)
                              AND LOWER(COALESCE(bd.shape, '')) = LOWER(%s)
                              AND LOWER(COALESCE(bd.size, '')) = LOWER(%s)
                              AND bd.stock_format = %s
                              AND bd.pack_quantity = %s
                              AND (%s::integer IS NULL OR ii.item_id <> %s)
                        """, (bead_type, material, colour, shape, size, stock_format,
                              pack_quantity, item["item_id"] if editing else None,
                              item["item_id"] if editing else None))
                        if cur.fetchone():
                            messagebox.showwarning(
                                "Duplicate Bead",
                                "This bead variant already exists. Edit its stock instead.",
                                parent=dialog)
                            return

                        if editing:
                            difference = quantity - Decimal(str(item["quantity"]))
                            cur.execute("""
                                UPDATE inventory_items
                                SET item_name = %s, quantity = %s, unit = %s,
                                    unit_cost = %s, updated_at = CURRENT_TIMESTAMP
                                WHERE item_id = %s AND category = 'bead'
                            """, (bead_type, quantity, unit, unit_cost, item["item_id"]))
                            cur.execute("""
                                UPDATE bead_details
                                SET bead_type = %s, material = %s, colour = %s,
                                    shape = %s, size = %s, stock_format = %s,
                                    pack_quantity = %s
                                WHERE item_id = %s
                            """, (bead_type, material, colour, shape, size,
                                  stock_format, pack_quantity, item["item_id"]))
                            if difference:
                                cur.execute("""
                                    INSERT INTO stock_transactions
                                        (item_id, user_id, movement_type, quantity,
                                         unit_cost, notes)
                                    VALUES (%s, NULL, 'adjustment', %s, %s, %s)
                                """, (item["item_id"], abs(difference), unit_cost,
                                      "Bead stock adjusted in Jewellery inventory."))
                        else:
                            cur.execute("""
                                INSERT INTO inventory_items
                                    (category, item_name, quantity, unit, unit_cost)
                                VALUES ('bead', %s, %s, %s, %s)
                                RETURNING item_id
                            """, (bead_type, quantity, unit, unit_cost))
                            new_id = cur.fetchone()[0]
                            cur.execute("""
                                INSERT INTO bead_details
                                    (item_id, bead_type, material, colour, shape,
                                     size, stock_format, pack_quantity)
                                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                            """, (new_id, bead_type, material, colour, shape,
                                  size, stock_format, pack_quantity))
                            if quantity > 0:
                                cur.execute("""
                                    INSERT INTO stock_transactions
                                        (item_id, user_id, movement_type, quantity,
                                         unit_cost, notes)
                                    VALUES (%s, NULL, 'stock_in', %s, %s, %s)
                                """, (new_id, quantity, unit_cost,
                                      "Initial bead stock recorded."))
                dialog.destroy()
                self.load_items()
                messagebox.showinfo(
                    "Success",
                    "Bead updated successfully." if editing else "Bead saved successfully!",
                    parent=self.main.winfo_toplevel())
            except Exception as exc:
                messagebox.showerror("Database Error",
                                     f"Could not save bead:\n\n{exc}",
                                     parent=dialog)

        tk.Button(dialog, text="SAVE CHANGES" if editing else "SAVE BEAD",
                  command=save_item, font=("Segoe UI", 10, "bold"),
                  bg=burgundy, fg="#FFFFFF",
                  activebackground=self.colour("burgundy_dark", "#542130"),
                  activeforeground="#FFFFFF", relief="flat",
                  cursor="hand2", pady=11
                  ).pack(fill="x", padx=28, pady=14)

    def delete_item(self, item):
        if not messagebox.askyesno(
            "Delete Bead",
            f"Delete {item['bead_type']} - {item['colour']} ({item['material']})?\n\n"
            "This cannot be undone.",
            parent=self.main.winfo_toplevel()):
            return
        try:
            with connect_db() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        DELETE FROM inventory_items
                        WHERE item_id = %s AND category = 'bead'
                    """, (item["item_id"],))
            self.load_items()
        except Exception as exc:
            messagebox.showerror(
                "Cannot Delete Bead",
                "The bead may have stock transaction history and cannot be deleted.\n\n"
                f"{exc}", parent=self.main.winfo_toplevel())

    def clear_placeholder(self, event):
        if self.search_var.get() == "Search beads, material or colour...":
            self.search_var.set("")

    def refresh_list(self):
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()
        query = self.search_var.get().strip().casefold()
        if query == "Search beads, material or colour...":
            query = ""

        filtered = [
            item for item in self.items
            if any(query in str(item[key]).casefold()
                   for key in ("bead_type", "material", "colour", "shape", "size"))
        ]
        grouped = {}
        for item in filtered:
            grouped.setdefault(item["bead_type"], []).append(item)
        self.type_count.config(text=f"{len(grouped)} types")

        if not grouped:
            tk.Label(self.scroll_frame, text="No beads found.",
                     font=("Segoe UI", 11), bg=self.colour("white", "#FFFFFF"),
                     fg=self.colour("muted", "#93898B")).pack(pady=60)

        for bead_type in sorted(grouped, key=str.casefold):
            entries = grouped[bead_type]
            section = tk.Frame(self.scroll_frame, bg=self.colour("white", "#FFFFFF"))
            section.pack(fill="x", padx=18, pady=6)
            expanded = bead_type in self.expanded_types or bool(query)
            header = tk.Frame(section, bg=self.colour("pink_light", "#F9F0F2"),
                              cursor="hand2")
            header.pack(fill="x")
            tk.Label(header, text=f"{'▼' if expanded else '▶'}   {bead_type}",
                     font=("Segoe UI", 11, "bold"),
                     bg=self.colour("pink_light", "#F9F0F2"),
                     fg=self.colour("burgundy", "#702D40"),
                     padx=15, pady=14).pack(side="left")
            tk.Label(header, text=f"{len(entries)} variants",
                     font=("Segoe UI", 9), bg=self.colour("pink_light", "#F9F0F2"),
                     fg=self.colour("muted", "#93898B"), padx=15).pack(side="right")
            header.bind("<Button-1>", lambda e, name=bead_type: self.toggle_type(name))
            for child in header.winfo_children():
                child.bind("<Button-1>", lambda e, name=bead_type: self.toggle_type(name))
            if expanded:
                details = tk.Frame(section, bg=self.colour("white", "#FFFFFF"))
                details.pack(fill="x", padx=12, pady=8)
                for record in sorted(entries, key=lambda x: (
                    x["material"].casefold(), x["colour"].casefold(), x["size"].casefold()
                )):
                    self.create_item_row(details, record)
        self.create_summary_cards()

    def create_summary_cards(self):
        for widget in self.summary_frame.winfo_children():
            widget.destroy()
        types = len({x["bead_type"].casefold() for x in self.items})
        variants = len(self.items)
        total_beads = sum(
            x["quantity"] * (x["pack_quantity"] if x["stock_format"] == "Packs" else 1)
            for x in self.items
        )
        total_value = sum(x["quantity"] * x["unit_cost"] for x in self.items)
        cards = [
            ("Bead Types", types), ("Variants", variants),
            ("Total Beads", f"{total_beads:,.0f}"),
            ("Inventory Value", self.money(total_value))
        ]
        for title, value in cards:
            card = tk.Frame(self.summary_frame, bg=self.colour("white", "#FFFFFF"),
                            highlightbackground=self.colour("border", "#EAE1E3"),
                            highlightthickness=1)
            card.pack(side="left", fill="both", expand=True, padx=(0, 8))
            tk.Label(card, text=title, font=("Segoe UI", 9, "bold"),
                     bg=self.colour("white", "#FFFFFF"),
                     fg=self.colour("muted", "#93898B")
                     ).pack(anchor="w", padx=13, pady=(12, 5))
            tk.Label(card, text=str(value), font=("Segoe UI", 16, "bold"),
                     bg=self.colour("white", "#FFFFFF"),
                     fg=self.colour("burgundy", "#702D40")
                     ).pack(anchor="w", padx=13, pady=(0, 12))

    def create_item_row(self, parent, item):
        white = self.colour("white", "#FFFFFF")
        row = tk.Frame(parent, bg=white,
                       highlightbackground=self.colour("border", "#EAE1E3"),
                       highlightthickness=1)
        row.pack(fill="x", pady=4)
        info = tk.Frame(row, bg=white)
        info.pack(side="left", fill="x", expand=True, padx=12, pady=9)
        stock_text = (
            f"{item['quantity']:,.0f} packs × {item['pack_quantity']} beads"
            if item["stock_format"] == "Packs"
            else f"{item['quantity']:,.0f} individual beads"
        )
        details = " • ".join(x for x in (
            item["material"], item["colour"], item["shape"], item["size"]
        ) if x)
        tk.Label(info, text=item["material"] + " • " + item["colour"],
                 font=("Segoe UI", 10, "bold"), bg=white,
                 fg=self.colour("text", "#30292B")).pack(anchor="w")
        tk.Label(info, text=f"{details}  |  {stock_text}  |  {self.money(item['unit_cost'])} per "
                            f"{'pack' if item['stock_format'] == 'Packs' else 'bead'}",
                 font=("Segoe UI", 8), bg=white,
                 fg=self.colour("muted", "#93898B")).pack(anchor="w", pady=(3, 0))
        value = item["quantity"] * item["unit_cost"]
        tk.Label(row, text=self.money(value), font=("Segoe UI", 10, "bold"),
                 bg=white, fg=self.colour("burgundy", "#702D40")
                 ).pack(side="left", padx=10)
        actions = tk.Frame(row, bg=white)
        actions.pack(side="right", padx=8)
        tk.Button(actions, text="Edit",
                  command=lambda selected=item: self.open_edit_dialog(selected),
                  font=("Segoe UI", 8, "bold"),
                  bg=self.colour("pink_light", "#F9F0F2"),
                  fg=self.colour("burgundy", "#702D40"),
                  relief="flat", cursor="hand2", padx=9, pady=5
                  ).pack(side="left", padx=3)
        tk.Button(actions, text="Delete",
                  command=lambda selected=item: self.delete_item(selected),
                  font=("Segoe UI", 8, "bold"), bg="#F5E8E8", fg="#9B3434",
                  relief="flat", cursor="hand2", padx=9, pady=5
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
