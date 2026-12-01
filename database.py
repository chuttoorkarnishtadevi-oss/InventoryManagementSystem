import os
import psycopg
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")


def connect_db():
    if not DATABASE_URL:
        raise ValueError("DATABASE_URL is not configured.")

    try:
        conn = psycopg.connect(DATABASE_URL)
        return conn

    except psycopg.Error as e:
        print("Database connection failed:", e)
        raise