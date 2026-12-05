import tkinter as tk
from tkinter import ttk, messagebox
from decimal import Decimal, InvalidOperation

from database import connect_db


class StringsPage:
    """Jewellery string inventory measured directly in metres."""

    DEFAULT_TYPES = ("Beading String", "Elastic Cord", "Nylon Thread", "Cotton Cord")
    DEFAULT_MATERIALS = ("Nylon", "Elastic", "Cotton", "Polyester", "Silk", "Leather", "Other")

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
        tk.Label(heading, text="Strings Inventory", font=("Segoe UI", 22, "bold"),
                 bg=bg, fg=self.colour("text", "#30292B")).pack(anchor="w")
        tk.Label(heading, text="Track string types, materials, colours and available metres.",
                 font=("Segoe UI", 10), bg=bg,
                 fg=self.colour("muted", "#93898B")).pack(anchor="w", pady=(5, 0))

        self.summary_frame = tk.Frame(self.main, bg=bg)
        self.summary_frame.pack(fill="x", pady=(0, 18))

        toolbar = tk.Frame(self.main, bg=bg)
        toolbar.pack(fill="x", pady=(0, 15))
        self.search_var = tk.StringVar()
        self.search = ttk.Entry(toolbar, textvariable=self.search_var, font=("Segoe UI", 10))
        self.search.pack(side="left", fill="x", expand=True, ipady=8)
        self.search.insert(0, "Search strings, material or colour...")
        self.search.bind("<FocusIn>", self.clear_placeholder)
        self.search.bind("<KeyRelease>", lambda event: self.refresh_list())
        tk.Button(toolbar, text="+ Add String", command=self.open_add_dialog,
                  font=("Segoe UI", 10, "bold"), bg=self.colour("burgundy", "#702D40"),
                  fg="#FFFFFF", activebackground=self.colour("burgundy_dark", "#542130"),
                  relief="flat", cursor="hand2", padx=20, pady=10).pack(side="right", padx=(12, 0))

        self.list_container = tk.Frame(self.main, bg=white,
            highlightbackground=self.colour("border", "#EAE1E3"), highlightthickness=1)
        self.list_container.pack(fill="both", expand=True)
        titlebar = tk.Frame(self.list_container, bg=white)
        titlebar.pack(fill="x", padx=20, pady=16)
        tk.Label(titlebar, text="String Types", font=("Segoe UI", 13, "bold"),
                 bg=white, fg=self.colour("text", "#30292B")).pack(side="left")
        self.type_count = tk.Label(titlebar, text="0 types", font=("Segoe UI", 9),
                                   bg=white, fg=self.colour("muted", "#93898B"))
        self.type_count.pack(side="right")

        self.canvas = tk.Canvas(self.list_container, bg=white, highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.list_container, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scroll_frame = tk.Frame(self.canvas, bg=white)
        self.canvas_window = self.canvas.create_window((0, 0), window=self.scroll_frame, anchor="nw")
        self.scroll_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self.canvas_window, width=e.width))

    def load_items(self):
        try:
            with connect_db() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        SELECT ii.item_id, sd.string_type, sd.material, sd.colour,
                               sd.thickness, ii.quantity, ii.unit_cost
                        FROM inventory_items ii
                        JOIN string_details sd ON sd.item_id = ii.item_id
                        WHERE ii.category = 'string'
                        ORDER BY LOWER(sd.string_type), LOWER(sd.material), LOWER(sd.colour)
                    """)
                    rows = cur.fetchall()
            self.items = [{
                "item_id": r[0], "string_type": r[1], "material": r[2] or "",
                "colour": r[3] or "", "thickness": r[4] or "",
                "metres": float(r[5] or 0), "cost_per_metre": float(r[6] or 0)
            } for r in rows]
            self.refresh_list()
        except Exception as exc:
            messagebox.showerror("Database Error", f"Could not load strings:\n\n{exc}",
                                 parent=self.main.winfo_toplevel())

    def open_add_dialog(self):
        self.open_form()

    def open_edit_dialog(self, item):
        self.open_form(item)

    def open_form(self, item=None):
        editing = item is not None
        dialog = tk.Toplevel(self.main)
        dialog.title("Edit String" if editing else "Add String")
        dialog.geometry("540x650")
        dialog.minsize(500, 580)
        white = self.colour("white", "#FFFFFF")
        burgundy = self.colour("burgundy", "#702D40")
        dialog.configure(bg=white)
        dialog.transient(self.main.winfo_toplevel())
        dialog.grab_set()

        tk.Label(dialog, text="Edit String" if editing else "Add String",
                 font=("Segoe UI", 19, "bold"), bg=white, fg=burgundy
                 ).pack(anchor="w", padx=28, pady=(22, 5))
        tk.Label(dialog, text="Enter the string details and stock measured in metres.",
                 font=("Segoe UI", 9), bg=white,
                 fg=self.colour("muted", "#93898B")).pack(anchor="w", padx=28, pady=(0, 16))
        form = tk.Frame(dialog, bg=white)
        form.pack(fill="both", expand=True, padx=28)

        def add_label(text):
            tk.Label(form, text=text, font=("Segoe UI", 9, "bold"), bg=white,
                     fg=self.colour("text", "#30292B")).pack(anchor="w", pady=(10, 5))

        def add_entry(value=""):
            widget = ttk.Entry(form, font=("Segoe UI", 10))
            widget.pack(fill="x", ipady=6)
            if value not in (None, ""):
                widget.insert(0, str(value))
            return widget

        add_label("String Type / Name")
        type_entry = add_entry(item["string_type"] if editing else "")
        add_label("Material Type")
        material_var = tk.StringVar(value=item["material"] if editing else self.DEFAULT_MATERIALS[0])
        material_combo = ttk.Combobox(form, textvariable=material_var,
                                      values=self.DEFAULT_MATERIALS, font=("Segoe UI", 10))
        material_combo.pack(fill="x", ipady=5)
        material_combo.configure(state="normal")
        add_label("Colour")
        colour_entry = add_entry(item["colour"] if editing else "")
        add_label("Thickness (optional, e.g. 0.8 mm)")
        thickness_entry = add_entry(item["thickness"] if editing else "")
        add_label("Available Length (metres)")
        metres_entry = add_entry(item["metres"] if editing else "")
        add_label("Cost per metre (Rs)")
        cost_entry = add_entry(item["cost_per_metre"] if editing else "")

        def save_item():
            string_type = type_entry.get().strip()
            material = material_var.get().strip()
            colour = colour_entry.get().strip()
            thickness = thickness_entry.get().strip()
            if not string_type or not material or not colour:
                messagebox.showwarning("Missing Information", "String type, material and colour are required.", parent=dialog)
                return
            try:
                metres = Decimal(metres_entry.get().strip())
                cost = Decimal(cost_entry.get().strip())
                if metres < 0 or cost < 0:
                    raise InvalidOperation
            except (InvalidOperation, ValueError):
                messagebox.showerror("Invalid Values", "Enter valid non-negative values for metres and cost per metre.", parent=dialog)
                return

            try:
                with connect_db() as conn:
                    with conn.cursor() as cur:
                        cur.execute("""
                            SELECT ii.item_id FROM inventory_items ii
                            JOIN string_details sd ON sd.item_id = ii.item_id
                            WHERE ii.category = 'string'
                              AND LOWER(sd.string_type) = LOWER(%s)
                              AND LOWER(sd.material) = LOWER(%s)
                              AND LOWER(sd.colour) = LOWER(%s)
                              AND LOWER(COALESCE(sd.thickness, '')) = LOWER(%s)
                              AND (%s::integer IS NULL OR ii.item_id <> %s)
                        """, (string_type, material, colour, thickness,
                              item["item_id"] if editing else None,
                              item["item_id"] if editing else None))
                        if cur.fetchone():
                            messagebox.showwarning("Duplicate String", "This string variant already exists. Edit its stock instead.", parent=dialog)
                            return
                        if editing:
                            difference = metres - Decimal(str(item["metres"]))
                            cur.execute("""
                                UPDATE inventory_items
                                SET item_name = %s, quantity = %s, unit = 'm',
                                    unit_cost = %s, updated_at = CURRENT_TIMESTAMP
                                WHERE item_id = %s AND category = 'string'
                            """, (string_type, metres, cost, item["item_id"]))
                            cur.execute("""
                                UPDATE string_details SET string_type = %s, material = %s,
                                    colour = %s, thickness = %s WHERE item_id = %s
                            """, (string_type, material, colour, thickness or None, item["item_id"]))
                            if difference:
                                cur.execute("""
                                    INSERT INTO stock_transactions
                                        (item_id, user_id, movement_type, quantity, unit_cost, notes)
                                    VALUES (%s, NULL, 'adjustment', %s, %s, %s)
                                """, (item["item_id"], abs(difference), cost,
                                      "String stock adjusted; quantity measured in metres."))
                        else:
                            cur.execute("""
                                INSERT INTO inventory_items (category, item_name, quantity, unit, unit_cost)
                                VALUES ('string', %s, %s, 'm', %s) RETURNING item_id
                            """, (string_type, metres, cost))
                            new_id = cur.fetchone()[0]
                            cur.execute("""
                                INSERT INTO string_details (item_id, string_type, material, colour, thickness)
                                VALUES (%s, %s, %s, %s, %s)
                            """, (new_id, string_type, material, colour, thickness or None))
                            if metres > 0:
                                cur.execute("""
                                    INSERT INTO stock_transactions
                                        (item_id, user_id, movement_type, quantity, unit_cost, notes)
                                    VALUES (%s, NULL, 'stock_in', %s, %s, %s)
                                """, (new_id, metres, cost, "Initial string stock recorded in metres."))
                dialog.destroy()
                self.load_items()
                messagebox.showinfo("Success", "String updated successfully." if editing else "String saved successfully!",
                                    parent=self.main.winfo_toplevel())
            except Exception as exc:
                messagebox.showerror("Database Error", f"Could not save string:\n\n{exc}", parent=dialog)

        tk.Button(dialog, text="SAVE CHANGES" if editing else "SAVE STRING", command=save_item,
                  font=("Segoe UI", 10, "bold"), bg=burgundy, fg="#FFFFFF",
                  activebackground=self.colour("burgundy_dark", "#542130"),
                  activeforeground="#FFFFFF", relief="flat", cursor="hand2", pady=11
                  ).pack(fill="x", padx=28, pady=18)

    def delete_item(self, item):
        if not messagebox.askyesno("Delete String",
            f"Delete {item['string_type']} - {item['material']} / {item['colour']}?\n\nThis cannot be undone.",
            parent=self.main.winfo_toplevel()):
            return
        try:
            with connect_db() as conn:
                with conn.cursor() as cur:
                    cur.execute("DELETE FROM inventory_items WHERE item_id = %s AND category = 'string'",
                                (item["item_id"],))
            self.load_items()
        except Exception as exc:
            messagebox.showerror("Cannot Delete String", f"The string may have stock transaction history and cannot be deleted.\n\n{exc}",
                                 parent=self.main.winfo_toplevel())

    def clear_placeholder(self, event):
        if self.search_var.get() == "Search strings, material or colour...":
            self.search_var.set("")

    def refresh_list(self):
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()
        query = self.search_var.get().strip().casefold()
        if query == "Search strings, material or colour...":
            query = ""
        filtered = [x for x in self.items if any(query in str(x[k]).casefold()
                    for k in ("string_type", "material", "colour", "thickness"))]
        grouped = {}
        for item in filtered:
            grouped.setdefault(item["string_type"], []).append(item)
        self.type_count.config(text=f"{len(grouped)} types")
        if not grouped:
            tk.Label(self.scroll_frame, text="No strings found.", font=("Segoe UI", 11),
                     bg=self.colour("white", "#FFFFFF"), fg=self.colour("muted", "#93898B")).pack(pady=60)
        for string_type in sorted(grouped, key=str.casefold):
            entries = grouped[string_type]
            section = tk.Frame(self.scroll_frame, bg=self.colour("white", "#FFFFFF"))
            section.pack(fill="x", padx=18, pady=6)
            expanded = string_type in self.expanded_types or bool(query)
            header = tk.Frame(section, bg=self.colour("pink_light", "#F9F0F2"), cursor="hand2")
            header.pack(fill="x")
            tk.Label(header, text=f"{'▼' if expanded else '▶'}   {string_type}",
                     font=("Segoe UI", 11, "bold"), bg=self.colour("pink_light", "#F9F0F2"),
                     fg=self.colour("burgundy", "#702D40"), padx=15, pady=14).pack(side="left")
            tk.Label(header, text=f"{len(entries)} variants", font=("Segoe UI", 9),
                     bg=self.colour("pink_light", "#F9F0F2"), fg=self.colour("muted", "#93898B"),
                     padx=15).pack(side="right")
            header.bind("<Button-1>", lambda e, name=string_type: self.toggle_type(name))
            for child in header.winfo_children():
                child.bind("<Button-1>", lambda e, name=string_type: self.toggle_type(name))
            if expanded:
                details = tk.Frame(section, bg=self.colour("white", "#FFFFFF"))
                details.pack(fill="x", padx=12, pady=8)
                for record in sorted(entries, key=lambda x: (x["material"].casefold(), x["colour"].casefold())):
                    self.create_item_row(details, record)
        self.create_summary_cards()

    def create_summary_cards(self):
        for widget in self.summary_frame.winfo_children():
            widget.destroy()
        types = len({x["string_type"].casefold() for x in self.items})
        variants = len(self.items)
        total_metres = sum(x["metres"] for x in self.items)
        total_value = sum(x["metres"] * x["cost_per_metre"] for x in self.items)
        for title, value in [("String Types", types), ("Variants", variants),
                             ("Total Length", f"{total_metres:,.2f} m"),
                             ("Inventory Value", self.money(total_value))]:
            card = tk.Frame(self.summary_frame, bg=self.colour("white", "#FFFFFF"),
                            highlightbackground=self.colour("border", "#EAE1E3"), highlightthickness=1)
            card.pack(side="left", fill="both", expand=True, padx=(0, 8))
            tk.Label(card, text=title, font=("Segoe UI", 9, "bold"),
                     bg=self.colour("white", "#FFFFFF"), fg=self.colour("muted", "#93898B")
                     ).pack(anchor="w", padx=13, pady=(12, 5))
            tk.Label(card, text=str(value), font=("Segoe UI", 16, "bold"),
                     bg=self.colour("white", "#FFFFFF"), fg=self.colour("burgundy", "#702D40")
                     ).pack(anchor="w", padx=13, pady=(0, 12))

    def create_item_row(self, parent, item):
        white = self.colour("white", "#FFFFFF")
        row = tk.Frame(parent, bg=white, highlightbackground=self.colour("border", "#EAE1E3"), highlightthickness=1)
        row.pack(fill="x", pady=4)
        info = tk.Frame(row, bg=white)
        info.pack(side="left", fill="x", expand=True, padx=12, pady=9)
        tk.Label(info, text=f"{item['material']} • {item['colour']}", font=("Segoe UI", 10, "bold"),
                 bg=white, fg=self.colour("text", "#30292B")).pack(anchor="w")
        extra = f" • {item['thickness']}" if item["thickness"] else ""
        tk.Label(info, text=f"{item['metres']:,.2f} m{extra}  |  {self.money(item['cost_per_metre'])} per metre",
                 font=("Segoe UI", 8), bg=white, fg=self.colour("muted", "#93898B")).pack(anchor="w", pady=(3, 0))
        value = item["metres"] * item["cost_per_metre"]
        tk.Label(row, text=self.money(value), font=("Segoe UI", 10, "bold"), bg=white,
                 fg=self.colour("burgundy", "#702D40")).pack(side="left", padx=10)
        actions = tk.Frame(row, bg=white)
        actions.pack(side="right", padx=8)
        tk.Button(actions, text="Edit", command=lambda selected=item: self.open_edit_dialog(selected),
                  font=("Segoe UI", 8, "bold"), bg=self.colour("pink_light", "#F9F0F2"),
                  fg=self.colour("burgundy", "#702D40"), relief="flat", cursor="hand2", padx=9, pady=5).pack(side="left", padx=3)
        tk.Button(actions, text="Delete", command=lambda selected=item: self.delete_item(selected),
                  font=("Segoe UI", 8, "bold"), bg="#F5E8E8", fg="#9B3434",
                  relief="flat", cursor="hand2", padx=9, pady=5).pack(side="left", padx=3)

    def toggle_type(self, name):
        if name in self.expanded_types:
            self.expanded_types.remove(name)
        else:
            self.expanded_types.add(name)
        self.refresh_list()
