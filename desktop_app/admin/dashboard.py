
import tkinter as tk
from tkinter import messagebox, ttk
from database import connect_db


class AdminDashboard:

    def __init__(self, root, on_logout=None, current_user=None):
        self.root = root
        self.on_logout = on_logout
        self.current_user = current_user or {}
        self.admin_user_id = self.current_user.get("user_id")

        # Shared burgundy / blush theme used by every admin page.
        self.colors = {
            "burgundy": "#702D40",
            "burgundy_dark": "#542030",
            "background": "#F8F5F5",
            "white": "#FFFFFF",
            "pink": "#FBE7ED",
            "pink_light": "#F9E7ED",
            "border": "#E8DDE1",
            "text": "#342B2E",
            "muted": "#82777B",
        }

        self.setup_window()
        self.create_layout()
        self.show_dashboard()

    # ==================================
    # WINDOW
    # ==================================

    def setup_window(self):

        self.root.title("Craft Stock | Admin Dashboard")
        self.root.geometry("1250x780")
        self.root.minsize(1000, 650)
        self.root.configure(bg=self.colors["background"])

    # ==================================
    # MAIN LAYOUT
    # ==================================

    def create_layout(self):

        # Sidebar
        self.sidebar = tk.Frame(
            self.root,
            bg=self.colors["burgundy"],
            width=245
        )

        self.sidebar.pack(
            side="left",
            fill="y"
        )

        self.sidebar.pack_propagate(False)

        # Main workspace
        self.workspace = tk.Frame(
            self.root,
            bg=self.colors["background"]
        )

        self.workspace.pack(
            side="right",
            fill="both",
            expand=True
        )

        self.create_sidebar()
        self.create_header()

        # Page content
        self.content = tk.Frame(
            self.workspace,
            bg=self.colors["background"]
        )

        self.content.pack(
            fill="both",
            expand=True,
            padx=30,
            pady=25
        )

    # ==================================
    # SIDEBAR
    # ==================================

    def create_sidebar(self):

        # Branding
        brand_frame = tk.Frame(
            self.sidebar,
            bg=self.colors["burgundy"]
        )

        brand_frame.pack(
            fill="x",
            padx=22,
            pady=(30, 35)
        )

        tk.Label(
            brand_frame,
            text="CRAFT STOCK",
            font=("Segoe UI", 17, "bold"),
            bg=self.colors["burgundy"],
            fg="#FFFFFF"
        ).pack(anchor="w")

        tk.Label(
            brand_frame,
            text="INVENTORY MANAGEMENT",
            font=("Segoe UI", 8),
            bg=self.colors["burgundy"],
            fg="#E9CCD4"
        ).pack(anchor="w", pady=(5, 0))

        # Navigation heading
        tk.Label(
            self.sidebar,
            text="MAIN MENU",
            font=("Segoe UI", 8, "bold"),
            bg=self.colors["burgundy"],
            fg="#D7B7C1"
        ).pack(anchor="w", padx=25, pady=(0, 12))

        # Dashboard
        self.nav_button("Dashboard", self.show_dashboard)

        # Department menus
        self.alert_buttons = {}
        self.crochet_button = self.nav_button("Crochet       +", self.toggle_crochet)
        self.alert_buttons["Crochet"] = self.crochet_button
        self.crochet_menu = tk.Frame(self.sidebar, bg=self.colors["burgundy_dark"])
        self.crochet_open = False
        self.alert_buttons["Crochet:Yarn"] = self.sub_nav_button(
            self.crochet_menu, "Yarn", lambda: self.show_category("Yarn"))
        self.alert_buttons["Crochet:Accessories"] = self.sub_nav_button(
            self.crochet_menu, "Accessories", lambda: self.show_category("Accessories"))
        self.alert_buttons["Crochet:Tools"] = self.sub_nav_button(
            self.crochet_menu, "Tools", lambda: self.show_category("Tools"))

        self.jewellery_button = self.nav_button("Jewellery       +", self.toggle_jewellery)
        self.alert_buttons["Jewellery"] = self.jewellery_button
        self.jewellery_menu = tk.Frame(self.sidebar, bg=self.colors["burgundy_dark"])
        self.jewellery_open = False
        self.alert_buttons["Jewellery:Beads"] = self.sub_nav_button(
            self.jewellery_menu, "Beads", lambda: self.show_category("Beads"))
        self.alert_buttons["Jewellery:Strings"] = self.sub_nav_button(
            self.jewellery_menu, "Strings", lambda: self.show_category("Strings"))
        self.alert_buttons["Jewellery:Accessories"] = self.sub_nav_button(
            self.jewellery_menu, "Accessories",
            lambda: self.show_category("Jewellery Accessories"))
        self.alert_buttons["Jewellery:Tools"] = self.sub_nav_button(
            self.jewellery_menu, "Tools", lambda: self.show_category("Jewellery Tools"))
        self.alert_buttons["Jewellery:Charms"] = self.sub_nav_button(
            self.jewellery_menu, "Charms", lambda: self.show_category("Charms"))

        # Other navigation
        self.nav_button("Employees", self.show_employees)

        self.nav_button(
            "Inventory Reports",
            lambda: self.show_page("Inventory Reports")
        )

        self.nav_button(
            "Settings",
            lambda: self.show_page("Settings")
        )

        # Logout at bottom
        logout_frame = tk.Frame(
            self.sidebar,
            bg=self.colors["burgundy"]
        )

        logout_frame.pack(
            side="bottom",
            fill="x",
            padx=15,
            pady=20
        )

        tk.Button(
            logout_frame,
            text="Logout",
            command=self.logout,
            font=("Segoe UI", 10, "bold"),
            bg=self.colors["burgundy_dark"],
            fg="#FFFFFF",
            activebackground="#8B4056",
            activeforeground="#FFFFFF",
            relief="flat",
            cursor="hand2",
            padx=15,
            pady=11,
            anchor="w"
        ).pack(fill="x")

    def show_employees(self):
        self.clear_content()
        try:
            from desktop_app.admin.employees import EmployeesPage
            self.employees_page = EmployeesPage(
                self.content,
                self.colors,
                admin_user_id=self.admin_user_id
            )
        except Exception as error:
            messagebox.showerror(
                "Employee Management",
                f"Unable to open Employee Management:\n\n{error}",
                parent=self.root
            )

    # ==================================
    # NAVIGATION BUTTONS
    # ==================================

    def nav_button(self, text, command):

        button = tk.Button(
            self.sidebar,
            text=text,
            command=command,
            font=("Segoe UI", 10),
            bg=self.colors["burgundy"],
            fg="#FFFFFF",
            activebackground="#92566A",
            activeforeground="#FFFFFF",
            relief="flat",
            bd=0,
            cursor="hand2",
            anchor="w",
            padx=25,
            pady=13
        )

        button.pack(fill="x", padx=8)

        return button

    def sub_nav_button(self, parent_menu, text, command):
        button = tk.Button(
            parent_menu, text="    " + text, command=command,
            font=("Segoe UI", 9), bg=self.colors["burgundy_dark"],
            fg="#F5E7EB", activebackground="#92566A",
            activeforeground="#FFFFFF", relief="flat", bd=0,
            cursor="hand2", anchor="w", padx=22, pady=10
        )
        button.pack(fill="x")
        return button

    # ==================================
    # DEPARTMENT SUBMENUS
    # ==================================

    def toggle_crochet(self):
        if self.crochet_open:
            self.crochet_menu.pack_forget()
            self.crochet_open = False
        else:
            self.crochet_menu.pack(fill="x", padx=8)
            self.crochet_open = True
            if self.jewellery_open:
                self.jewellery_menu.pack_forget()
                self.jewellery_open = False

    def toggle_jewellery(self):
        if self.jewellery_open:
            self.jewellery_menu.pack_forget()
            self.jewellery_open = False
        else:
            self.jewellery_menu.pack(fill="x", padx=8)
            self.jewellery_open = True
            if self.crochet_open:
                self.crochet_menu.pack_forget()
                self.crochet_open = False

    # ==================================
    # HEADER
    # ==================================

    def create_header(self):

        header = tk.Frame(
            self.workspace,
            bg=self.colors["white"],
            height=85,
            highlightbackground=self.colors["border"],
            highlightthickness=1
        )

        header.pack(fill="x")
        header.pack_propagate(False)

        left = tk.Frame(
            header,
            bg=self.colors["white"]
        )

        left.pack(
            side="left",
            padx=30,
            pady=17
        )

        tk.Label(
            left,
            text="Admin Dashboard",
            font=("Segoe UI", 16, "bold"),
            bg=self.colors["white"],
            fg=self.colors["text"]
        ).pack(anchor="w")

        tk.Label(
            left,
            text="Manage your business inventory",
            font=("Segoe UI", 9),
            bg=self.colors["white"],
            fg=self.colors["muted"]
        ).pack(anchor="w", pady=(3, 0))

        # Admin profile
        profile = tk.Frame(
            header,
            bg=self.colors["white"]
        )

        profile.pack(
            side="right",
            padx=30
        )

        tk.Label(
            profile,
            text="ADMIN",
            font=("Segoe UI", 9, "bold"),
            bg=self.colors["pink"],
            fg=self.colors["burgundy"],
            padx=15,
            pady=8
        ).pack()

    # ==================================
    # CLEAR CONTENT
    # ==================================

    def clear_content(self):

        for widget in self.content.winfo_children():
            widget.destroy()

    # ==================================
    # DASHBOARD OVERVIEW
    # ==================================

    def get_dashboard_data(self):
        """Read Crochet and Jewellery values, low-stock alerts and recent activity."""
        data = {
            "item_count": 0, "crochet_value": 0.0, "bracelet_value": 0.0,
            "total_value": 0.0, "low_stock_items": [], "low_stock_by_section": {},
            "employee_count": 0, "recent": [], "error": None
        }
        try:
            with connect_db() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT COUNT(*) FROM inventory_items")
                    data["item_count"] = int(cursor.fetchone()[0] or 0)

                    # Crochet value: yarn, Crochet Accessories and Crochet Tools only.
                    cursor.execute("""
                        SELECT COALESCE(SUM(
                            CASE WHEN ii.category = 'yarn' THEN
                                COALESCE((SELECT SUM(roll_count)
                                          FROM yarn_roll_groups yrg
                                          WHERE yrg.item_id = ii.item_id), 0) * ii.unit_cost
                            ELSE ii.quantity * ii.unit_cost END
                        ), 0)
                        FROM inventory_items ii
                        WHERE ii.category IN ('yarn', 'accessory')
                           OR (ii.category = 'tool' AND EXISTS (
                               SELECT 1 FROM tool_details td
                               WHERE td.item_id = ii.item_id
                           ))
                    """)
                    data["crochet_value"] = float(cursor.fetchone()[0] or 0)

                    # Jewellery value: Beads, Strings, Jewellery Accessories and Jewellery Tools.
                    cursor.execute("""
                        SELECT COALESCE(SUM(ii.quantity * ii.unit_cost), 0)
                        FROM inventory_items ii
                        WHERE ii.category IN ('bead', 'string', 'jewellery_accessory', 'charm')
                           OR (ii.category = 'tool' AND EXISTS (
                               SELECT 1 FROM jewellery_tool_details jtd
                               WHERE jtd.item_id = ii.item_id
                           ))
                    """)
                    data["bracelet_value"] = float(cursor.fetchone()[0] or 0)
                    data["total_value"] = data["crochet_value"] + data["bracelet_value"]

                    # Low-stock checks are department-aware. Tools share the legacy
                    # 'tool' category, so their detail table identifies the department.
                    cursor.execute("""
                        SELECT ii.item_id, ii.category, ii.item_name,
                               CASE WHEN ii.category = 'yarn' THEN COALESCE(
                                   (SELECT SUM(roll_count) FROM yarn_roll_groups yrg
                                    WHERE yrg.item_id = ii.item_id), 0)
                               ELSE ii.quantity END AS stock_level,
                               CASE WHEN ii.category = 'yarn' THEN 'rolls'
                                    ELSE ii.unit END AS stock_unit,
                               COALESCE(yd.yarn_type, ad.accessory_type,
                                        td.tool_type, bd.bead_type, sd.string_type,
                                        jad.accessory_type, jtd.tool_type, cd.charm_name, ii.item_name),
                               CASE
                                   WHEN ii.category = 'yarn' THEN 'Yarn'
                                   WHEN ii.category = 'accessory' THEN 'Accessories'
                                   WHEN ii.category = 'bead' THEN 'Beads'
                                   WHEN ii.category = 'string' THEN 'Strings'
                                   WHEN ii.category = 'jewellery_accessory' THEN 'Jewellery Accessories'
                                   WHEN ii.category = 'charm' THEN 'Charms'
                                   WHEN ii.category = 'tool' AND jtd.item_id IS NOT NULL THEN 'Jewellery Tools'
                                   WHEN ii.category = 'tool' AND td.item_id IS NOT NULL THEN 'Tools'
                                   ELSE 'Other'
                               END AS department_section
                        FROM inventory_items ii
                        LEFT JOIN yarn_details yd ON yd.item_id = ii.item_id
                        LEFT JOIN accessory_details ad ON ad.item_id = ii.item_id
                        LEFT JOIN tool_details td ON td.item_id = ii.item_id
                        LEFT JOIN bead_details bd ON bd.item_id = ii.item_id
                        LEFT JOIN string_details sd ON sd.item_id = ii.item_id
                        LEFT JOIN jewellery_accessory_details jad ON jad.item_id = ii.item_id
                        LEFT JOIN jewellery_tool_details jtd ON jtd.item_id = ii.item_id
                        LEFT JOIN charm_details cd ON cd.item_id = ii.item_id
                        WHERE (ii.category = 'yarn' AND COALESCE(
                                   (SELECT SUM(roll_count) FROM yarn_roll_groups yrg
                                    WHERE yrg.item_id = ii.item_id), 0) <= 5)
                           OR (ii.category IN ('accessory', 'bead', 'string', 'jewellery_accessory', 'charm')
                               AND ii.quantity <= 5)
                           OR (ii.category = 'tool' AND ii.quantity <= 5
                               AND (td.item_id IS NOT NULL OR jtd.item_id IS NOT NULL))
                        ORDER BY ii.category, ii.item_name
                    """)
                    for item_id, category, item_name, quantity, unit, display_name, section in cursor.fetchall():
                        record = {
                            "item_id": item_id, "category": category,
                            "name": item_name or display_name or "Unnamed item",
                            "quantity": float(quantity or 0), "unit": unit or "units",
                            "section": section
                        }
                        data["low_stock_items"].append(record)
                        data["low_stock_by_section"].setdefault(section, []).append(record)

                    cursor.execute("""
                        SELECT COUNT(*) FROM users
                        WHERE role = 'employee' AND is_active = TRUE
                    """)
                    data["employee_count"] = int(cursor.fetchone()[0] or 0)

                    cursor.execute("""
                        SELECT st.transaction_date, st.movement_type, ii.item_name,
                               st.quantity, ii.unit, COALESCE(u.full_name, 'System')
                        FROM stock_transactions st
                        INNER JOIN inventory_items ii ON ii.item_id = st.item_id
                        LEFT JOIN users u ON u.user_id = st.user_id
                        ORDER BY st.transaction_date DESC LIMIT 8
                    """)
                    data["recent"] = cursor.fetchall()
        except Exception as error:
            data["error"] = str(error)
        return data

    def update_low_stock_navigation(self, data):
        """Show red dots on departments and sections that contain low stock."""
        if not hasattr(self, "alert_buttons"):
            return
        sections = data.get("low_stock_by_section", {})
        crochet_alert = any(sections.get(name) for name in ("Yarn", "Accessories", "Tools"))
        jewellery_alert = any(sections.get(name) for name in
                               ("Beads", "Strings", "Jewellery Accessories",
                                "Jewellery Tools", "Charms"))
        labels = {
            "Crochet": "Crochet       ●   +" if crochet_alert else "Crochet       +",
            "Jewellery": "Jewellery       ●   +" if jewellery_alert else "Jewellery       +",
            "Crochet:Yarn": "    Yarn     ●" if sections.get("Yarn") else "    Yarn",
            "Crochet:Accessories": "    Accessories     ●" if sections.get("Accessories") else "    Accessories",
            "Crochet:Tools": "    Tools     ●" if sections.get("Tools") else "    Tools",
            "Jewellery:Beads": "    Beads     ●" if sections.get("Beads") else "    Beads",
            "Jewellery:Strings": "    Strings     ●" if sections.get("Strings") else "    Strings",
            "Jewellery:Accessories": "    Accessories     ●" if sections.get("Jewellery Accessories") else "    Accessories",
            "Jewellery:Tools": "    Tools     ●" if sections.get("Jewellery Tools") else "    Tools",
            "Jewellery:Charms": "    Charms     ●" if sections.get("Charms") else "    Charms"
        }
        for name, button in self.alert_buttons.items():
            active = (name == "Crochet" and crochet_alert) or (
                name == "Jewellery" and jewellery_alert)
            button.configure(text=labels.get(name, name),
                             fg="#FF7777" if active else "#FFFFFF")

    def show_dashboard(self):
        self.clear_content()
        data = self.get_dashboard_data()

        heading = tk.Frame(self.content, bg=self.colors["background"])
        heading.pack(fill="x")
        tk.Label(
            heading, text="Overview",
            font=("Segoe UI", 22, "bold"),
            bg=self.colors["background"], fg=self.colors["text"]
        ).pack(side="left")

        tk.Button(
            heading, text="↻ Refresh",
            command=self.show_dashboard,
            font=("Segoe UI", 9, "bold"),
            bg=self.colors["pink"], fg=self.colors["burgundy"],
            activebackground=self.colors["pink_light"],
            relief="flat", cursor="hand2", padx=14, pady=7
        ).pack(side="right")

        tk.Label(
            self.content,
            text="Live overview of your inventory and recent stock activity.",
            font=("Segoe UI", 10),
            bg=self.colors["background"], fg=self.colors["muted"]
        ).pack(anchor="w", pady=(5, 20))

        cards_frame = tk.Frame(self.content, bg=self.colors["background"])
        cards_frame.pack(fill="x")

        self.update_low_stock_navigation(data)
        if data["error"]:
            values = [
                ("Inventory Items", "—", "Could not retrieve data"),
                ("Crochet Value", "—", "Could not retrieve data"),
                ("Bracelet Value", "—", "Could not retrieve data"),
                ("Total Inventory Value", "—", "Could not retrieve data"),
                ("Low Stock", "—", "Could not retrieve data"),
                ("Employees", "—", "Could not retrieve data")
            ]
        else:
            low_items = data["low_stock_items"]
            low_summary = f'{len(low_items)} items • ' + (", ".join(
                f'{name}: {len(items)}' for name, items in data["low_stock_by_section"].items()
            ) or "No alerts")
            values = [
                ("Inventory Items", f'{data["item_count"]:,}', "Registered stock records"),
                ("Crochet Value", f'Rs {data["crochet_value"]:,.2f}', "Yarn, accessories and tools"),
                ("Bracelet Value", f'Rs {data["bracelet_value"]:,.2f}', "Beads, strings, accessories, tools and charms"),
                ("Total Inventory Value", f'Rs {data["total_value"]:,.2f}', "Crochet + Bracelet"),
                ("Low Stock", f'{len(low_items):,}', low_summary),
                ("Employees", f'{data["employee_count"]:,}', "Active employee accounts")
            ]

        for title, value, description in values:
            card = tk.Frame(
                cards_frame, bg=self.colors["white"],
                highlightbackground=self.colors["border"],
                highlightthickness=1
            )
            card.pack(side="left", fill="both", expand=True, padx=(0, 10))
            tk.Label(
                card, text=title, font=("Segoe UI", 9, "bold"),
                bg=self.colors["white"], fg=self.colors["muted"]
            ).pack(anchor="w", padx=14, pady=(15, 5))
            tk.Label(
                card, text=value, font=("Segoe UI", 19, "bold"),
                bg=self.colors["white"], fg=self.colors["burgundy"]
            ).pack(anchor="w", padx=14)
            tk.Label(
                card, text=description, font=("Segoe UI", 8),
                bg=self.colors["white"], fg=self.colors["muted"]
            ).pack(anchor="w", padx=14, pady=(4, 15))

        if data["error"]:
            tk.Label(
                self.content,
                text=f"Dashboard data could not be loaded from Neon:\n{data['error']}",
                font=("Segoe UI", 9), bg=self.colors["background"],
                fg="#A33A3A", wraplength=850, justify="left"
            ).pack(anchor="w", pady=(12, 0))

        if not data["error"] and data["low_stock_items"]:
            alerts = tk.Frame(self.content, bg=self.colors["white"],
                              highlightbackground=self.colors["border"], highlightthickness=1)
            alerts.pack(fill="x", pady=(16, 0))
            tk.Label(alerts, text="Low Stock Alerts", font=("Segoe UI", 12, "bold"),
                     bg=self.colors["white"], fg=self.colors["text"]).pack(anchor="w", padx=16, pady=(10, 5))
            for record in data["low_stock_items"]:
                line = tk.Frame(alerts, bg=self.colors["white"])
                line.pack(fill="x", padx=16, pady=2)
                tk.Label(line, text="●", fg="#D62828", bg=self.colors["white"],
                         font=("Segoe UI", 10, "bold")).pack(side="left")
                tk.Label(line, text=f'{record["name"]}  •  {record["quantity"]:,.2f} {record["unit"]} remaining',
                         fg=self.colors["text"], bg=self.colors["white"],
                         font=("Segoe UI", 9)).pack(side="left", padx=8)
                tk.Label(line, text=record.get("section", record["category"].title()),
                         fg=self.colors["muted"], bg=self.colors["white"],
                         font=("Segoe UI", 8)).pack(side="right")

        activity = tk.Frame(
            self.content, bg=self.colors["white"],
            highlightbackground=self.colors["border"],
            highlightthickness=1
        )
        activity.pack(fill="both", expand=True, pady=(24, 0))

        tk.Label(
            activity, text="Recent Stock Movements",
            font=("Segoe UI", 13, "bold"),
            bg=self.colors["white"], fg=self.colors["text"]
        ).pack(anchor="w", padx=18, pady=(16, 10))

        table_frame = tk.Frame(activity, bg=self.colors["white"])
        table_frame.pack(fill="both", expand=True, padx=14, pady=(0, 14))

        columns = ("date", "movement", "item", "quantity", "user")
        tree = ttk.Treeview(
            table_frame, columns=columns, show="headings", height=8
        )
        headings = {
            "date": ("Date / Time", 150),
            "movement": ("Movement", 115),
            "item": ("Item", 250),
            "quantity": ("Quantity", 120),
            "user": ("Recorded By", 170)
        }
        for key, (label, width) in headings.items():
            tree.heading(key, text=label)
            tree.column(key, width=width, minwidth=80, anchor="w")

        y_scroll = ttk.Scrollbar(
            table_frame, orient="vertical", command=tree.yview
        )
        tree.configure(yscrollcommand=y_scroll.set)
        tree.pack(side="left", fill="both", expand=True)
        y_scroll.pack(side="right", fill="y")

        if not data["error"] and data["recent"]:
            for record in data["recent"]:
                timestamp, movement, item_name, quantity, unit, user_name = record
                if hasattr(timestamp, "strftime"):
                    date_text = timestamp.strftime("%d %b %Y, %H:%M")
                else:
                    date_text = str(timestamp)
                tree.insert(
                    "", "end",
                    values=(
                        date_text,
                        str(movement).replace("_", " ").title(),
                        item_name or "Unnamed item",
                        f"{float(quantity or 0):,.2f} {unit or ''}".strip(),
                        user_name or "System"
                    )
                )
        elif not data["error"]:
            tk.Label(
                activity, text="No stock transactions recorded yet.",
                font=("Segoe UI", 10), bg=self.colors["white"],
                fg=self.colors["muted"]
            ).pack(anchor="w", padx=20, pady=(0, 16))

        tk.Label(
            self.content,
            text="Low-stock threshold: 5 or fewer stored stock units (rolls, packs or individual pieces).",
            font=("Segoe UI", 8, "italic"),
            bg=self.colors["background"], fg=self.colors["muted"]
        ).pack(anchor="w", pady=(10, 0))

    # ==================================
    # CATEGORY PAGES
    # ==================================

    
    def show_category(self, category):

        self.clear_content()

        if category == "Yarn":

            from desktop_app.admin.yarn import YarnPage

            self.yarn_page = YarnPage(
                self.content,
                self.colors
            )

            return

        if category == "Accessories":

            from desktop_app.admin.accessories import AccessoriesPage

            self.accessories_page = AccessoriesPage(
                self.content,
                self.colors
            )

            return

        if category == "Tools":

            from desktop_app.admin.tools import ToolsPage

            self.tools_page = ToolsPage(
                self.content,
                self.colors
            )

            return
        if category == "Beads":

            from desktop_app.admin.beads import BeadsPage

            self.beads_page = BeadsPage(
                self.content,
                self.colors
            )

            return

        if category == "Strings":
            from desktop_app.admin.strings import StringsPage
            self.strings_page = StringsPage(self.content, self.colors)
            return

        if category == "Jewellery Accessories":
            from desktop_app.admin.jewl_accessories import JewelleryAccessoriesPage
            self.jewellery_accessories_page = JewelleryAccessoriesPage(
                self.content, self.colors
            )
            return

        if category == "Jewellery Tools":
            from desktop_app.admin.jewl_tools import JewelleryToolsPage
            self.jewellery_tools_page = JewelleryToolsPage(
                self.content, self.colors
            )
            return

        if category == "Charms":
            from desktop_app.admin.charm import CharmPage
            self.charm_page = CharmPage(self.content, self.colors)
            return

        tk.Label(
            self.content,
            text=f"{category} Inventory",
            font=("Segoe UI", 22, "bold"),
            bg=self.colors["background"],
            fg=self.colors["text"]
        ).pack(anchor="w")

        tk.Label(
            self.content,
            text=f"Manage your {category.lower()} inventory.",
            font=("Segoe UI", 10),
            bg=self.colors["background"],
            fg=self.colors["muted"]
        ).pack(anchor="w", pady=(5, 20))

        tk.Label(
            self.content,
            text=f"{category} interface will be developed next.",
            font=("Segoe UI", 10),
            bg=self.colors["white"],
            fg=self.colors["muted"],
            padx=30,
            pady=40
        ).pack(fill="x", pady=20)


    # ==================================
    # OTHER PAGES
    # ==================================

    def show_page(self, page):

        self.clear_content()

        tk.Label(
            self.content,
            text=page,
            font=("Segoe UI", 22, "bold"),
            bg=self.colors["background"],
            fg=self.colors["text"]
        ).pack(anchor="w")

        tk.Label(
            self.content,
            text=f"The {page.lower()} section will be developed in a later stage.",
            font=("Segoe UI", 10),
            bg=self.colors["background"],
            fg=self.colors["muted"]
        ).pack(anchor="w", pady=10)

    # ==================================
    # MESSAGE
    # ==================================

    def show_message(self, title, message):

        messagebox.showinfo(title, message)

    # ==================================
    # LOGOUT
    # ==================================

    def logout(self):

        confirm = messagebox.askyesno(
            "Logout",
            "Are you sure you want to logout?"
        )

        if confirm:

            if self.on_logout:
                self.on_logout()
            else:
                self.root.destroy()


# ======================================
# STANDALONE DASHBOARD PREVIEW
# ======================================

if __name__ == "__main__":

    root = tk.Tk()

    app = AdminDashboard(root)

    root.mainloop()
