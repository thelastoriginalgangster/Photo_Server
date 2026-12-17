import os
import sqlite3


DB_PATH = os.path.abspath(os.environ.get("DB_PATH", "./data/app.db"))
BACKUP_PATH = os.path.abspath("back_import.db")
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)


conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

with open("schema.sql") as f:
    conn.executescript(f.read())
if os.path.exists(BACKUP_PATH):
    try:
        cursor.execute("PRAGMA foreign_keys = OFF;")
        cursor.execute("ATTACH DATABASE ? AS backup", (BACKUP_PATH,))
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")

        tables = [row[0] for row in cursor.fetchall()]

        for table in tables:
            cursor.execute("SELECT name FROM backup.sqlite_master WHERE type='table' AND name=?", (table,))
            if not cursor.fetchone():
                continue
            
            cursor.execute(f"PRAGMA main.table_info({table})")
            new_cols = {row[1] for row in cursor.fetchall()}
            
            cursor.execute(f"PRAGMA backup.table_info({table})")
            old_cols = {row[1] for row in cursor.fetchall()}

            shared = list(new_cols.intersection(old_cols))

            if shared:
                cols_str = ", ".join(shared)
                cursor.execute(f"INSERT OR IGNORE INTO main.{table} ({cols_str}) SELECT {cols_str} FROM backup.{table}")
                print(f"restored {table} with {len(shared)} columns")
        conn.commit()
        cursor.execute("DETACH DATABASE backup")
        cursor.execute("PRAGMA foreign_keys = ON;")
    except Exception as e:
        conn.rollback()
        print(f"Could not rebuild database!\nReason: {e}")
else:
    print("No backup found, creating tables...")


conn.close()
print(f"Database ready at {DB_PATH}")
