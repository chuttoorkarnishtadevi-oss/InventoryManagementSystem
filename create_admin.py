
from getpass import getpass

from database import connect_db
from desktop_app.authentication.security import hash_password


def create_admin():

    print("\n===== CRAFT STOCK ADMIN SETUP =====\n")

    username = input("Admin username: ").strip()
    full_name = input("Admin full name: ").strip()

    if not username or not full_name:
        print("Username and full name are required.")
        return

    password = getpass("Admin password: ")
    confirm_password = getpass("Confirm password: ")

    if len(password) < 12:
        print("Password must contain at least 12 characters.")
        return

    if password != confirm_password:
        print("Passwords do not match.")
        return

    password_hash = hash_password(password)

    try:

        with connect_db() as conn:

            with conn.cursor() as cursor:

                cursor.execute("""
                    INSERT INTO users (
                        username,
                        password_hash,
                        full_name,
                        role,
                        is_active
                    )
                    VALUES (%s, %s, %s, 'admin', TRUE)
                    ON CONFLICT (username) DO NOTHING
                    RETURNING user_id
                """, (
                    username,
                    password_hash,
                    full_name
                ))

                result = cursor.fetchone()

                if result:
                    print("\nAdmin account created successfully!")
                    print("Admin ID:", result[0])
                else:
                    print("\nThat username already exists.")

    except Exception as error:
        print("\nDatabase error:", error)


if __name__ == "__main__":
    create_admin()
