"""OPTIONAL: fills the database with ~80 demo complaints so Power BI has data. Run: python seed_demo.py"""
import random, uuid
from datetime import datetime, timedelta
import mysql.connector
from werkzeug.security import generate_password_hash
from config import DB
con = mysql.connector.connect(**DB); cur = con.cursor(dictionary=True)
TITLES = {"Exam/Grades":["Marks not updated in portal","Wrong grade in semester result"],"Faculty Issue":["Classes not conducted regularly","Syllabus not completed"],
 "Hostel Maintenance":["Water leakage in bathroom","Room fan not working"],"Ragging":["Juniors being threatened by seniors"],"Harassment":["Inappropriate behaviour reported"],
 "Wi-Fi/Network":["Wi-Fi very slow in library block","Lab computers have no internet"],"Fees/Admin":["Fee receipt not generated","Scholarship not credited"],
 "Library Resources":["Required books unavailable","Journal access not working"]}
for i in range(1, 9):
    cur.execute("INSERT IGNORE INTO users(name,email,password_hash,role) VALUES(%s,%s,%s,'student')",
                (f"Student {i}", f"student{i}@scms.com", generate_password_hash("Student@123")))
con.commit()
cur.execute("SELECT id FROM users WHERE email LIKE 'student%@scms.com'"); students = [r["id"] for r in cur.fetchall()]
cur.execute("SELECT * FROM categories"); cats = cur.fetchall()
now = datetime.now()
for _ in range(80):
    cat = random.choice(cats); uid = random.choice(students)
    created = now - timedelta(days=random.randint(0, 90), hours=random.randint(0, 23))
    pr = random.choices(["Low","Medium","High","Urgent"], [3,4,2,1])[0] if not cat["sensitive"] else "Urgent"
    age_days = (now - created).days
    status = random.choices(["Resolved","In Progress","In Review","Submitted","Escalated"], [6 if age_days > 10 else 1, 2, 2, 2 if age_days < 10 else 0, 1])[0]
    updated = min(now, created + timedelta(hours=random.randint(6, 200))) if status == "Resolved" else created + timedelta(hours=random.randint(1, 30))
    comm = 1 if (not cat["sensitive"] and random.random() < 0.25) else 0
    title = random.choice(TITLES[cat["name"]])
    code = "CMP" + created.strftime("%y%m%d") + uuid.uuid4().hex[:5].upper()
    cur.execute("INSERT INTO complaints(complaint_code,user_id,category_id,department_id,priority,title,description,status,is_anonymous,is_community,escalation_level,created_at,updated_at)"
                " VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (code, uid, cat["id"], cat["department_id"], pr, title, title + ". This issue has been affecting students for several days and needs attention.",
                 status, cat["sensitive"], comm, 1 if status == "Escalated" else 0, created, updated))
    cid = cur.lastrowid
    cur.execute("INSERT INTO updates(complaint_id,status,message,created_at) VALUES(%s,'Submitted','Complaint registered',%s)", (cid, created))
    if status == "Resolved":
        cur.execute("INSERT INTO feedback(complaint_id,rating,comment) VALUES(%s,%s,'Demo feedback')", (cid, random.choices([1,2,3,4,5],[1,1,2,4,4])[0]))
    if comm:
        for v in random.sample(students, random.randint(0, len(students))): cur.execute("INSERT IGNORE INTO votes VALUES(%s,%s)", (cid, v))
con.commit(); print("Added 80 demo complaints.")