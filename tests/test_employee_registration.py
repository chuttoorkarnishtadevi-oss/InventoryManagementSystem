"""Manual integration test for Craft Stock employee registration.

Run from the project root:
    python -m tests.test_employee_registration

This creates a real test employee in the configured Neon database.
Use a clearly identifiable test username and do not use a real employee's
personal details. The password is entered privately and is never printed.
"""

from getpass import getpass

from core.employees import register_employee
from repositories.employee_repository import get_employee_by_username


def main():
    print("CRAFT STOCK — EMPLOYEE REGISTRATION TEST")
    print("----------------------------------------")
    print("This test creates an employee account in your connected database.")
    confirm = input("Continue? Type YES to proceed: ").strip()

    if confirm != "YES":
        print("Cancelled. No database changes made.")
        return

    username = input("Test username (e.g. test_crochet_01): ").strip()
    if not username:
        print("Username is required.")
        return

    existing = get_employee_by_username(username)
    if existing:
        print(f"An employee with username '{username}' already exists.")
        print("Choose another username. No changes made.")
        return

    full_name = input("Test display name (e.g. Test Crochet Employee): ").strip()
    job_title = input("Job title (e.g. Test Artisan): ").strip()
    department = input("Department (crochet / jewellery / general): ").strip().lower()
    email = input("Test email (optional, press Enter to skip): ").strip() or None

    password = getpass("Temporary test password (minimum 8 characters): ")
    password_confirm = getpass("Confirm temporary password: ")

    if password != password_confirm:
        print("Passwords do not match. No account created.")
        return

    try:
        result = register_employee(
            username=username,
            password=password,
            full_name=full_name,
            job_title=job_title,
            department=department,
            email=email,
        )
    except (ValueError, PermissionError) as exc:
        print(f"Registration validation failed: {exc}")
        return
    except Exception as exc:
        print(f"Registration failed: {type(exc).__name__}: {exc}")
        print("No success is assumed. Check the database error before retrying.")
        return

    print("\nSUCCESS — employee account and profile created.")
    print(f"User ID: {result['user_id']}")
    print(f"Employee ID: {result['employee_id']}")
    print(f"Username: {username}")
    print(f"Department: {department}")
    print("Password: [not displayed]")

    saved = get_employee_by_username(username)
    if saved:
        print("Verification: employee profile successfully read back from Neon.")
    else:
        print("WARNING: registration returned IDs, but read-back verification failed.")


if __name__ == "__main__":
    main()
