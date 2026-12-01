from database import connect_db


try:
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT current_database(), version();
    """)

    result = cursor.fetchone()

    print("Successfully connected to Neon!")
    print("Database:", result[0])
    print("PostgreSQL:", result[1].split(",")[0])

    cursor.close()
    conn.close()

except Exception as e:
    print("Connection test failed:", e)