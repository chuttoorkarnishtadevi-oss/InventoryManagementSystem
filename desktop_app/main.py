import tkinter as tk
from tkinter import messagebox
import keyring

from database import connect_db

from desktop_app.authentication.login import LoginWindow
from desktop_app.authentication.security import verify_password
from desktop_app.admin.dashboard import AdminDashboard
from desktop_app.employee.dashboard import EmployeeDashboard


class InventoryApplication:

    def __init__(self):
        self.root = tk.Tk()
        self.root.withdraw()
        self.current_user = None
        self.show_login()
        self.root.deiconify()
        self.root.after(300, self.try_auto_login)
        self.root.mainloop()

    def try_auto_login(self):
        try:
            username = keyring.get_password("CraftStock", "admin_username")
            password = keyring.get_password("CraftStock", "admin_password")
            if username and password:
                print("Attempting automatic admin login...")
                self.handle_login(username, password)
            else:
                print("No saved credentials. Manual login required.")
        except Exception as error:
            print("Automatic login unavailable:", error)

    def clear_window(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    def show_login(self):
        self.clear_window()
        self.root.geometry("1100x700")
        self.root.configure(bg="#FBE7ED")
        LoginWindow(self.root, on_login=self.handle_login)

    def handle_login(self, username, password):
        try:
            with connect_db() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT user_id, username, password_hash, full_name,
                               role, is_active
                        FROM users
                        WHERE username = %s
                    """, (username,))
                    user = cursor.fetchone()

            if not user:
                messagebox.showerror("Login Failed", "Incorrect username or password.")
                return

            user_id, db_username, password_hash, full_name, role, is_active = user

            if not is_active:
                messagebox.showerror("Account Disabled", "Your account has been deactivated.")
                return

            if not verify_password(password, password_hash):
                messagebox.showerror("Login Failed", "Incorrect username or password.")
                return

            self.current_user = {
                "user_id": user_id,
                "username": db_username,
                "full_name": full_name,
                "role": role
            }

            if role == "admin":
                self.open_admin_dashboard()
            elif role == "employee":
                self.open_employee_dashboard()
            else:
                messagebox.showerror("Access Denied", "Your account has an invalid role.")
                self.current_user = None

        except Exception as error:
            messagebox.showerror("Database Error", f"Unable to authenticate:\n\n{error}")
            self.current_user = None

    def open_admin_dashboard(self):
        self.clear_window()
        self.root.geometry("1250x780")
        self.root.configure(bg="#F8F5F5")
        self.root.title(f"Craft Stock | Admin - {self.current_user['full_name']}")
        self.admin_dashboard = AdminDashboard(
            self.root,
            on_logout=self.logout,
            current_user=self.current_user
        )

    def open_employee_dashboard(self):
        self.clear_window()
        self.root.geometry("1250x800")
        self.root.minsize(1050, 680)
        self.root.configure(bg="#F8F5F5")
        self.root.title(f"Craft Stock | Employee - {self.current_user['full_name']}")
        try:
            self.employee_dashboard = EmployeeDashboard(
                self.root,
                current_user=self.current_user,
                on_logout=self.logout
            )
        except Exception as error:
            messagebox.showerror(
                "Employee Dashboard",
                f"Unable to open the employee dashboard:\n\n{error}"
            )
            self.current_user = None
            self.show_login()

    def logout(self):
        self.current_user = None
        self.show_login()

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    InventoryApplication()
