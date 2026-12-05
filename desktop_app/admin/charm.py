import tkinter as tk
from tkinter import ttk, messagebox
from decimal import Decimal, InvalidOperation
from database import connect_db


class CharmPage:
    """Jewellery charms inventory, kept separate from Crochet inventory."""

    DEFAULT_TYPES = ("Letter", "Flower", "Heart", "Star", "Animal", "Symbol", "Other")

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
        tk.Label(heading, text="Charms Inventory", font=("Segoe UI", 22, "bold"),
                 bg=bg, fg=self.colour("text", "#292526")).pack(anchor="w")
        tk.Label(heading, text="Manage charm designs, materials, colours and stock.",
                 font=("Segoe UI", 10), bg=bg,
                 fg=self.colour("muted", "#898181")).pack(anchor="w", pady=(5, 0))
        self.summary_frame = tk.Frame(self.main, bg=bg)
        self.summary_frame.pack(fill="x", pady=(0, 18))
        toolbar = tk.Frame(self.main, bg=bg)
        toolbar.pack(fill="x", pady=(0, 15))
        self.search_var = tk.StringVar()
        self.search = ttk.Entry(toolbar, textvariable=self.search_var, font=("Segoe UI", 10))
        self.search.pack(side="left", fill="x", expand=True, ipady=8)
        self.search.insert(0, "Search charms...")
        self.search.bind("<FocusIn>", self.clear_placeholder)
        self.search.bind("<KeyRelease>", lambda event: self.refresh_list())
        tk.Button(toolbar, text="+ Add Charm", command=self.open_add_dialog,
                  font=("Segoe UI", 10, "bold"), bg=self.colour("burgundy", "#702D40"),
                  fg="white", activebackground=self.colour("burgundy_dark", "#542130"),
                  relief="flat", cursor="hand2", padx=20, pady=10).pack(side="right", padx=(12, 0))
        self.list_container = tk.Frame(self.main, bg=white,
            highlightbackground=self.colour("border", "#E5DEDC"), highlightthickness=1)
        self.list_container.pack(fill="both", expand=True)
        titlebar = tk.Frame(self.list_container, bg=white)
        titlebar.pack(fill="x", padx=20, pady=16)
        tk.Label(titlebar, text="Charm Types", font=("Segoe UI", 13, "bold"),
                 bg=white, fg=self.colour("text", "#292526")).pack(side="left")
        self.type_count = tk.Label(titlebar, text="0 types", font=("Segoe UI", 9),
                 bg=white, fg=self.colour("muted", "#898181"))
        self.type_count.pack(side="right")
        self.canvas = tk.Canvas(self.list_container, bg=white, highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.list_container, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scroll_frame = tk.Frame(self.canvas, bg=white)
        self.canvas_window = self.canvas.create_window((0, 0), window=self.scroll_frame, anchor="nw")
        self.scroll_frame.bind("<Configure>", self.update_scroll_region)
        self.canvas.bind("<Configure>", self.resize_scroll_frame)

    def load_items(self):
        try:
            with connect_db() as conn:
                with conn.cursor() as cur:
                    cur.execute("""SELECT ii.item_id, cd.charm_type, cd.charm_name,
                        cd.design, cd.material, cd.colour, cd.size, cd.specification,
                        ii.quantity, ii.unit, ii.unit_cost
                        FROM inventory_items ii JOIN charm_details cd ON cd.item_id=ii.item_id
                        WHERE ii.category='charm'
                        ORDER BY LOWER(cd.charm_type), LOWER(cd.charm_name), LOWER(COALESCE(cd.colour,''))""")
                    rows = cur.fetchall()
            keys = ("item_id", "charm_type", "charm_name", "design", "material", "colour",
                    "size", "specification", "quantity", "unit", "unit_cost")
            self.items = [dict(zip(keys, row)) for row in rows]
            for item in self.items:
                item["quantity"] = float(item["quantity"] or 0)
                item["unit_cost"] = float(item["unit_cost"] or 0)
            self.refresh_list()
        except Exception as exc:
            messagebox.showerror("Database Error", f"Could not load charms:\n\n{exc}", parent=self.main.winfo_toplevel())

    def charm_types(self):
        values = set(self.DEFAULT_TYPES)
        with connect_db() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT DISTINCT charm_type FROM charm_details WHERE charm_type IS NOT NULL")
                values.update(r[0] for r in cur.fetchall() if r[0])
        return sorted(values, key=str.casefold)

    def open_add_dialog(self): self.open_form()
    def open_edit_dialog(self, item): self.open_form(item)

    def open_form(self, item=None):
        editing = item is not None
        dialog = tk.Toplevel(self.main)
        dialog.title("Edit Charm" if editing else "Add Charm")
        dialog.geometry("570x790")
        dialog.minsize(520, 650)
        white = self.colour("white", "#FFFFFF")
        burgundy = self.colour("burgundy", "#702D40")
        dialog.configure(bg=white)
        dialog.transient(self.main.winfo_toplevel())
        dialog.grab_set()
        tk.Label(dialog, text="Edit Charm" if editing else "Add Charm", font=("Segoe UI", 19, "bold"),
                 bg=white, fg=burgundy).pack(anchor="w", padx=28, pady=(20, 4))
        body = tk.Frame(dialog, bg=white); body.pack(fill="both", expand=True, padx=28)
        canvas = tk.Canvas(body, bg=white, highlightthickness=0)
        scroll = ttk.Scrollbar(body, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scroll.set); scroll.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        form = tk.Frame(canvas, bg=white); win = canvas.create_window((0, 0), window=form, anchor="nw")
        form.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(win, width=e.width))
        def label(text):
            tk.Label(form, text=text, font=("Segoe UI", 9, "bold"), bg=white,
                     fg=self.colour("text", "#292526")).pack(anchor="w", pady=(12, 5))
        def entry(value=""):
            w=ttk.Entry(form, font=("Segoe UI",10)); w.pack(fill="x", ipady=6)
            if value not in (None, ""): w.insert(0, str(value))
            return w
        label("Charm Type")
        type_var=tk.StringVar(value=item["charm_type"] if editing else self.DEFAULT_TYPES[0])
        type_box=ttk.Combobox(form,textvariable=type_var,values=self.charm_types(),font=("Segoe UI",10)); type_box.pack(fill="x",ipady=5)
        new_type=tk.StringVar(); row=tk.Frame(form,bg=white); row.pack(fill="x",pady=(5,0))
        ttk.Entry(row,textvariable=new_type).pack(side="left",fill="x",expand=True,ipady=5)
        def add_type():
            name=new_type.get().strip()
            if not name: return messagebox.showwarning("Missing Type","Enter a charm type.",parent=dialog)
            vals=list(type_box["values"]); existing=next((v for v in vals if v.casefold()==name.casefold()),None)
            if not existing: vals.append(name); type_box.configure(values=vals); existing=name
            type_var.set(existing); new_type.set("")
        tk.Button(row,text="+ Add New Type",command=add_type,bg=self.colour("pink_light","#F9E7ED"),fg=burgundy,relief="flat").pack(side="right",padx=(8,0),ipady=5)
        fields={}
        for key,title in (("charm_name","Charm Name"),("design","Design / Description"),("material","Material"),("colour","Colour"),("size","Size"),("specification","Specification"),("quantity","Quantity"),("unit","Unit"),("unit_cost","Unit Cost (Rs per unit)")):
            label(title)
            if key=="unit":
                var=tk.StringVar(value=item["unit"] if editing else "pieces")
                w=ttk.Combobox(form,textvariable=var,values=("pieces","packs","sets","pairs"),font=("Segoe UI",10)); w.pack(fill="x",ipady=5); fields[key]=var
            else: fields[key]=entry(item.get(key,"") if editing else "")
        def save():
            kind=type_var.get().strip(); name=fields["charm_name"].get().strip()
            if not kind or not name: return messagebox.showwarning("Missing Details","Charm type and charm name are required.",parent=dialog)
            try:
                qty = Decimal(fields["quantity"].get().strip())
                cost = Decimal(fields["unit_cost"].get().strip())
                if not qty.is_finite() or not cost.is_finite() or qty < 0 or cost < 0:
                    raise InvalidOperation
            except (InvalidOperation,ValueError):
                return messagebox.showerror("Invalid Values","Quantity and unit cost must be valid non-negative numbers.",parent=dialog)
            values={k:(v.get().strip() if k!="unit" else v.get().strip() or "pieces") for k,v in fields.items() if k not in ("quantity","unit_cost")}
            values["quantity"]=qty; values["unit_cost"]=cost
            try:
                with connect_db() as conn:
                    with conn.cursor() as cur:
                        cur.execute("""SELECT ii.item_id FROM inventory_items ii JOIN charm_details cd ON cd.item_id=ii.item_id
                            WHERE ii.category='charm' AND LOWER(cd.charm_type)=LOWER(%s) AND LOWER(cd.charm_name)=LOWER(%s)
                            AND LOWER(COALESCE(cd.design,''))=LOWER(COALESCE(%s,'')) AND LOWER(COALESCE(cd.material,''))=LOWER(COALESCE(%s,''))
                            AND LOWER(COALESCE(cd.colour,''))=LOWER(COALESCE(%s,'')) AND LOWER(COALESCE(cd.size,''))=LOWER(COALESCE(%s,''))
                            AND (%s::integer IS NULL OR ii.item_id<>%s)""",
                            (kind,name,values["design"] or None,values["material"] or None,values["colour"] or None,values["size"] or None,item["item_id"] if editing else None,item["item_id"] if editing else None))
                        if cur.fetchone(): return messagebox.showwarning("Duplicate Charm","This charm already exists.",parent=dialog)
                        if editing:
                            old_qty = Decimal(str(item["quantity"]))
                            old_unit = item["unit"]
                            new_unit = values["unit"]
                            unit_changed = new_unit != old_unit
                            diff = qty - old_qty

                            if unit_changed:
                                confirm = messagebox.askyesno(
                                    "Confirm Unit Change",
                                    f"Change the unit from '{old_unit}' to '{new_unit}'?\\n\\n"
                                    f"The existing stock of {old_qty} {old_unit} will be replaced "
                                    f"with {qty} {new_unit}. This is not an automatic conversion. "
                                    "Separate stock-out and stock-in records will be created.",
                                    parent=dialog
                                )
                                if not confirm:
                                    return

                            cur.execute(
                                """UPDATE inventory_items
                                   SET item_name=%s, quantity=%s, unit=%s, unit_cost=%s,
                                       updated_at=CURRENT_TIMESTAMP
                                   WHERE item_id=%s AND category='charm'""",
                                (name, qty, new_unit, cost, item["item_id"])
                            )
                            cur.execute(
                                """UPDATE charm_details
                                   SET charm_type=%s, charm_name=%s, design=%s, material=%s,
                                       colour=%s, size=%s, specification=%s
                                   WHERE item_id=%s""",
                                (kind, name, values["design"] or None, values["material"] or None,
                                 values["colour"] or None, values["size"] or None,
                                 values["specification"] or None, item["item_id"])
                            )

                            if unit_changed:
                                if old_qty > 0:
                                    cur.execute(
                                        """INSERT INTO stock_transactions
                                           (item_id, user_id, movement_type, quantity, unit_cost, notes, unit)
                                           VALUES (%s, NULL, 'stock_out', %s, %s, %s, %s)""",
                                        (item["item_id"], old_qty, item["unit_cost"],
                                         f"Unit changed: previous stock removed ({old_unit}).",
                                         old_unit)
                                    )
                                if qty > 0:
                                    cur.execute(
                                        """INSERT INTO stock_transactions
                                           (item_id, user_id, movement_type, quantity, unit_cost, notes, unit)
                                           VALUES (%s, NULL, 'stock_in', %s, %s, %s, %s)""",
                                        (item["item_id"], qty, cost,
                                         f"Unit changed: new stock quantity recorded ({new_unit}).",
                                         new_unit)
                                    )
                            elif diff != 0:
                                direction = "increased" if diff > 0 else "decreased"
                                cur.execute(
                                    """INSERT INTO stock_transactions
                                       (item_id, user_id, movement_type, quantity, unit_cost, notes, unit)
                                       VALUES (%s, NULL, 'adjustment', %s, %s, %s, %s)""",
                                    (item["item_id"], abs(diff), cost,
                                     f"Charm stock {direction} from {old_qty} to {qty} {new_unit}.",
                                     new_unit)
                                )
                        else:
                            cur.execute("INSERT INTO inventory_items (category,item_name,quantity,unit,unit_cost) VALUES ('charm',%s,%s,%s,%s) RETURNING item_id",(name,qty,values["unit"],cost)); new_id=cur.fetchone()[0]
                            cur.execute("""INSERT INTO charm_details (item_id,charm_type,charm_name,design,material,colour,size,specification) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                                (new_id,kind,name,values["design"] or None,values["material"] or None,values["colour"] or None,values["size"] or None,values["specification"] or None))
                            if qty > 0:
                                cur.execute(
                                    """INSERT INTO stock_transactions
                                       (item_id, user_id, movement_type, quantity, unit_cost, notes, unit)
                                       VALUES (%s, NULL, 'stock_in', %s, %s, %s, %s)""",
                                    (new_id, qty, cost, "Initial jewellery charm stock recorded.", values["unit"])
                                )
                dialog.destroy(); self.load_items()
                messagebox.showinfo("Success","Charm updated successfully." if editing else "Charm saved successfully!",parent=self.main.winfo_toplevel())
            except Exception as exc: messagebox.showerror("Database Error",f"Could not save charm:\n\n{exc}",parent=dialog)
        tk.Button(dialog,text="SAVE CHANGES" if editing else "SAVE CHARM",command=save,font=("Segoe UI",10,"bold"),bg=burgundy,fg="white",relief="flat",pady=11).pack(fill="x",padx=28,pady=14)

    def delete_item(self,item):
        name=f"{item['charm_name']} ({item['charm_type']})"
        if not messagebox.askyesno("Delete Charm",f"Delete {name}?\n\nThis cannot be undone.",parent=self.main.winfo_toplevel()): return
        try:
            with connect_db() as conn:
                with conn.cursor() as cur: cur.execute("DELETE FROM inventory_items WHERE item_id=%s AND category='charm'",(item["item_id"],))
            self.load_items()
        except Exception as exc: messagebox.showerror("Cannot Delete",f"The record may have transaction history and cannot be deleted.\n\n{exc}",parent=self.main.winfo_toplevel())

    def clear_placeholder(self,event):
        if self.search_var.get()=="Search charms...": self.search_var.set("")

    def refresh_list(self):
        for w in self.scroll_frame.winfo_children(): w.destroy()
        q=self.search_var.get().strip().casefold()
        if q=="search charms...": q=""
        found=[i for i in self.items if any(q in str(i.get(k) or "").casefold() for k in ("charm_type","charm_name","design","material","colour","size","specification"))]
        groups={}
        for i in found: groups.setdefault(i["charm_type"],[]).append(i)
        self.type_count.config(text=f"{len(groups)} types")
        if not groups: tk.Label(self.scroll_frame,text="No charms found.",font=("Segoe UI",11),bg=self.colour("white","#FFFFFF"),fg=self.colour("muted","#898181")).pack(pady=60)
        for kind,entries in sorted(groups.items(),key=lambda x:x[0].casefold()):
            section=tk.Frame(self.scroll_frame,bg=self.colour("white","#FFFFFF")); section.pack(fill="x",padx=18,pady=6)
            expanded=kind in self.expanded_types or bool(q)
            header=tk.Frame(section,bg=self.colour("pink_light","#F9E7ED"),cursor="hand2"); header.pack(fill="x")
            tk.Label(header,text=f"{'▼' if expanded else '▶'}   {kind}",font=("Segoe UI",11,"bold"),bg=self.colour("pink_light","#F9E7ED"),fg=self.colour("burgundy","#702D40"),padx=15,pady=14).pack(side="left")
            tk.Label(header,text=f"{len(entries)} items",font=("Segoe UI",9),bg=self.colour("pink_light","#F9E7ED"),fg=self.colour("muted","#898181"),padx=15).pack(side="right")
            header.bind("<Button-1>",lambda e,n=kind:self.toggle_type(n))
            for child in header.winfo_children(): child.bind("<Button-1>",lambda e,n=kind:self.toggle_type(n))
            if expanded:
                details=tk.Frame(section,bg=self.colour("white","#FFFFFF")); details.pack(fill="x",padx=12,pady=8)
                for record in entries: self.create_item_row(details,record)
        self.create_summary_cards()

    def create_summary_cards(self):
        for w in self.summary_frame.winfo_children(): w.destroy()
        types=len({i["charm_type"].casefold() for i in self.items}); qty=sum(i["quantity"] for i in self.items)
        value=sum(i["quantity"]*i["unit_cost"] for i in self.items)
        for title,val in (("Charm Types",types),("Item Variants",len(self.items)),("Total Quantity",f"{qty:,.2f}"),("Inventory Value",self.money(value))):
            card=tk.Frame(self.summary_frame,bg=self.colour("white","#FFFFFF"),highlightbackground=self.colour("border","#E5DEDC"),highlightthickness=1); card.pack(side="left",fill="both",expand=True,padx=(0,8))
            tk.Label(card,text=title,font=("Segoe UI",9,"bold"),bg=self.colour("white","#FFFFFF"),fg=self.colour("muted","#898181")).pack(anchor="w",padx=13,pady=(12,5))
            tk.Label(card,text=str(val),font=("Segoe UI",16,"bold"),bg=self.colour("white","#FFFFFF"),fg=self.colour("burgundy","#702D40")).pack(anchor="w",padx=13,pady=(0,12))

    def create_item_row(self,parent,item):
        white=self.colour("white","#FFFFFF"); row=tk.Frame(parent,bg=white,highlightbackground=self.colour("border","#E5DEDC"),highlightthickness=1); row.pack(fill="x",pady=4)
        info=tk.Frame(row,bg=white); info.pack(side="left",fill="x",expand=True,padx=12,pady=9)
        detail=" • ".join(str(item[k]) for k in ("material","colour","size") if item.get(k))
        tk.Label(info,text=item["charm_name"]+(f" • {item['design']}" if item.get("design") else ""),font=("Segoe UI",10,"bold"),bg=white,fg=self.colour("text","#292526")).pack(anchor="w")
        tk.Label(info,text=f"{detail or 'Details not specified'}  •  {item['quantity']:,.2f} {item['unit']}  •  {self.money(item['unit_cost'])} per {item['unit']}  •  {item.get('specification') or 'No additional specification'}",font=("Segoe UI",8),bg=white,fg=self.colour("muted","#898181"),wraplength=560,justify="left").pack(anchor="w",pady=(3,0))
        tk.Label(row,text=self.money(item["quantity"]*item["unit_cost"]),font=("Segoe UI",10,"bold"),bg=white,fg=self.colour("burgundy","#702D40")).pack(side="left",padx=10)
        actions=tk.Frame(row,bg=white); actions.pack(side="right",padx=8)
        tk.Button(actions,text="Edit",command=lambda x=item:self.open_edit_dialog(x),font=("Segoe UI",8,"bold"),bg=self.colour("pink_light","#F9E7ED"),fg=self.colour("burgundy","#702D40"),relief="flat",cursor="hand2",padx=9,pady=5).pack(side="left",padx=3)
        tk.Button(actions,text="Delete",command=lambda x=item:self.delete_item(x),font=("Segoe UI",8,"bold"),bg="#F5E8E8",fg="#9B3434",relief="flat",cursor="hand2",padx=9,pady=5).pack(side="left",padx=3)

    def toggle_type(self,name):
        if name in self.expanded_types: self.expanded_types.remove(name)
        else: self.expanded_types.add(name)
        self.refresh_list()

    def update_scroll_region(self,event): self.canvas.configure(scrollregion=self.canvas.bbox("all"))
    def resize_scroll_frame(self,event): self.canvas.itemconfigure(self.canvas_window,width=event.width)
