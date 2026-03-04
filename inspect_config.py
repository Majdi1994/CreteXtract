
import sqlite3
import json
import os

DB_PATH = os.path.join(os.getcwd(), "minimal_modular", "app.db")

def inspect_config():
    if not os.path.exists(DB_PATH):
        print(f"Database not found at {DB_PATH}")
        return

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    print("Checking config table entries for 'model' keys...")
    try:
        cur.execute("SELECT key, value, allowed_values FROM config WHERE key LIKE '%model%'")
        rows = cur.fetchall()
        with open("config_dump.txt", "w") as f:
            for row in rows:
                f.write(f"Key: {row['key']}\n")
                f.write(f"Value: {row['value']}\n")
                f.write(f"Allowed Values: {row['allowed_values']}\n")
                f.write("-" * 20 + "\n")
        print("Dumped to config_dump.txt")
    except Exception as e:
        print(f"Error querying config: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    inspect_config()
