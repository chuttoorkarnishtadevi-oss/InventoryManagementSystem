
import tkinter as tk
from tkinter import messagebox


class AdminDashboard:

    def __init__(self, root, on_logout=None):

        self.root = root
        self.on_logout = on_logout

        self.colors = {
            "background": "#F8F5F5",
            "white": "#FFFFFF",
            "burgundy": "#702D40",
            "burgundy_dark": "#542130",
            "pink": "#FBE7ED",
            "pink_light": "#F9F0F2",
            "gold": "#B49A72",
            "text": "#30292B",
            "muted": "#93898B",
            "border": "#EAE1E3"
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

        # Crochet expandable menu
        self.crochet_button = self.nav_button(
            "Crochet       +",
            self.toggle_crochet
        )

        self.crochet_menu = tk.Frame(
            self.sidebar,
            bg=self.colors["burgundy_dark"]
        )

        self.crochet_open = False

        self.sub_nav_button(
            "Yarn",
            lambda: self.show_category("Yarn")
        )

        self.sub_nav_button(
            "Accessories",
            lambda: self.show_category("Accessories")
        )

        self.sub_nav_button(
            "Tools",
            lambda: self.show_category("Tools")
        )

        # Other navigation
        self.nav_button(
            "Employees",
            lambda: self.show_page("Employees")
        )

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

    def sub_nav_button(self, text, command):

        button = tk.Button(
            self.crochet_menu,
            text="    " + text,
            command=command,
            font=("Segoe UI", 9),
            bg=self.colors["burgundy_dark"],
            fg="#F5E7EB",
            activebackground="#92566A",
            activeforeground="#FFFFFF",
            relief="flat",
            bd=0,
            cursor="hand2",
            anchor="w",
            padx=22,
            pady=10
        )

        button.pack(fill="x")

    # ==================================
    # CROCHET SUBMENU
    # ==================================

    def toggle_crochet(self):

        if self.crochet_open:

            self.crochet_menu.pack_forget()
            self.crochet_open = False

        else:

            self.crochet_menu.pack(
                fill="x",
                padx=8
            )

            self.crochet_open = True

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

    def show_dashboard(self):

        self.clear_content()

        tk.Label(
            self.content,
            text="Overview",
            font=("Segoe UI", 22, "bold"),
            bg=self.colors["background"],
            fg=self.colors["text"]
        ).pack(anchor="w")

        tk.Label(
            self.content,
            text="Here's an overview of your inventory.",
            font=("Segoe UI", 10),
            bg=self.colors["background"],
            fg=self.colors["muted"]
        ).pack(anchor="w", pady=(5, 22))

        # Summary cards
        cards_frame = tk.Frame(
            self.content,
            bg=self.colors["background"]
        )

        cards_frame.pack(fill="x")

        cards = [
            ("Inventory Items", "—", "Total registered items"),
            ("Inventory Value", "—", "Total stock value"),
            ("Low Stock", "—", "Items needing attention"),
            ("Employees", "—", "Registered employees")
        ]

        for title, value, description in cards:

            card = tk.Frame(
                cards_frame,
                bg=self.colors["white"],
                highlightbackground=self.colors["border"],
                highlightthickness=1
            )

            card.pack(
                side="left",
                fill="both",
                expand=True,
                padx=(0, 12)
            )

            tk.Label(
                card,
                text=title,
                font=("Segoe UI", 9, "bold"),
                bg=self.colors["white"],
                fg=self.colors["muted"]
            ).pack(anchor="w", padx=15, pady=(18, 5))

            tk.Label(
                card,
                text=value,
                font=("Segoe UI", 23, "bold"),
                bg=self.colors["white"],
                fg=self.colors["burgundy"]
            ).pack(anchor="w", padx=15)

            tk.Label(
                card,
                text=description,
                font=("Segoe UI", 8),
                bg=self.colors["white"],
                fg=self.colors["muted"]
            ).pack(anchor="w", padx=15, pady=(4, 18))

        # Recent activity
        activity = tk.Frame(
            self.content,
            bg=self.colors["white"],
            highlightbackground=self.colors["border"],
            highlightthickness=1
        )

        activity.pack(
            fill="both",
            expand=True,
            pady=(28, 0)
        )

        tk.Label(
            activity,
            text="Recent Stock Movements",
            font=("Segoe UI", 13, "bold"),
            bg=self.colors["white"],
            fg=self.colors["text"]
        ).pack(anchor="w", padx=20, pady=(20, 8))

        tk.Label(
            activity,
            text="No stock transactions recorded yet.",
            font=("Segoe UI", 10),
            bg=self.colors["white"],
            fg=self.colors["muted"]
        ).pack(anchor="w", padx=20, pady=15)

        tk.Label(
            self.content,
            text="Dashboard data will be connected to Neon PostgreSQL.",
            font=("Segoe UI", 9, "italic"),
            bg=self.colors["background"],
            fg=self.colors["muted"]
        ).pack(anchor="w", pady=15)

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

        tk.Label(
            self.content,
            text=f"{category} Inventory",
            font=("Segoe UI", 22, "bold"),
            bg=self.colors["background"],
            fg=self.colors["text"]
        ).pack(anchor="w")

        tk.Label(
            self.content,
            text=f"Manage your crochet {category.lower()} stock.",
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
