import os
import sqlite3


DB_PATH = os.path.abspath(os.environ.get("DB_PATH", "./data/app.db"))
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

conn = sqlite3.connect(DB_PATH)
with open("schema.sql") as f:
  conn.executescript(f.read())
conn.commit()
conn.close()

print("Database ready at /data/app.db")
