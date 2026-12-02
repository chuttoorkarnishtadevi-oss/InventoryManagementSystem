
from getpass import getpass

import keyring

from database import connect_db
from desktop_app.authentication.security import verify_password


SERVICE = "CraftStock"


def save_admin_credentials():

    print("\n===== CRAFT STOCK AUTO LOGIN SETUP =====\n")

    username = input("Admin username: ").strip()
    password = getpass("Admin password: ")

    try:
        with connect_db() as conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    SELECT password_hash, role, is_active
                    FROM users
                    WHERE username = %s
                """, (username,))

                user = cursor.fetchone()

        if not user:
            print("Admin account not found.")
            return

        password_hash, role, is_active = user

        if role != "admin" or not is_active:
            print("This is not an active admin account.")
            return

        if not verify_password(password, password_hash):
            print("Incorrect password.")
            return

        keyring.set_password(
            SERVICE, "admin_username", username
        )

        keyring.set_password(
            SERVICE, "admin_password", password
        )

        print("\nAutomatic Admin login configured successfully!")

    except Exception as error:
        print("\nSetup failed:", error)


if __name__ == "__main__":
    save_admin_credentials()
