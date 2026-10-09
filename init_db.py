import os
import sqlite3

os.makedirs("data", exist_ok=True)

conn = sqlite3.connect("data/app.db")
with open("schema.sql") as f:
  conn.executescript(f.read())
conn.commit()
conn.close()

print("Database ready at data/app.db")
