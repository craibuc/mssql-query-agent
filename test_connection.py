import os
import pyodbc

try:

    # Read environment variables (with defaults or None)
    DB_SERVER = os.getenv("DB_SERVER", "host.docker.internal")
    DB_PORT = os.getenv("DB_PORT", "1433")
    DB_DATABASE = os.getenv("DB_DATABASE", "master")
    DB_USERNAME = os.getenv("DB_USERNAME", "sa")
    DB_PASSWORD = os.getenv("DB_PASSWORD")

    # Create connection string
    conn_str = (
        "DRIVER={FreeTDS};"
        "TDS_Version=7.4;"
        f"SERVER={DB_SERVER};"
        f"PORT={DB_PORT};"
        f"DATABASE={DB_DATABASE};"
        f"UID={DB_USERNAME};"
        f"PWD={DB_PASSWORD};"
        "Encrypt=no;"
    )

    print("Connecting to database...")
    conn = pyodbc.connect(conn_str, timeout=5)
    cursor = conn.cursor()

    # Test query
    cursor.execute("SELECT @@VERSION;")
    row = cursor.fetchone()
    print("✅ Connection successful!")
    print("SQL Server version:", row[0])

except Exception as e:
    print("❌ Connection failed:")
    print(e)

finally:
    try:
        conn.close()
    except:
        pass
