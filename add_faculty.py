"""Adds the 'faculty' role + demo faculty accounts WITHOUT deleting your existing data. Run once: python add_faculty.py"""
import mysql.connector
from werkzeug.security import generate_password_hash
from config import DB
con = mysql.connector.connect(**DB); cur = con.cursor()
cur.execute("ALTER TABLE users MODIFY role ENUM('student','head','faculty','admin') NOT NULL DEFAULT 'student'")
FACULTY = [("Academics Faculty","faculty.academics@scms.com",1),("Hostel Faculty","faculty.hostel@scms.com",2),
           ("IT Faculty","faculty.it@scms.com",3),("Administration Faculty","faculty.admin@scms.com",4),("Library Faculty","faculty.library@scms.com",5)]
for n, e, d in FACULTY:
    cur.execute("INSERT IGNORE INTO users(name,email,password_hash,role,department_id) VALUES(%s,%s,%s,'faculty',%s)",
                (n, e, generate_password_hash("Faculty@123"), d))
con.commit()
print("Done. Faculty accounts (password Faculty@123):")
for n, e, d in FACULTY: print("  ", e)