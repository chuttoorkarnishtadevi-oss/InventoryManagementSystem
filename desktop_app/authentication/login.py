
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path
from PIL import Image, ImageTk


class LoginWindow:

    def __init__(self, root, on_login):
        self.root = root
        self.on_login = on_login
        self.show_password = False
        self.logo_photo = None

        self.setup_window()
        self.setup_styles()
        self.create_widgets()

    # ==================================
    # WINDOW CONFIGURATION
    # ==================================

    def setup_window(self):

        self.root.title("Craft Stock | Inventory Management System")
        self.root.geometry("1100x700")
        self.root.minsize(900, 600)
        self.root.configure(bg="#FBE7ED")

        self.root.update_idletasks()

        width = 1100
        height = 700

        x = (self.root.winfo_screenwidth() - width) // 2
        y = (self.root.winfo_screenheight() - height) // 2

        self.root.geometry(f"{width}x{height}+{x}+{y}")

    # ==================================
    # STYLES
    # ==================================

    def setup_styles(self):

        style = ttk.Style()
        style.theme_use("clam")

        style.configure(
            "Login.TEntry",
            font=("Segoe UI", 11),
            padding=12,
            fieldbackground="#FFFFFF",
            foreground="#292526",
            bordercolor="#E5DEDC"
        )

        style.configure(
            "Login.TButton",
            font=("Segoe UI", 11, "bold"),
            padding=13,
            background="#702D40",
            foreground="#FFFFFF",
            borderwidth=0
        )

        style.map(
            "Login.TButton",
            background=[
                ("active", "#542130"),
                ("pressed", "#542130")
            ]
        )

    # ==================================
    # MAIN INTERFACE
    # ==================================

    def create_widgets(self):

        # Main background
        main_frame = tk.Frame(
            self.root,
            bg="#FBE7ED"
        )

        main_frame.pack(
            fill="both",
            expand=True,
            padx=50,
            pady=30
        )

        # Login card
        card = tk.Frame(
            main_frame,
            bg="#FFFFFF",
            highlightbackground="#E8D6D8",
            highlightthickness=1
        )

        card.place(
            relx=0.5,
            rely=0.5,
            anchor="center",
            width=470,
            height=610
        )

        # ==================================
        # BUSINESS LOGO
        # ==================================

        logo_path = (
            Path(__file__).resolve().parents[1]
            / "assets"
            / "logo.jpeg"
        )

        if logo_path.exists():

            try:
                logo_image = Image.open(logo_path).convert("RGBA")
                logo_image.thumbnail((135, 135))

                self.logo_photo = ImageTk.PhotoImage(logo_image)

                logo_label = tk.Label(
                    card,
                    image=self.logo_photo,
                    bg="#FFFFFF"
                )

                logo_label.pack(pady=(12, 0))

            except Exception as error:

                print("Logo loading failed:", error)

        else:
            print("Logo not found:", logo_path)

        # ==================================
        # BRAND NAME
        # ==================================

        brand = tk.Label(
            card,
            text="C R A F T   S T O C K",
            font=("Segoe UI", 11, "bold"),
            bg="#FFFFFF",
            fg="#A58A6A"
        )

        brand.pack(pady=(3, 8))

        # Heading
        heading = tk.Label(
            card,
            text="Welcome back",
            font=("Segoe UI", 25, "bold"),
            bg="#FFFFFF",
            fg="#292526"
        )

        heading.pack()

        subtitle = tk.Label(
            card,
            text="Sign in to manage your inventory",
            font=("Segoe UI", 10),
            bg="#FFFFFF",
            fg="#898181"
        )

        subtitle.pack(pady=(8, 22))

        # ==================================
        # LOGIN FORM
        # ==================================

        form = tk.Frame(
            card,
            bg="#FFFFFF"
        )

        form.pack(
            fill="x",
            padx=55
        )

        # Username
        tk.Label(
            form,
            text="Username",
            font=("Segoe UI", 10, "bold"),
            bg="#FFFFFF",
            fg="#443B3D"
        ).pack(
            anchor="w",
            pady=(0, 8)
        )

        self.username_entry = ttk.Entry(
            form,
            style="Login.TEntry"
        )

        self.username_entry.pack(
            fill="x",
            pady=(0, 18)
        )

        # Password
        tk.Label(
            form,
            text="Password",
            font=("Segoe UI", 10, "bold"),
            bg="#FFFFFF",
            fg="#443B3D"
        ).pack(
            anchor="w",
            pady=(0, 8)
        )

        self.password_entry = ttk.Entry(
            form,
            style="Login.TEntry",
            show="*"
        )

        self.password_entry.pack(fill="x")

        # ==================================
        # SHOW PASSWORD
        # ==================================

        self.show_var = tk.BooleanVar(value=False)

        show_check = tk.Checkbutton(
            form,
            text="Show password",
            variable=self.show_var,
            command=self.toggle_password,
            font=("Segoe UI", 9),
            bg="#FFFFFF",
            fg="#777071",
            activebackground="#FFFFFF",
            selectcolor="#FFFFFF",
            cursor="hand2"
        )

        show_check.pack(
            anchor="w",
            pady=(10, 20)
        )

        # ==================================
        # SIGN IN BUTTON
        # ==================================

        login_button = ttk.Button(
            form,
            text="SIGN IN",
            style="Login.TButton",
            command=self.handle_login
        )

        login_button.pack(
            fill="x",
            pady=(0, 15)
        )

        # ==================================
        # FOOTER
        # ==================================

        footer = tk.Label(
            card,
            text="INVENTORY MANAGEMENT SYSTEM",
            font=("Segoe UI", 8),
            bg="#FFFFFF",
            fg="#A49B9C"
        )

        footer.pack(
            side="bottom",
            pady=18
        )

        # Keyboard support
        self.root.bind(
            "<Return>",
            lambda event: self.handle_login()
        )

        self.username_entry.focus_set()

    # ==================================
    # PASSWORD VISIBILITY
    # ==================================

    def toggle_password(self):

        self.show_password = self.show_var.get()

        if self.show_password:
            self.password_entry.config(show="")
        else:
            self.password_entry.config(show="*")

    # ==================================
    # LOGIN HANDLER
    # ==================================

    def handle_login(self):

        username = self.username_entry.get().strip()
        password = self.password_entry.get()

        if not username:

            messagebox.showwarning(
                "Missing Information",
                "Please enter your username."
            )

            self.username_entry.focus_set()
            return

        if not password:

            messagebox.showwarning(
                "Missing Information",
                "Please enter your password."
            )

            self.password_entry.focus_set()
            return

        # Send credentials to authentication handler
        self.on_login(username, password)
