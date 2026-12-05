"""Creates the database, tables, views and the default login accounts. Run once: python init_db.py"""
import sys

import mysql.connector
from werkzeug.security import generate_password_hash

from config import DB


if input("This ERASES any existing 'scms' database. Type YES to continue: ").strip() != "YES":
    sys.exit("Cancelled.")

cfg = {k: v for k, v in DB.items() if k != "database"}
try:
    con = mysql.connector.connect(**cfg)
except mysql.connector.Error as e:
    sys.exit(
        f"\nCould not connect to MySQL: {e}\n"
        "Check the password in config.py and that MySQL is running."
    )

cur = con.cursor()
with open("schema.sql", encoding="utf-8") as schema_file:
    statements = schema_file.read().split(";")

for stmt in statements:
    stmt = "\n".join(
        line for line in stmt.splitlines() if not line.strip().startswith("--")
    ).strip()
    if not stmt:
        continue
    try:
        cur.execute(stmt)
    except mysql.connector.Error as e:
        sys.exit(f"\nSQL error: {e}\nStatement:\n{stmt[:300]}")

USERS = [
    ("Admin", "admin@scms.com", "Admin@123", "admin", None),
    ("Academics Head", "head.academics@scms.com", "Head@123", "head", 1),
    ("Hostel Head", "head.hostel@scms.com", "Head@123", "head", 2),
    ("IT Head", "head.it@scms.com", "Head@123", "head", 3),
    ("Administration Head", "head.admin@scms.com", "Head@123", "head", 4),
    ("Library Head", "head.library@scms.com", "Head@123", "head", 5),
    ("Demo Student", "student@scms.com", "Student@123", "student", None),
]

for name, email, password, role, department_id in USERS:
    cur.execute(
        "INSERT INTO users(name,email,password_hash,role,department_id) VALUES(%s,%s,%s,%s,%s)",
        (name, email, generate_password_hash(password), role, department_id),
    )

con.commit()
print("\nDatabase ready. Login accounts:")
for name, email, password, role, department_id in USERS:
    print(f"  {role:8} {email:28} {password}")

cur.close()
con.close()