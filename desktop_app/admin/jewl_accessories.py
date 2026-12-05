import tkinter as tk
from tkinter import ttk, messagebox
from decimal import Decimal, InvalidOperation
from database import connect_db


class JewelleryAccessoriesPage:
    DEFAULT_TYPES = ("Clasp", "Magnet", "Ring", "Base Leather")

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
        bg = self.colour("background", "#F7F5F5")
        white = self.colour("white", "#FFFFFF")
        self.main = tk.Frame(self.parent, bg=bg)
        self.main.pack(fill="both", expand=True)

        heading = tk.Frame(self.main, bg=bg)
        heading.pack(fill="x", pady=(0, 18))
        tk.Label(heading, text="Jewellery Accessories Inventory",
                 font=("Segoe UI", 22, "bold"), bg=bg,
                 fg=self.colour("text", "#292526")).pack(anchor="w")
        tk.Label(heading,
                 text="Manage accessory types, materials, colours and stock.",
                 font=("Segoe UI", 10), bg=bg,
                 fg=self.colour("muted", "#898181")).pack(anchor="w", pady=(5, 0))

        self.summary_frame = tk.Frame(self.main, bg=bg)
        self.summary_frame.pack(fill="x", pady=(0, 18))

        toolbar = tk.Frame(self.main, bg=bg)
        toolbar.pack(fill="x", pady=(0, 15))
        self.search_var = tk.StringVar()
        self.search = ttk.Entry(toolbar, textvariable=self.search_var,
                                font=("Segoe UI", 10))
        self.search.pack(side="left", fill="x", expand=True, ipady=8)
        self.search.insert(0, "Search jewellery accessories...")
        self.search.bind("<FocusIn>", self.clear_placeholder)
        self.search.bind("<KeyRelease>", lambda event: self.refresh_list())
        tk.Button(toolbar, text="+ Add Jewellery Accessory", command=self.open_add_dialog,
                  font=("Segoe UI", 10, "bold"),
                  bg=self.colour("burgundy", "#702D40"), fg="white",
                  activebackground=self.colour("burgundy_dark", "#542130"),
                  relief="flat", cursor="hand2", padx=20, pady=10
                  ).pack(side="right", padx=(12, 0))

        self.list_container = tk.Frame(
            self.main, bg=white,
            highlightbackground=self.colour("border", "#E5DEDC"),
            highlightthickness=1)
        self.list_container.pack(fill="both", expand=True)
        titlebar = tk.Frame(self.list_container, bg=white)
        titlebar.pack(fill="x", padx=20, pady=16)
        tk.Label(titlebar, text="Jewellery Accessory Types",
                 font=("Segoe UI", 13, "bold"), bg=white,
                 fg=self.colour("text", "#292526")).pack(side="left")
        self.type_count = tk.Label(titlebar, text="0 types",
                                   font=("Segoe UI", 9), bg=white,
                                   fg=self.colour("muted", "#898181"))
        self.type_count.pack(side="right")

        self.canvas = tk.Canvas(self.list_container, bg=white,
                                highlightthickness=0)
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
                        SELECT ii.item_id, ad.accessory_type, ad.material,
                               ad.colour, ad.size, ad.specification,
                               ii.quantity, ii.unit, ii.unit_cost
                        FROM inventory_items ii
                        JOIN jewellery_accessory_details ad ON ad.item_id = ii.item_id
                        WHERE ii.category = 'jewellery_accessory'
                        ORDER BY LOWER(ad.accessory_type),
                                 LOWER(COALESCE(ad.material, '')),
                                 LOWER(COALESCE(ad.colour, ''))
                    """)
                    rows = cur.fetchall()
            self.items = [{
                "item_id": r[0], "accessory_type": r[1],
                "material": r[2] or "", "colour": r[3] or "",
                "size": r[4] or "", "specification": r[5] or "",
                "quantity": float(r[6] or 0), "unit": r[7] or "pieces",
                "unit_cost": float(r[8] or 0)
            } for r in rows]
            self.refresh_list()
        except Exception as exc:
            messagebox.showerror("Database Error",
                                 f"Could not load jewellery accessories:\n\n{exc}",
                                 parent=self.main.winfo_toplevel())

    def accessory_types(self):
        values = set(self.DEFAULT_TYPES)
        with connect_db() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT DISTINCT accessory_type
                    FROM jewellery_accessory_details
                    WHERE accessory_type IS NOT NULL
                """)
                values.update(r[0] for r in cur.fetchall() if r[0])
        return sorted(values, key=str.casefold)

    def open_add_dialog(self):
        self.open_form()

    def open_edit_dialog(self, item):
        self.open_form(item)

    def open_form(self, item=None):
        editing = item is not None
        dialog = tk.Toplevel(self.main)
        dialog.title("Edit Jewellery Accessory" if editing else "Add Jewellery Accessory")
        dialog.geometry("570x760")
        dialog.minsize(520, 620)
        white = self.colour("white", "#FFFFFF")
        burgundy = self.colour("burgundy", "#702D40")
        dialog.configure(bg=white)
        dialog.transient(self.main.winfo_toplevel())
        dialog.grab_set()

        tk.Label(dialog, text="Edit Jewellery Accessory" if editing else "Add Jewellery Accessory",
                 font=("Segoe UI", 19, "bold"), bg=white, fg=burgundy
                 ).pack(anchor="w", padx=28, pady=(20, 4))
        tk.Label(dialog, text="Choose a type and enter the accessory details.",
                 font=("Segoe UI", 9), bg=white,
                 fg=self.colour("muted", "#898181")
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
                     bg=white, fg=self.colour("text", "#292526")
                     ).pack(anchor="w", pady=(0 if first else 12, 5))

        def entry(value=""):
            w = ttk.Entry(form, font=("Segoe UI", 10))
            w.pack(fill="x", ipady=6)
            if value not in (None, ""):
                w.insert(0, str(value))
            return w

        label("Jewellery Accessory Type", True)
        type_var = tk.StringVar(value=item["accessory_type"] if editing
                                else self.DEFAULT_TYPES[0])
        combo = ttk.Combobox(form, textvariable=type_var, state="readonly",
                             values=self.accessory_types(),
                             font=("Segoe UI", 10))
        combo.pack(fill="x", ipady=5)

        new_row = tk.Frame(form, bg=white)
        new_row.pack(fill="x", pady=(5, 0))
        new_type = tk.StringVar()
        new_entry = ttk.Entry(new_row, textvariable=new_type,
                              font=("Segoe UI", 10))
        new_entry.pack(side="left", fill="x", expand=True, ipady=5)

        def add_type():
            name = new_type.get().strip()
            if not name:
                messagebox.showwarning("Missing Type",
                                       "Enter a new accessory type.",
                                       parent=dialog)
                return
            current = list(combo["values"])
            match = next((v for v in current
                          if v.casefold() == name.casefold()), None)
            if match:
                type_var.set(match)
            else:
                combo.configure(values=current + [name])
                type_var.set(name)
            new_type.set("")

        tk.Button(new_row, text="+ Add New Type", command=add_type,
                  font=("Segoe UI", 8, "bold"),
                  bg=self.colour("pink_light", "#F9E7ED"), fg=burgundy,
                  relief="flat", cursor="hand2", padx=10, pady=7
                  ).pack(side="right", padx=(8, 0))

        label("Material")
        material = entry(item["material"] if editing else "")
        label("Colour")
        colour = entry(item["colour"] if editing else "")
        label("Size")
        size = entry(item["size"] if editing else "")
        label("Specification")
        specification = entry(item["specification"] if editing else "")
        label("Quantity")
        quantity = entry(item["quantity"] if editing else "")
        label("Unit")
        unit_var = tk.StringVar(value=item["unit"] if editing else "pieces")
        unit = ttk.Combobox(form, textvariable=unit_var,
                            values=("pieces", "packs", "sets", "metres", "pairs"),
                            font=("Segoe UI", 10))
        unit.pack(fill="x", ipady=5)
        label("Unit Cost (Rs per unit)")
        cost = entry(item["unit_cost"] if editing else "")

        def save():
            kind = type_var.get().strip()
            mat = material.get().strip() or None
            col = colour.get().strip() or None
            sz = size.get().strip() or None
            spec = specification.get().strip() or None
            unit_name = unit_var.get().strip() or "pieces"
            if not kind:
                messagebox.showwarning("Missing Type",
                                       "Select an accessory type.", parent=dialog)
                return
            try:
                qty = Decimal(quantity.get().strip())
                price = Decimal(cost.get().strip())
                if qty < 0 or price < 0:
                    raise InvalidOperation
            except (InvalidOperation, ValueError):
                messagebox.showerror(
                    "Invalid Values",
                    "Quantity and unit cost must be valid non-negative numbers.",
                    parent=dialog)
                return
            try:
                with connect_db() as conn:
                    with conn.cursor() as cur:
                        cur.execute("""
                            SELECT ii.item_id
                            FROM inventory_items ii
                            JOIN jewellery_accessory_details ad ON ad.item_id = ii.item_id
                            WHERE ii.category = 'jewellery_accessory'
                              AND LOWER(ad.accessory_type) = LOWER(%s)
                              AND LOWER(COALESCE(ad.material,'')) = LOWER(COALESCE(%s,''))
                              AND LOWER(COALESCE(ad.colour,'')) = LOWER(COALESCE(%s,''))
                              AND LOWER(COALESCE(ad.size,'')) = LOWER(COALESCE(%s,''))
                              AND LOWER(COALESCE(ad.specification,'')) = LOWER(COALESCE(%s,''))
                              AND (%s::integer IS NULL OR ii.item_id <> %s)
                        """, (kind, mat, col, sz, spec,
                              item["item_id"] if editing else None,
                              item["item_id"] if editing else None))
                        if cur.fetchone():
                            messagebox.showwarning(
                                "Duplicate Accessory",
                                "An accessory with these details already exists.",
                                parent=dialog)
                            return
                        if editing:
                            diff = qty - Decimal(str(item["quantity"]))
                            cur.execute("""
                                UPDATE inventory_items
                                SET item_name=%s, quantity=%s, unit=%s,
                                    unit_cost=%s, updated_at=CURRENT_TIMESTAMP
                                WHERE item_id=%s AND category='jewellery_accessory'
                            """, (kind, qty, unit_name, price, item["item_id"]))
                            cur.execute("""
                                UPDATE jewellery_accessory_details
                                SET accessory_type=%s, material=%s, colour=%s,
                                    size=%s, specification=%s
                                WHERE item_id=%s
                            """, (kind, mat, col, sz, spec, item["item_id"]))
                            if diff:
                                cur.execute("""
                                    INSERT INTO stock_transactions
                                        (item_id,user_id,movement_type,quantity,unit_cost,notes)
                                    VALUES (%s,NULL,'adjustment',%s,%s,%s)
                                """, (item["item_id"], abs(diff), price,
                                      "Jewellery accessory stock adjusted by editing item."))
                        else:
                            cur.execute("""
                                INSERT INTO inventory_items
                                    (category,item_name,quantity,unit,unit_cost)
                                VALUES ('jewellery_accessory',%s,%s,%s,%s)
                                RETURNING item_id
                            """, (kind, qty, unit_name, price))
                            new_id = cur.fetchone()[0]
                            cur.execute("""
                                INSERT INTO jewellery_accessory_details
                                    (item_id,accessory_type,material,colour,size,specification)
                                VALUES (%s,%s,%s,%s,%s,%s)
                            """, (new_id, kind, mat, col, sz, spec))
                            if qty > 0:
                                cur.execute("""
                                    INSERT INTO stock_transactions
                                        (item_id,user_id,movement_type,quantity,unit_cost,notes)
                                    VALUES (%s,NULL,'stock_in',%s,%s,%s)
                                """, (new_id, qty, price,
                                      "Initial jewellery accessory stock recorded."))
                dialog.destroy()
                self.load_items()
                messagebox.showinfo("Success",
                    "Jewellery accessory updated successfully." if editing
                    else "Jewellery accessory saved successfully!",
                    parent=self.main.winfo_toplevel())
            except Exception as exc:
                messagebox.showerror("Database Error",
                    f"Could not save jewellery accessory:\n\n{exc}", parent=dialog)

        tk.Button(dialog, text="SAVE CHANGES" if editing else "SAVE JEWELLERY ACCESSORY",
                  command=save, font=("Segoe UI", 10, "bold"),
                  bg=burgundy, fg="white",
                  activebackground=self.colour("burgundy_dark", "#542130"),
                  relief="flat", cursor="hand2", pady=11
                  ).pack(fill="x", padx=28, pady=14)

    def delete_item(self, item):
        name = " ".join(x for x in (item["accessory_type"], item["material"],
                                    item["colour"], item["size"]) if x)
        if not messagebox.askyesno("Delete Jewellery Accessory",
                f"Delete {name}?\n\nThis cannot be undone.",
                parent=self.main.winfo_toplevel()):
            return
        try:
            with connect_db() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        DELETE FROM inventory_items
                        WHERE item_id=%s AND category='jewellery_accessory'
                    """, (item["item_id"],))
            self.load_items()
        except Exception as exc:
            messagebox.showerror("Cannot Delete",
                "The record may have transaction history and cannot be deleted.\n\n"
                f"{exc}", parent=self.main.winfo_toplevel())

    def clear_placeholder(self, event):
        if self.search_var.get() == "Search jewellery accessories...":
            self.search_var.set("")

    def refresh_list(self):
        for w in self.scroll_frame.winfo_children():
            w.destroy()
        q = self.search_var.get().strip().casefold()
        if q == "search jewellery accessories...":
            q = ""
        found = [i for i in self.items if any(
            q in str(i[k]).casefold() for k in
            ("accessory_type", "material", "colour", "size", "specification"))]
        groups = {}
        for i in found:
            groups.setdefault(i["accessory_type"], []).append(i)
        self.type_count.config(text=f"{len(groups)} types")
        if not groups:
            tk.Label(self.scroll_frame, text="No jewellery accessories found.",
                     font=("Segoe UI", 11),
                     bg=self.colour("white", "#FFFFFF"),
                     fg=self.colour("muted", "#898181")).pack(pady=60)
        for kind in sorted(groups, key=str.casefold):
            entries = groups[kind]
            section = tk.Frame(self.scroll_frame,
                               bg=self.colour("white", "#FFFFFF"))
            section.pack(fill="x", padx=18, pady=6)
            expanded = kind in self.expanded_types or bool(q)
            header = tk.Frame(section,
                              bg=self.colour("pink_light", "#F9E7ED"),
                              cursor="hand2")
            header.pack(fill="x")
            tk.Label(header, text=f"{'▼' if expanded else '▶'}   {kind}",
                     font=("Segoe UI", 11, "bold"),
                     bg=self.colour("pink_light", "#F9E7ED"),
                     fg=self.colour("burgundy", "#702D40"),
                     padx=15, pady=14).pack(side="left")
            tk.Label(header, text=f"{len(entries)} items",
                     font=("Segoe UI", 9),
                     bg=self.colour("pink_light", "#F9E7ED"),
                     fg=self.colour("muted", "#898181"),
                     padx=15).pack(side="right")
            header.bind("<Button-1>",
                        lambda e, name=kind: self.toggle_type(name))
            for child in header.winfo_children():
                child.bind("<Button-1>",
                           lambda e, name=kind: self.toggle_type(name))
            if expanded:
                details = tk.Frame(section,
                                   bg=self.colour("white", "#FFFFFF"))
                details.pack(fill="x", padx=12, pady=8)
                for record in sorted(entries, key=lambda x: (
                    x["material"].casefold(), x["colour"].casefold(),
                    x["size"].casefold())):
                    self.create_item_row(details, record)
        self.create_summary_cards()

    def create_summary_cards(self):
        for w in self.summary_frame.winfo_children():
            w.destroy()
        total_types = len({i["accessory_type"].casefold() for i in self.items})
        quantity = sum(i["quantity"] for i in self.items)
        value = sum(i["quantity"] * i["unit_cost"] for i in self.items)
        cards = [("Jewellery Jewellery Accessory Types", total_types),
                 ("Item Variants", len(self.items)),
                 ("Total Quantity", f"{quantity:,.2f}"),
                 ("Inventory Value", self.money(value))]
        for title, val in cards:
            card = tk.Frame(self.summary_frame,
                bg=self.colour("white", "#FFFFFF"),
                highlightbackground=self.colour("border", "#E5DEDC"),
                highlightthickness=1)
            card.pack(side="left", fill="both", expand=True, padx=(0, 8))
            tk.Label(card, text=title, font=("Segoe UI", 9, "bold"),
                bg=self.colour("white", "#FFFFFF"),
                fg=self.colour("muted", "#898181")).pack(
                    anchor="w", padx=13, pady=(12, 5))
            tk.Label(card, text=str(val), font=("Segoe UI", 16, "bold"),
                bg=self.colour("white", "#FFFFFF"),
                fg=self.colour("burgundy", "#702D40")).pack(
                    anchor="w", padx=13, pady=(0, 12))

    def create_item_row(self, parent, item):
        white = self.colour("white", "#FFFFFF")
        row = tk.Frame(parent, bg=white,
            highlightbackground=self.colour("border", "#E5DEDC"),
            highlightthickness=1)
        row.pack(fill="x", pady=4)
        info = tk.Frame(row, bg=white)
        info.pack(side="left", fill="x", expand=True, padx=12, pady=9)
        title = " • ".join(x for x in (
            item["material"], item["colour"], item["size"]) if x)
        tk.Label(info, text=title or item["accessory_type"],
            font=("Segoe UI", 10, "bold"), bg=white,
            fg=self.colour("text", "#292526")).pack(anchor="w")
        tk.Label(info, text=(
            f"{item['quantity']:,.2f} {item['unit']}  •  "
            f"{self.money(item['unit_cost'])} per {item['unit']}  •  "
            f"{item['specification'] or 'No additional specification'}"),
            font=("Segoe UI", 8), bg=white,
            fg=self.colour("muted", "#898181"),
            wraplength=560, justify="left").pack(anchor="w", pady=(3, 0))
        value = item["quantity"] * item["unit_cost"]
        tk.Label(row, text=self.money(value), font=("Segoe UI", 10, "bold"),
            bg=white, fg=self.colour("burgundy", "#702D40")).pack(
                side="left", padx=10)
        actions = tk.Frame(row, bg=white)
        actions.pack(side="right", padx=8)
        tk.Button(actions, text="Edit",
            command=lambda x=item: self.open_edit_dialog(x),
            font=("Segoe UI", 8, "bold"),
            bg=self.colour("pink_light", "#F9E7ED"),
            fg=self.colour("burgundy", "#702D40"),
            relief="flat", cursor="hand2", padx=9, pady=5).pack(
                side="left", padx=3)
        tk.Button(actions, text="Delete",
            command=lambda x=item: self.delete_item(x),
            font=("Segoe UI", 8, "bold"), bg="#F5E8E8",
            fg="#9B3434", relief="flat", cursor="hand2",
            padx=9, pady=5).pack(side="left", padx=3)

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
