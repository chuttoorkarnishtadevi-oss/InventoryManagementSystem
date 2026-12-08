"""Tkinter employee dashboard.

The UI calls shared core services only. The same services can later be used
by the Flask employee portal.
"""
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from decimal import Decimal, InvalidOperation

from core import employees, permissions, attendance, material_usage, projects


class EmployeeDashboard:
    def __init__(self, root, current_user, on_logout=None):
        self.root = root
        self.current_user = current_user or {}
        self.user_id = self.current_user.get("user_id")
        self.on_logout = on_logout
        self.profile = None
        self.inventory_items = []
        self.projects = []
        self.item_by_label = {}
        self.project_by_label = {}

        if not self.user_id:
            raise ValueError("An authenticated employee user_id is required.")

        self._configure_style()
        self._load_profile()
        self._build_shell()
        self.show_home()

    def _configure_style(self):
        self.burgundy = "#702D40"
        self.burgundy_dark = "#542030"
        self.pink = "#FBE7ED"
        self.pink_light = "#F9E7ED"
        self.white = "#FFFFFF"
        self.background = "#F8F5F5"
        self.text = "#342B2E"
        self.muted = "#82777B"
        self.border = "#E8DDE1"
        self.root.title("Craft Stock | Employee")
        self.root.configure(bg=self.background)

        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(
            "Craft.TNotebook", background=self.background, borderwidth=0
        )
        style.configure(
            "Craft.TNotebook.Tab", padding=(16, 10),
            background=self.pink_light, foreground=self.burgundy
        )
        style.map(
            "Craft.TNotebook.Tab",
            background=[("selected", self.burgundy)],
            foreground=[("selected", self.white)]
        )
        style.configure(
            "Craft.Treeview", rowheight=30, font=("Segoe UI", 9),
            background=self.white, fieldbackground=self.white,
            foreground=self.text
        )
        style.configure(
            "Craft.Treeview.Heading", font=("Segoe UI", 9, "bold"),
            background=self.pink_light, foreground=self.burgundy
        )

    def _load_profile(self):
        self.profile = employees.get_employee(self.user_id)
        if not self.profile:
            raise PermissionError("The employee profile could not be found.")
        if not self.profile.get("account_is_active") or self.profile.get("employment_status") != "active":
            raise PermissionError("This employee account is not active.")

    def _build_shell(self):
        header = tk.Frame(self.root, bg=self.white, height=78,
                          highlightbackground=self.border, highlightthickness=1)
        header.pack(fill="x")
        header.pack_propagate(False)

        left = tk.Frame(header, bg=self.white)
        left.pack(side="left", padx=26, pady=13)
        tk.Label(left, text="CRAFT STOCK", font=("Segoe UI", 15, "bold"),
                 bg=self.white, fg=self.burgundy).pack(anchor="w")
        tk.Label(left, text="Employee workspace", font=("Segoe UI", 9),
                 bg=self.white, fg=self.muted).pack(anchor="w")

        right = tk.Frame(header, bg=self.white)
        right.pack(side="right", padx=24)
        tk.Label(right, text=self.profile["full_name"],
                 font=("Segoe UI", 10, "bold"), bg=self.white,
                 fg=self.text).pack(anchor="e")
        tk.Label(right, text=f'{self.profile["job_title"]}  •  {self.profile["department"].title()}',
                 font=("Segoe UI", 9), bg=self.white, fg=self.muted).pack(anchor="e")
        tk.Button(right, text="LOG OUT", command=self.logout,
                  bg=self.pink_light, fg=self.burgundy, relief="flat",
                  font=("Segoe UI", 8, "bold"), cursor="hand2",
                  padx=12, pady=6).pack(anchor="e", pady=(4, 0))

        self.body = tk.Frame(self.root, bg=self.background)
        self.body.pack(fill="both", expand=True, padx=24, pady=20)

        self.tabs = ttk.Notebook(self.body, style="Craft.TNotebook")
        self.tabs.pack(fill="both", expand=True)

        self.home_tab = tk.Frame(self.tabs, bg=self.background)
        self.attendance_tab = tk.Frame(self.tabs, bg=self.background)
        self.materials_tab = tk.Frame(self.tabs, bg=self.background)
        self.usage_tab = tk.Frame(self.tabs, bg=self.background)
        self.profile_tab = tk.Frame(self.tabs, bg=self.background)

        self.tabs.add(self.home_tab, text="Home")
        self.tabs.add(self.attendance_tab, text="Attendance")
        self.tabs.add(self.materials_tab, text="Materials")
        self.tabs.add(self.usage_tab, text="Usage History")
        self.tabs.add(self.profile_tab, text="My Profile")

        self._build_home()
        self._build_attendance()
        self._build_materials()
        self._build_usage_history()
        self._build_profile()

        # Refresh only after all attendance widgets exist.
        self.refresh_attendance()

    def _section_title(self, parent, title, subtitle=None):
        tk.Label(parent, text=title, font=("Segoe UI", 16, "bold"),
                 bg=parent.cget("bg"), fg=self.text).pack(anchor="w", pady=(0, 3))
        if subtitle:
            tk.Label(parent, text=subtitle, font=("Segoe UI", 9),
                     bg=parent.cget("bg"), fg=self.muted).pack(anchor="w", pady=(0, 14))

    def _card(self, parent):
        return tk.Frame(parent, bg=self.white, highlightbackground=self.border,
                        highlightthickness=1, padx=18, pady=16)

    def _build_home(self):
        self._section_title(
            self.home_tab, f'Welcome, {self.profile["full_name"]}',
            "Your workday and permitted materials at a glance."
        )
        cards = tk.Frame(self.home_tab, bg=self.background)
        cards.pack(fill="x", pady=(4, 14))
        for title, value in (
            ("Department", self.profile["department"].title()),
            ("Job title", self.profile["job_title"]),
            ("Employment", self.profile["employment_status"].replace("_", " ").title()),
        ):
            card = self._card(cards)
            card.pack(side="left", fill="both", expand=True, padx=(0, 10))
            tk.Label(card, text=title.upper(), bg=self.white, fg=self.muted,
                     font=("Segoe UI", 8, "bold")).pack(anchor="w")
            tk.Label(card, text=value, bg=self.white, fg=self.burgundy,
                     font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(7, 0))

        panel = self._card(self.home_tab)
        panel.pack(fill="x", pady=5)
        tk.Label(panel, text="Attendance status", bg=self.white, fg=self.text,
                 font=("Segoe UI", 11, "bold")).pack(anchor="w")
        self.home_attendance_label = tk.Label(
            panel, text="Loading...", bg=self.white, fg=self.muted,
            font=("Segoe UI", 10)
        )
        self.home_attendance_label.pack(anchor="w", pady=(8, 0))
        tk.Button(panel, text="REFRESH STATUS", command=self.refresh_attendance,
                  bg=self.burgundy, fg=self.white, relief="flat",
                  font=("Segoe UI", 8, "bold"), padx=12, pady=7,
                  cursor="hand2").pack(anchor="w", pady=(12, 0))
        

    def _build_attendance(self):
        self._section_title(
            self.attendance_tab, "Attendance",
            "Record your shift and any breaks. You cannot edit submitted attendance records."
        )
        controls = self._card(self.attendance_tab)
        controls.pack(fill="x", pady=(0, 14))

        self.attendance_status_label = tk.Label(
            controls, text="Checking attendance...", bg=self.white,
            fg=self.text, font=("Segoe UI", 11, "bold")
        )
        self.attendance_status_label.pack(anchor="w", pady=(0, 12))

        buttons = tk.Frame(controls, bg=self.white)
        buttons.pack(anchor="w")
        self.clock_in_button = self._action_button(buttons, "CLOCK IN", self.do_clock_in)
        self.clock_out_button = self._action_button(buttons, "CLOCK OUT", self.do_clock_out)
        self.start_break_button = self._action_button(buttons, "START BREAK", self.do_start_break)
        self.end_break_button = self._action_button(buttons, "END BREAK", self.do_end_break)

        history_card = self._card(self.attendance_tab)
        history_card.pack(fill="both", expand=True)
        tk.Label(history_card, text="Recent attendance", bg=self.white, fg=self.text,
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 10))
        columns = ("date", "clock_in", "clock_out", "breaks", "gross", "break_time", "net", "status")
        self.attendance_tree = ttk.Treeview(
            history_card, columns=columns, show="headings",
            style="Craft.Treeview", height=8
        )
        headings = {
            "date": "Date", "clock_in": "Clock in", "clock_out": "Clock out",
            "breaks": "Breaks", "gross": "Gross", "break_time": "Break time",
            "net": "Net work", "status": "Status"
        }
        widths = {"date": 90, "clock_in": 90, "clock_out": 90, "breaks": 55,
                  "gross": 80, "break_time": 90, "net": 80, "status": 95}
        for col in columns:
            self.attendance_tree.heading(col, text=headings[col])
            self.attendance_tree.column(col, width=widths[col], anchor="center")
        self.attendance_tree.pack(fill="both", expand=True)
        tk.Button(history_card, text="REFRESH HISTORY", command=self.refresh_attendance,
                  bg=self.pink_light, fg=self.burgundy, relief="flat",
                  font=("Segoe UI", 8, "bold"), padx=12, pady=7).pack(anchor="e", pady=(10, 0))

    def _action_button(self, parent, label, command):
        button = tk.Button(parent, text=label, command=command,
                           bg=self.burgundy, fg=self.white, activebackground=self.burgundy_dark,
                           activeforeground=self.white, relief="flat",
                           font=("Segoe UI", 8, "bold"), padx=12, pady=9,
                           cursor="hand2")
        button.pack(side="left", padx=(0, 8))
        return button

    def _current_state(self):
        current = attendance.get_current_attendance(self.user_id)
        open_break = None
        if current:
            breaks = attendance.get_my_breaks(self.user_id, current["attendance_id"])
            open_break = next((b for b in breaks if b.get("break_end") is None), None)
        return current, open_break

    def refresh_attendance(self):
        try:
            current, open_break = self._current_state()
            if current:
                if open_break:
                    status = f'On break since {self._time(open_break["break_start"])}'
                else:
                    status = f'Clocked in at {self._time(current["clock_in"])}'
                self.attendance_status_label.configure(text=status)
                self.home_attendance_label.configure(text=status)
                self.clock_in_button.configure(state="disabled")
                self.clock_out_button.configure(state="disabled" if open_break else "normal")
                self.start_break_button.configure(state="disabled" if open_break else "normal")
                self.end_break_button.configure(state="normal" if open_break else "disabled")
            else:
                status = "Not currently clocked in."
                self.attendance_status_label.configure(text=status)
                self.home_attendance_label.configure(text=status)
                self.clock_in_button.configure(state="normal")
                self.clock_out_button.configure(state="disabled")
                self.start_break_button.configure(state="disabled")
                self.end_break_button.configure(state="disabled")

            for row in self.attendance_tree.get_children():
                self.attendance_tree.delete(row)
            records = attendance.get_my_attendance(self.user_id, limit=30)
            for record in records:
                self.attendance_tree.insert("", "end", values=(
                    self._date(record.get("clock_in")),
                    self._time(record.get("clock_in")),
                    self._time(record.get("clock_out")),
                    record.get("break_count", 0),
                    self._duration(record.get("gross_time")),
                    self._duration(record.get("total_break_time")),
                    self._duration(record.get("net_work_time")),
                    str(record.get("status", "")).replace("_", " ").title()
                ))
        except Exception as error:
            self._show_error("Attendance", error)

    def do_clock_in(self):
        self._run_attendance_action("Clock in", lambda: attendance.clock_in(self.user_id))

    def do_clock_out(self):
        self._run_attendance_action("Clock out", lambda: attendance.clock_out(self.user_id))

    def do_start_break(self):
        self._run_attendance_action("Start break", lambda: attendance.start_break(self.user_id))

    def do_end_break(self):
        self._run_attendance_action("End break", lambda: attendance.end_break(self.user_id))

    def _run_attendance_action(self, label, action):
        try:
            action()
            messagebox.showinfo(label, f"{label} recorded successfully.", parent=self.root)
            self.refresh_attendance()
        except Exception as error:
            self._show_error(label, error)

    def _build_materials(self):
        self._section_title(
            self.materials_tab, "Permitted materials",
            "Only materials approved by your administrator appear here."
        )
        top = tk.Frame(self.materials_tab, bg=self.background)
        top.pack(fill="x", pady=(0, 10))
        self.material_search_var = tk.StringVar()
        search = tk.Entry(top, textvariable=self.material_search_var,
                          font=("Segoe UI", 10), relief="solid", bd=1)
        search.pack(side="left", fill="x", expand=True, ipady=7)
        search.insert(0, "Search materials...")
        search.bind("<FocusIn>", lambda e: self._clear_placeholder(search, "Search materials..."))
        tk.Button(top, text="SEARCH", command=self.refresh_materials,
                  bg=self.burgundy, fg=self.white, relief="flat",
                  font=("Segoe UI", 8, "bold"), padx=14, pady=8).pack(side="left", padx=8)
        tk.Button(top, text="REFRESH", command=self.refresh_materials,
                  bg=self.pink_light, fg=self.burgundy, relief="flat",
                  font=("Segoe UI", 8, "bold"), padx=14, pady=8).pack(side="left")

        card = self._card(self.materials_tab)
        card.pack(fill="both", expand=True)
        columns = ("name", "category", "stock", "unit", "permission")
        self.material_tree = ttk.Treeview(card, columns=columns, show="headings",
                                           style="Craft.Treeview", height=12)
        for col, heading, width in (
            ("name", "Material", 260), ("category", "Category", 130),
            ("stock", "Available stock", 140), ("unit", "Unit", 100),
            ("permission", "Permission", 140)
        ):
            self.material_tree.heading(col, text=heading)
            self.material_tree.column(col, width=width, anchor="w" if col == "name" else "center")
        self.material_tree.pack(fill="both", expand=True)
        self.material_tree.bind("<<TreeviewSelect>>", self._select_material)
        self.material_selection_label = tk.Label(
            card, text="Select a material to record usage.", bg=self.white,
            fg=self.muted, font=("Segoe UI", 9)
        )
        self.material_selection_label.pack(anchor="w", pady=(10, 0))

        self._build_usage_form(card)
        self.refresh_materials()

    def _build_usage_form(self, parent):
        form = tk.LabelFrame(parent, text="Record material usage",
                             bg=self.white, fg=self.burgundy,
                             font=("Segoe UI", 10, "bold"), padx=12, pady=10)
        form.pack(fill="x", pady=(12, 0))
        row1 = tk.Frame(form, bg=self.white)
        row1.pack(fill="x")
        tk.Label(row1, text="Quantity used", bg=self.white, fg=self.text,
                 font=("Segoe UI", 9)).pack(side="left")
        self.usage_quantity_var = tk.StringVar()
        tk.Entry(row1, textvariable=self.usage_quantity_var, width=14,
                 font=("Segoe UI", 10)).pack(side="left", padx=(8, 18), ipady=4)
        tk.Label(row1, text="Project", bg=self.white, fg=self.text,
                 font=("Segoe UI", 9)).pack(side="left")
        self.project_var = tk.StringVar()
        self.project_combo = ttk.Combobox(row1, textvariable=self.project_var,
                                          state="readonly", width=32)
        self.project_combo.pack(side="left", padx=8)
        self.project_combo["values"] = ("No project selected",)

        row2 = tk.Frame(form, bg=self.white)
        row2.pack(fill="x", pady=(10, 0))
        tk.Label(row2, text="Remarks (optional)", bg=self.white, fg=self.text,
                 font=("Segoe UI", 9)).pack(side="left")
        self.usage_notes_var = tk.StringVar()
        tk.Entry(row2, textvariable=self.usage_notes_var,
                 font=("Segoe UI", 10)).pack(side="left", fill="x", expand=True, padx=8, ipady=4)
        tk.Button(form, text="SUBMIT USAGE", command=self.submit_usage,
                  bg=self.burgundy, fg=self.white, relief="flat",
                  font=("Segoe UI", 9, "bold"), padx=16, pady=9).pack(anchor="e", pady=(12, 0))

    def _clear_placeholder(self, entry, placeholder):
        if entry.get() == placeholder:
            entry.delete(0, "end")

    def refresh_materials(self):
        try:
            query = self.material_search_var.get().strip()
            if query == "Search materials...":
                query = ""
            self.inventory_items = permissions.list_accessible_inventory(
                self.user_id, search=query or None, include_zero_stock=True
            )
            for row in self.material_tree.get_children():
                self.material_tree.delete(row)
            self.item_by_label.clear()
            for item in self.inventory_items:
                permission = "View + usage" if item.get("can_record_usage") else "View only"
                label = f'{item["item_name"]} (ID {item["item_id"]})'
                self.item_by_label[label] = item
                self.material_tree.insert("", "end", iid=str(item["item_id"]), values=(
                    item["item_name"], item["category"].replace("_", " ").title(),
                    f'{Decimal(str(item["quantity"])):,.2f}', item["unit"], permission
                ))
            self._load_projects()
        except Exception as error:
            self._show_error("Materials", error)

    def _load_projects(self):
        try:
            department = self.profile["department"]
            self.projects = projects.list_projects(department=department, status="active")
            self.project_by_label = {"No project selected": None}
            values = ["No project selected"]
            for project in self.projects:
                label = f'{project["project_name"]} (ID {project["project_id"]})'
                self.project_by_label[label] = project
                values.append(label)
            self.project_combo["values"] = values
            if self.project_var.get() not in self.project_by_label:
                self.project_var.set(values[0])
        except Exception as error:
            self.projects = []
            self.project_by_label = {"No project selected": None}
            self.project_combo["values"] = ("No project selected",)
            self.project_var.set("No project selected")
            # Projects are optional for usage; keep the materials view available.
            self._show_error("Projects", error)

    def _select_material(self, _event=None):
        selected = self.material_tree.selection()
        if not selected:
            return
        item = next((x for x in self.inventory_items if str(x["item_id"]) == selected[0]), None)
        if item:
            mode = "You may record usage." if item.get("can_record_usage") else "View only — usage is not permitted."
            self.material_selection_label.configure(
                text=f'{item["item_name"]} · {item["quantity"]} {item["unit"]} · {mode}'
            )

    def submit_usage(self):
        selected = self.material_tree.selection()
        if not selected:
            messagebox.showwarning("Select material", "Select a material first.", parent=self.root)
            return
        item_id = int(selected[0])
        item = next((x for x in self.inventory_items if x["item_id"] == item_id), None)
        if not item:
            messagebox.showerror("Material unavailable", "Refresh and select the material again.", parent=self.root)
            return
        if not item.get("can_record_usage"):
            messagebox.showwarning("View only", "You can view this material but cannot record its usage.", parent=self.root)
            return
        try:
            quantity = Decimal(self.usage_quantity_var.get().strip())
            if not quantity.is_finite() or quantity <= 0:
                raise ValueError
        except (InvalidOperation, ValueError):
            messagebox.showwarning("Invalid quantity", "Enter a quantity greater than zero.", parent=self.root)
            return

        selected_project = self.project_by_label.get(self.project_var.get())
        project_id = selected_project["project_id"] if selected_project else None
        try:
            result = material_usage.record_usage(
                self.user_id, item_id=item_id, quantity=quantity,
                project_id=project_id, usage_notes=self.usage_notes_var.get()
            )
            new_stock = result.get("remaining_quantity")
            message = "Usage recorded and stock updated."
            if new_stock is not None:
                message += f"\nRemaining stock: {new_stock} {item['unit']}"
            messagebox.showinfo("Usage recorded", message, parent=self.root)
            self.usage_quantity_var.set("")
            self.usage_notes_var.set("")
            self.refresh_materials()
            self.refresh_usage_history()
        except Exception as error:
            self._show_error("Unable to record usage", error)

    def _build_usage_history(self):
        self._section_title(
            self.usage_tab, "Usage history",
            "A record of materials you have reported using."
        )
        card = self._card(self.usage_tab)
        card.pack(fill="both", expand=True)
        columns = ("date", "material", "quantity", "unit", "project", "notes")
        self.usage_tree = ttk.Treeview(card, columns=columns, show="headings",
                                       style="Craft.Treeview", height=15)
        config = (
            ("date", "Date used", 150), ("material", "Material", 210),
            ("quantity", "Quantity", 100), ("unit", "Unit", 90),
            ("project", "Project", 190), ("notes", "Remarks", 240)
        )
        for col, heading, width in config:
            self.usage_tree.heading(col, text=heading)
            self.usage_tree.column(col, width=width, anchor="w" if col in {"material", "project", "notes"} else "center")
        self.usage_tree.pack(fill="both", expand=True)
        tk.Button(card, text="REFRESH HISTORY", command=self.refresh_usage_history,
                  bg=self.burgundy, fg=self.white, relief="flat",
                  font=("Segoe UI", 8, "bold"), padx=12, pady=8).pack(anchor="e", pady=(10, 0))
        self.refresh_usage_history()

    def refresh_usage_history(self):
        try:
            records = material_usage.get_my_usage_history(self.user_id, limit=100)
            for row in self.usage_tree.get_children():
                self.usage_tree.delete(row)
            for record in records:
                self.usage_tree.insert("", "end", values=(
                    self._datetime(record.get("used_at")),
                    record.get("item_name", ""),
                    record.get("quantity", ""),
                    record.get("unit", ""),
                    record.get("project_name") or "—",
                    record.get("usage_notes") or "—"
                ))
        except Exception as error:
            self._show_error("Usage history", error)

    def _build_profile(self):
        self._section_title(self.profile_tab, "My profile",
                            "Your registered employment details.")
        card = self._card(self.profile_tab)
        card.pack(fill="x", anchor="n")
        fields = (
            ("Full name", "full_name"),
            ("Username", "username"),
            ("Job title", "job_title"),
            ("Department", "department"),
            ("Phone", "phone"),
            ("Email", "email"),
            ("Date hired", "date_hired"),
            ("Employment status", "employment_status"),
        )
        for label, key in fields:
            row = tk.Frame(card, bg=self.white)
            row.pack(fill="x", pady=6)
            tk.Label(row, text=label, width=20, anchor="w", bg=self.white,
                     fg=self.muted, font=("Segoe UI", 9, "bold")).pack(side="left")
            value = self.profile.get(key)
            if key == "department" and value:
                value = value.title()
            if key == "employment_status" and value:
                value = value.replace("_", " ").title()
            tk.Label(row, text=str(value or "—"), anchor="w", bg=self.white,
                     fg=self.text, font=("Segoe UI", 10)).pack(side="left")

    @staticmethod
    def _time(value):
        return value.astimezone().strftime("%H:%M") if value else "—"

    @staticmethod
    def _date(value):
        return value.astimezone().strftime("%d %b %Y") if value else "—"

    @staticmethod
    def _datetime(value):
        return value.astimezone().strftime("%d %b %Y %H:%M") if value else "—"

    @staticmethod
    def _duration(value):
        """Format a duration as hours, minutes and seconds."""
        if value is None:
            return "—"
        if hasattr(value, "total_seconds"):
            total_seconds = max(0, int(value.total_seconds()))
            hours, remainder = divmod(total_seconds, 3600)
            minutes, seconds = divmod(remainder, 60)
            return f"{hours}h {minutes:02d}m {seconds:02d}s"
        return str(value)

    def _show_error(self, title, error):
        messagebox.showerror(title, str(error), parent=self.root)

    def show_home(self):
        self.tabs.select(self.home_tab)

    def logout(self):
        if messagebox.askyesno("Log out", "Are you sure you want to log out?", parent=self.root):
            if self.on_logout:
                self.on_logout()
