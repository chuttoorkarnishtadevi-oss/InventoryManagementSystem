"""Admin employee directory and basic department permission controls.

All business operations are delegated to core services so this page can be
reused conceptually by the future Flask admin interface.
"""
import tkinter as tk
from tkinter import ttk, messagebox

from core import employees, permissions


class EmployeesPage:
    def __init__(self, parent, colors, admin_user_id):
        if not admin_user_id:
            raise ValueError("An authenticated admin user_id is required.")

        self.parent = parent
        self.colors = colors
        self.admin_user_id = admin_user_id

        self._build()
        self.refresh_employees()

    def _build(self):
        bg = self.colors.get("background", "#F8F5F5")
        white = self.colors.get("white", "#FFFFFF")
        burgundy = self.colors.get("burgundy", "#702D40")
        pink = self.colors.get("pink", "#FBE7ED")
        text = self.colors.get("text", "#342B2E")
        muted = self.colors.get("muted", "#82777B")
        border = self.colors.get("border", "#E8DDE1")

        heading = tk.Frame(self.parent, bg=bg)
        heading.pack(fill="x", pady=(0, 16))
        tk.Label(
            heading, text="Employee Management",
            font=("Segoe UI", 21, "bold"), bg=bg, fg=text
        ).pack(anchor="w")
        tk.Label(
            heading,
            text="Register employees, review their profiles and manage department access.",
            font=("Segoe UI", 9), bg=bg, fg=muted
        ).pack(anchor="w", pady=(4, 0))

        toolbar = tk.Frame(self.parent, bg=bg)
        toolbar.pack(fill="x", pady=(0, 12))

        tk.Button(
            toolbar, text="＋ Register Employee",
            command=self.open_register_dialog,
            bg=burgundy, fg=white, relief="flat",
            font=("Segoe UI", 9, "bold"), padx=14, pady=9
        ).pack(side="left")

        tk.Button(
            toolbar, text="Department Permissions",
            command=self.open_department_permission_dialog,
            bg=pink, fg=burgundy, relief="flat",
            font=("Segoe UI", 9, "bold"), padx=14, pady=9
        ).pack(side="left", padx=8)

        tk.Button(
            toolbar, text="Refresh",
            command=self.refresh_employees,
            bg=white, fg=burgundy, relief="solid", bd=1,
            highlightbackground=border,
            font=("Segoe UI", 9), padx=14, pady=9
        ).pack(side="right")

        card = tk.Frame(
            self.parent, bg=white,
            highlightbackground=border, highlightthickness=1
        )
        card.pack(fill="both", expand=True)

        tk.Label(
            card, text="Employee Directory",
            font=("Segoe UI", 12, "bold"), bg=white, fg=text
        ).pack(anchor="w", padx=16, pady=(14, 10))

        columns = (
            "user_id", "name", "username", "job_title",
            "department", "status", "account"
        )
        self.tree = ttk.Treeview(
            card, columns=columns, show="headings", height=15
        )
        headings = {
            "user_id": ("ID", 55),
            "name": ("Full name", 180),
            "username": ("Username", 120),
            "job_title": ("Job title", 150),
            "department": ("Department", 110),
            "status": ("Employment", 110),
            "account": ("Login account", 100),
        }
        for key, (label, width) in headings.items():
            self.tree.heading(key, text=label)
            self.tree.column(key, width=width, anchor="center" if key in {"user_id", "department", "status", "account"} else "w")

        scrollbar = ttk.Scrollbar(card, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True, padx=(14, 0), pady=(0, 14))
        scrollbar.pack(side="right", fill="y", padx=(0, 14), pady=(0, 14))

        self.status_label = tk.Label(
            self.parent, text="", font=("Segoe UI", 8),
            bg=bg, fg=muted
        )
        self.status_label.pack(anchor="w", pady=(8, 0))

    def refresh_employees(self):
        try:
            rows = employees.list_employees(include_inactive=True)
            for row in self.tree.get_children():
                self.tree.delete(row)

            for employee in rows:
                self.tree.insert(
                    "", "end", iid=str(employee["user_id"]),
                    values=(
                        employee.get("user_id"),
                        employee.get("full_name", ""),
                        employee.get("username", ""),
                        employee.get("job_title", ""),
                        (employee.get("department") or "").title(),
                        (employee.get("employment_status") or "").replace("_", " ").title(),
                        "Active" if employee.get("account_is_active") else "Disabled",
                    )
                )
            self.status_label.configure(text=f"{len(rows)} employee account(s)")
        except Exception as error:
            messagebox.showerror("Employee Directory", str(error), parent=self.parent)

    def _selected_user_id(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning(
                "Select employee", "Select an employee from the directory first.",
                parent=self.parent
            )
            return None
        return int(selected[0])

    def open_register_dialog(self):
        dialog = tk.Toplevel(self.parent)
        dialog.title("Register Employee")
        dialog.geometry("440x510")
        dialog.resizable(False, False)
        dialog.transient(self.parent.winfo_toplevel())
        dialog.grab_set()
        dialog.configure(bg="#F8F5F5")

        tk.Label(
            dialog, text="Register Employee",
            font=("Segoe UI", 16, "bold"),
            bg="#F8F5F5", fg="#702D40"
        ).pack(anchor="w", padx=22, pady=(18, 4))
        tk.Label(
            dialog, text="Create an employee login and profile.",
            font=("Segoe UI", 9), bg="#F8F5F5", fg="#82777B"
        ).pack(anchor="w", padx=22, pady=(0, 12))

        fields = {}
        form = tk.Frame(dialog, bg="#F8F5F5")
        form.pack(fill="both", expand=True, padx=22)

        field_specs = [
            ("Full name", "full_name"),
            ("Username", "username"),
            ("Temporary password (min. 8 characters)", "password"),
            ("Job title", "job_title"),
            ("Phone (optional)", "phone"),
            ("Email (optional)", "email"),
            ("Date hired (YYYY-MM-DD, optional)", "date_hired"),
        ]
        for label, key in field_specs:
            tk.Label(form, text=label, bg="#F8F5F5", fg="#342B2E",
                     font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(5, 2))
            entry = tk.Entry(form, show="*" if key == "password" else "",
                             font=("Segoe UI", 10), relief="solid", bd=1)
            entry.pack(fill="x", ipady=5)
            fields[key] = entry

        tk.Label(form, text="Department", bg="#F8F5F5", fg="#342B2E",
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(8, 2))
        department = ttk.Combobox(
            form, state="readonly", values=("crochet", "jewellery", "general")
        )
        department.set("crochet")
        department.pack(fill="x")

        def save():
            try:
                result = employees.register_employee(
                    username=fields["username"].get(),
                    password=fields["password"].get(),
                    full_name=fields["full_name"].get(),
                    job_title=fields["job_title"].get(),
                    department=department.get(),
                    phone=fields["phone"].get(),
                    email=fields["email"].get(),
                    date_hired=fields["date_hired"].get() or None,
                )
                messagebox.showinfo(
                    "Employee registered",
                    f"Employee account created successfully.\nUser ID: {result['user_id']}",
                    parent=dialog
                )
                dialog.destroy()
                self.refresh_employees()
            except Exception as error:
                messagebox.showerror("Registration failed", str(error), parent=dialog)

        tk.Button(
            dialog, text="CREATE EMPLOYEE", command=save,
            bg="#702D40", fg="#FFFFFF", relief="flat",
            font=("Segoe UI", 9, "bold"), padx=16, pady=10
        ).pack(anchor="e", padx=22, pady=16)

    def open_department_permission_dialog(self):
        user_id = self._selected_user_id()
        if user_id is None:
            return

        dialog = tk.Toplevel(self.parent)
        dialog.title("Department Permissions")
        dialog.geometry("650x430")
        dialog.minsize(580, 380)
        dialog.transient(self.parent.winfo_toplevel())
        dialog.grab_set()
        dialog.configure(bg="#F8F5F5")

        tk.Label(
            dialog, text="Department Permissions",
            font=("Segoe UI", 16, "bold"),
            bg="#F8F5F5", fg="#702D40"
        ).pack(anchor="w", padx=22, pady=(18, 4))
        tk.Label(
            dialog,
            text=f"Choose which departments employee ID {user_id} can access.",
            bg="#F8F5F5", fg="#82777B", font=("Segoe UI", 9)
        ).pack(anchor="w", padx=22, pady=(0, 14))

        table = tk.Frame(
            dialog, bg="#FFFFFF",
            highlightbackground="#E8DDE1", highlightthickness=1
        )
        table.pack(fill="both", expand=True, padx=22, pady=(0, 12))

        header = tk.Frame(table, bg="#FBE7ED")
        header.pack(fill="x", padx=1, pady=1)
        tk.Label(
            header, text="Department", width=20, anchor="w",
            bg="#FBE7ED", fg="#702D40",
            font=("Segoe UI", 9, "bold")
        ).pack(side="left", padx=12, pady=10)
        tk.Label(
            header, text="Can view", width=14,
            bg="#FBE7ED", fg="#702D40",
            font=("Segoe UI", 9, "bold")
        ).pack(side="left")
        tk.Label(
            header, text="Can record usage", width=18,
            bg="#FBE7ED", fg="#702D40",
            font=("Segoe UI", 9, "bold")
        ).pack(side="left")

        permission_vars = {}
        departments = ("crochet", "jewellery", "general")

        # Load the current department permissions so the form reflects Neon.
        try:
            from repositories import permissions_repository
            context = permissions_repository.get_employee_access_context(user_id)
            current_permissions = (context or {}).get("department_permissions", {})
        except Exception as error:
            messagebox.showerror(
                "Unable to load permissions", str(error), parent=dialog
            )
            dialog.destroy()
            return

        for index, department in enumerate(departments):
            row_bg = "#FFFFFF" if index % 2 == 0 else "#FCF8F9"
            row = tk.Frame(table, bg=row_bg)
            row.pack(fill="x", padx=1)

            tk.Label(
                row, text=department.title(), width=20, anchor="w",
                bg=row_bg, fg="#342B2E",
                font=("Segoe UI", 10)
            ).pack(side="left", padx=12, pady=12)

            saved = current_permissions.get(department, {})
            view_var = tk.BooleanVar(value=bool(saved.get("can_view", False)))
            usage_var = tk.BooleanVar(value=bool(saved.get("can_record_usage", False)))
            permission_vars[department] = (view_var, usage_var)

            tk.Checkbutton(
                row, variable=view_var, bg=row_bg,
                activebackground=row_bg, fg="#342B2E",
                command=lambda d=department: self._sync_usage_checkbox(
                    permission_vars[d][0], permission_vars[d][1]
                )
            ).pack(side="left", padx=52)

            tk.Checkbutton(
                row, variable=usage_var, bg=row_bg,
                activebackground=row_bg, fg="#342B2E",
                command=lambda d=department: self._sync_view_checkbox(
                    permission_vars[d][0], permission_vars[d][1]
                )
            ).pack(side="left", padx=68)

        tk.Label(
            dialog,
            text="Usage permission requires view permission. Unticked categories are not visible to the employee.",
            bg="#F8F5F5", fg="#82777B", font=("Segoe UI", 8)
        ).pack(anchor="w", padx=22, pady=(0, 8))

        footer = tk.Frame(dialog, bg="#F8F5F5")
        footer.pack(fill="x", padx=22, pady=(0, 16))

        def save_all():
            try:
                # Save all three categories through the admin-authorised core service.
                for department, (view_var, usage_var) in permission_vars.items():
                    if usage_var.get() and not view_var.get():
                        raise ValueError(
                            f"{department.title()}: usage permission requires view permission."
                        )

                for department, (view_var, usage_var) in permission_vars.items():
                    permissions.grant_department_access(
                        admin_user_id=self.admin_user_id,
                        user_id=user_id,
                        department=department,
                        can_view=view_var.get(),
                        can_record_usage=usage_var.get(),
                    )

                messagebox.showinfo(
                    "Permissions saved",
                    "Department permissions saved successfully.",
                    parent=dialog
                )
                dialog.destroy()
            except Exception as error:
                messagebox.showerror(
                    "Permission update failed", str(error), parent=dialog
                )

        tk.Button(
            footer, text="CANCEL", command=dialog.destroy,
            bg="#FBE7ED", fg="#702D40", relief="flat",
            font=("Segoe UI", 9, "bold"), padx=16, pady=9
        ).pack(side="right", padx=(8, 0))
        tk.Button(
            footer, text="SAVE ALL", command=save_all,
            bg="#702D40", fg="#FFFFFF", relief="flat",
            font=("Segoe UI", 9, "bold"), padx=18, pady=9
        ).pack(side="right")

    @staticmethod
    def _sync_usage_checkbox(view_var, usage_var):
        if not view_var.get():
            usage_var.set(False)

    @staticmethod
    def _sync_view_checkbox(view_var, usage_var):
        if usage_var.get():
            view_var.set(True)
