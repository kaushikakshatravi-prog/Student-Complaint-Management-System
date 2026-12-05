import os, uuid, hmac
from functools import wraps
import mysql.connector
from flask import (Flask, render_template, request, redirect, session, flash, jsonify,
                   send_from_directory, abort)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime
import config, nlp

BASE = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__)
app.secret_key = config.SECRET_KEY
app.config.update(UPLOAD_FOLDER=os.path.join(BASE, "uploads"), MAX_CONTENT_LENGTH=5*1024*1024, SESSION_COOKIE_SAMESITE="Lax")
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
ALLOWED = {"png","jpg","jpeg","pdf"}
PRIORITIES = ["Low","Medium","High","Urgent"]
HEAD_STATUSES = ["In Review","In Progress","Resolved"]

def q(sql, args=(), one=False, commit=False):
    con = mysql.connector.connect(**config.DB); cur = con.cursor(dictionary=True)
    try:
        cur.execute(sql, args)
        if commit: con.commit(); return cur.lastrowid
        return cur.fetchone() if one else cur.fetchall()
    finally:
        cur.close(); con.close()

def notify(uid, msg):
    if uid: q("INSERT INTO notifications(user_id,message) VALUES(%s,%s)", (uid, msg[:250]), commit=True)

def login_required(*roles):
    def deco(f):
        @wraps(f)
        def w(*a, **k):
            if "uid" not in session:
                return redirect("/admin/login" if request.path.startswith("/admin") else "/faculty/login" if request.path.startswith("/dept") else "/login")
            if roles and session["role"] not in roles: abort(403)
            return f(*a, **k)
        return w
    return deco

@app.before_request
def csrf_protect():
    session.setdefault("csrf", uuid.uuid4().hex)
    if request.method == "POST" and not request.is_json:
        if request.form.get("csrf") != session["csrf"]: abort(400, "Invalid or missing security token. Go back and refresh the page.")

@app.context_processor
def inject():
    unread = 0
    if "uid" in session:
        unread = q("SELECT COUNT(*) n FROM notifications WHERE user_id=%s AND is_read=0", (session["uid"],), one=True)["n"]
    return dict(csrf=session.get("csrf",""), unread=unread)

@app.errorhandler(403)
def e403(e): return "<h2>403 - You are not allowed to view this page.</h2><a href='/'>Home</a>", 403
@app.errorhandler(404)
def e404(e): return "<h2>404 - Not found.</h2><a href='/'>Home</a>", 404
@app.errorhandler(413)
def e413(e): flash("File too large (max 5 MB)."); return redirect("/submit")

HOME = {"student":"/student","head":"/dept","faculty":"/dept","admin":"/admin"}
@app.route("/")
def index():
    if session.get("role") in HOME: return redirect(HOME[session["role"]])
    return render_template("home.html")

REGISTER = {"student": ("student", "Student Registration", None),
            "faculty": ("faculty", "Faculty Registration", "FACULTY_CODE"),
            "admin":   ("admin",   "Admin Registration",   "ADMIN_CODE")}
LOGIN_URL = {"student": "/login", "faculty": "/faculty/login", "admin": "/admin/login"}

def do_register(portal):
    role, title, code_key = REGISTER[portal]
    need_code = bool(getattr(config, "REQUIRE_CODES", False) and code_key)
    if request.method == "POST":
        name, email, pw = request.form["name"].strip(), request.form["email"].strip().lower(), request.form["password"]
        code = request.form.get("code", "").strip()
        if len(name) < 2 or "@" not in email or len(pw) < 8:
            flash("Enter a valid name, email and a password of at least 8 characters.")
        elif need_code and not hmac.compare_digest(code.encode(), str(getattr(config, code_key)).encode()):
            flash("Wrong registration code. Ask the administrator for the correct code.")
        elif q("SELECT id FROM users WHERE email=%s", (email,), one=True):
            flash("This email is already registered.")
        else:
            q("INSERT INTO users(name,email,password_hash,role) VALUES(%s,%s,%s,%s)", (name, email, generate_password_hash(pw), role), commit=True)
            flash("Account created. Please login."); return redirect(LOGIN_URL[portal])
    return render_template("register.html", title=title, portal=portal, need_code=need_code, login_url=LOGIN_URL[portal])

@app.route("/register", methods=["GET","POST"])
def register(): return do_register("student")

@app.route("/faculty/register", methods=["GET","POST"])
def faculty_register(): return do_register("faculty")

@app.route("/admin/register", methods=["GET","POST"])
def admin_register(): return do_register("admin")

PORTALS = {"student": (["student"], "Student Login"),
           "faculty": (["head","faculty"], "Faculty / Department Head Login"),
           "admin": (["admin"], "Admin Login")}

def do_login(portal):
    roles, title = PORTALS[portal]
    if request.method == "POST":
        u = q("SELECT * FROM users WHERE email=%s", (request.form["email"].strip().lower(),), one=True)
        if not u or not check_password_hash(u["password_hash"], request.form["password"]):
            flash("Invalid email or password.")
        elif u["role"] not in roles:
            flash(f"This account cannot log in on this page. It is registered as: {u['role']}.")
        else:
            session.clear(); session.update(uid=u["id"], role=u["role"], name=u["name"], dept=u["department_id"], csrf=uuid.uuid4().hex)
            return redirect(HOME[u["role"]])
    return render_template("login.html", title=title, portal=portal)

@app.route("/login", methods=["GET","POST"])
def login(): return do_login("student")

@app.route("/faculty/login", methods=["GET","POST"])
def faculty_login(): return do_login("faculty")

@app.route("/admin/login", methods=["GET","POST"])
def admin_login(): return do_login("admin")

@app.route("/logout")
def logout(): session.clear(); return redirect("/login")

def filters(base, args, extra=()):
    sql, p = base, list(extra)
    for col, key in (("c.complaint_code","code"),("c.category_id","category"),("c.department_id","department"),
                     ("c.priority","priority"),("c.status","status")):
        if args.get(key): sql += f" AND {col}=%s"; p.append(args[key].strip())
    if args.get("from"): sql += " AND DATE(c.created_at)>=%s"; p.append(args["from"])
    if args.get("to"): sql += " AND DATE(c.created_at)<=%s"; p.append(args["to"])
    return sql, p

def lookups(): return dict(cats=q("SELECT * FROM categories ORDER BY name"), depts=q("SELECT * FROM departments"))

def load_complaint(cid):
    c = q("SELECT c.*,d.name dept,cat.name cat,u.name uname FROM complaints c JOIN departments d ON d.id=c.department_id "
          "JOIN categories cat ON cat.id=c.category_id JOIN users u ON u.id=c.user_id WHERE c.id=%s", (cid,), one=True)
    if not c: abort(404)
    r = session["role"]
    if r == "student" and c["user_id"] != session["uid"] and not c["is_community"]: abort(403)
    if r in ("head","faculty") and c["department_id"] != session["dept"]: abort(403)
    return c

# ---------------- Student ----------------
@app.route("/student")
@login_required("student")
def student():
    sql, p = filters("SELECT c.*,d.name dept,cat.name cat FROM complaints c JOIN departments d ON d.id=c.department_id "
                     "JOIN categories cat ON cat.id=c.category_id WHERE c.user_id=%s", request.args, (session["uid"],))
    rows = q(sql + " ORDER BY c.created_at DESC", p)
    notes = q("SELECT * FROM notifications WHERE user_id=%s ORDER BY created_at DESC LIMIT 6", (session["uid"],))
    return render_template("student.html", rows=rows, notes=notes, **lookups())

@app.route("/submit", methods=["GET","POST"])
@login_required("student")
def submit():
    if request.method == "POST":
        f = request.form
        cat = q("SELECT * FROM categories WHERE id=%s", (f.get("category"),), one=True)
        pr, title, desc = f.get("priority"), f.get("title","").strip()[:150], f.get("description","").strip()
        if not cat or pr not in PRIORITIES or len(title) < 5 or len(desc) < 20:
            flash("Choose a category and priority; title needs 5+ and description 20+ characters."); return redirect("/submit")
        fn, file = None, request.files.get("attachment")
        if file and file.filename:
            if file.filename.rsplit(".",1)[-1].lower() not in ALLOWED:
                flash("Only png, jpg, jpeg or pdf files are allowed."); return redirect("/submit")
            fn = f"{uuid.uuid4().hex}_{secure_filename(file.filename)}"
            file.save(os.path.join(app.config["UPLOAD_FOLDER"], fn))
        dept = cat["department_id"]                                   # automatic routing
        anon = 1 if (cat["sensitive"] or f.get("anonymous")) else 0   # sensitive => always confidential
        comm = 1 if (f.get("community") and not cat["sensitive"]) else 0
        code = "CMP" + datetime.now().strftime("%y%m%d") + uuid.uuid4().hex[:5].upper()
        cid = q("INSERT INTO complaints(complaint_code,user_id,category_id,department_id,priority,title,description,is_anonymous,is_community,attachment)"
                " VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", (code, session["uid"], cat["id"], dept, pr, title, desc, anon, comm, fn), commit=True)
        q("INSERT INTO updates(complaint_id,status,message) VALUES(%s,'Submitted','Complaint registered')", (cid,), commit=True)
        for h in q("SELECT id FROM users WHERE role IN ('head','faculty') AND department_id=%s", (dept,)): notify(h["id"], f"New {pr} complaint {code}")
        notify(session["uid"], f"Your complaint {code} was submitted.")
        flash(f"Complaint submitted. Your complaint ID is {code}"); return redirect("/student")
    return render_template("submit.html", **lookups())

@app.route("/api/suggest", methods=["POST"])
@login_required()
def api_suggest():
    d = request.get_json(silent=True) or {}
    r = nlp.suggest(d.get("title",""), d.get("description",""))
    c = q("SELECT c.id,d.name dept FROM categories c JOIN departments d ON d.id=c.department_id WHERE c.name=%s", (r["category"],), one=True)
    r.update(category_id=c["id"], department=c["dept"]); return jsonify(r)

@app.route("/complaint/<int:cid>")
@login_required()
def detail(cid):
    c = load_complaint(cid)
    if c["is_anonymous"] and session["role"] != "admin" and c["user_id"] != session["uid"]: c["uname"] = "Anonymous"
    return render_template("detail.html", c=c, ups=q("SELECT * FROM updates WHERE complaint_id=%s ORDER BY created_at", (cid,)),
                           fb=q("SELECT * FROM feedback WHERE complaint_id=%s", (cid,), one=True), head_statuses=HEAD_STATUSES)

@app.route("/attachment/<int:cid>")
@login_required()
def attachment(cid):
    c = load_complaint(cid)
    if not c["attachment"]: abort(404)
    return send_from_directory(app.config["UPLOAD_FOLDER"], c["attachment"])

@app.route("/feedback/<int:cid>", methods=["POST"])
@login_required("student")
def feedback(cid):
    c = q("SELECT id FROM complaints WHERE id=%s AND user_id=%s AND status='Resolved'", (cid, session["uid"]), one=True)
    rating = request.form.get("rating","")
    if c and rating in ("1","2","3","4","5"):
        q("REPLACE INTO feedback(complaint_id,rating,comment) VALUES(%s,%s,%s)", (cid, int(rating), request.form.get("comment","")[:500]), commit=True)
        flash("Thank you for your feedback.")
    return redirect(f"/complaint/{cid}")

# ---------------- Community ----------------
@app.route("/community")
@login_required()
def community():
    rows = q("SELECT c.*,cat.name cat,(SELECT COUNT(*) FROM votes v WHERE v.complaint_id=c.id) votes FROM complaints c "
             "JOIN categories cat ON cat.id=c.category_id WHERE c.is_community=1 ORDER BY votes DESC, c.created_at DESC")
    mine = {v["complaint_id"] for v in q("SELECT complaint_id FROM votes WHERE user_id=%s", (session["uid"],))}
    return render_template("community.html", rows=rows, mine=mine)

@app.route("/vote/<int:cid>", methods=["POST"])
@login_required("student")
def vote(cid):
    if not q("SELECT id FROM complaints WHERE id=%s AND is_community=1", (cid,), one=True): abort(404)
    try: q("INSERT INTO votes VALUES(%s,%s)", (cid, session["uid"]), commit=True)
    except mysql.connector.Error: flash("You already voted for this.")
    n = q("SELECT COUNT(*) n FROM votes WHERE complaint_id=%s", (cid,), one=True)["n"]
    if n >= config.VOTES_TO_PROMOTE:
        q("UPDATE complaints SET priority='High' WHERE id=%s AND priority IN('Low','Medium')", (cid,), commit=True)
    return redirect("/community")

# ---------------- Department head ----------------
def summary(dept_id=None):
    w, a = ("WHERE department_id=%s", (dept_id,)) if dept_id else ("", ())
    pr = {r["priority"]: r["n"] for r in q(f"SELECT priority,COUNT(*) n FROM complaints {w} GROUP BY priority", a)}
    st = {r["status"]: r["n"] for r in q(f"SELECT status,COUNT(*) n FROM complaints {w} GROUP BY status", a)}
    return dict(pr=pr, st=st)

@app.route("/dept")
@login_required("head","faculty")
def dept():
    if not session.get("dept"):
        if session["role"] == "faculty": return redirect("/faculty/department")
        abort(403)
    sql, p = filters("SELECT c.*,d.name dept,cat.name cat FROM complaints c JOIN departments d ON d.id=c.department_id "
                     "JOIN categories cat ON cat.id=c.category_id WHERE c.department_id=%s", request.args, (session["dept"],))
    rows = q(sql + " ORDER BY FIELD(c.priority,'Urgent','High','Medium','Low'), c.created_at", p)  # urgent first
    name = q("SELECT name FROM departments WHERE id=%s", (session["dept"],), one=True)
    return render_template("dept.html", rows=rows, summary=summary(session["dept"]), dept_name=name["name"] if name else "", **lookups())

@app.route("/faculty/department", methods=["GET","POST"])
@login_required("faculty")
def choose_department():
    if session.get("dept"): return redirect("/dept")        # can be chosen only once; admin can change it later
    if request.method == "POST":
        d = request.form.get("department")
        if q("SELECT id FROM departments WHERE id=%s", (d,), one=True):
            q("UPDATE users SET department_id=%s WHERE id=%s", (d, session["uid"]), commit=True)
            session["dept"] = int(d); flash("Department saved."); return redirect("/dept")
        flash("Please choose a department.")
    return render_template("choose_department.html", depts=q("SELECT * FROM departments"))

@app.route("/complaint/<int:cid>/status", methods=["POST"])
@login_required("head","faculty","admin")
def update_status(cid):
    c = load_complaint(cid)
    s, m = request.form.get("status"), request.form.get("message","").strip()[:500]
    if s not in HEAD_STATUSES or not m: flash("Choose a status and write a note."); return redirect(f"/complaint/{cid}")
    q("UPDATE complaints SET status=%s WHERE id=%s", (s, cid), commit=True)
    q("INSERT INTO updates(complaint_id,status,message) VALUES(%s,%s,%s)", (cid, s, m), commit=True)
    notify(c["user_id"], f"{c['complaint_code']} is now {s}: {m}")
    flash("Status updated."); return redirect(f"/complaint/{cid}")

# ---------------- Admin ----------------
def stats():
    return dict(by_dept=q("SELECT * FROM v_dept_workload"),
        top=q("SELECT cat.name,COUNT(*) n FROM complaints c JOIN categories cat ON cat.id=c.category_id GROUP BY cat.name ORDER BY n DESC LIMIT 5"),
        status=q("SELECT status,COUNT(*) n FROM complaints GROUP BY status"),
        sat=q("SELECT ROUND(AVG(rating),2) a FROM feedback", one=True)["a"],
        hours=q("SELECT ROUND(AVG(TIMESTAMPDIFF(HOUR,created_at,updated_at)),1) a FROM complaints WHERE status='Resolved'", one=True)["a"],
        total=q("SELECT COUNT(*) n FROM complaints", one=True)["n"],
        matrix=q("SELECT d.name department,SUM(c.priority='Urgent') p_urgent,SUM(c.priority='High') p_high,SUM(c.priority='Medium') p_medium,"
                 "SUM(c.priority='Low') p_low FROM complaints c JOIN departments d ON d.id=c.department_id GROUP BY d.name"))

@app.route("/admin")
@login_required("admin")
def admin():
    sql, p = filters("SELECT c.*,d.name dept,cat.name cat FROM complaints c JOIN departments d ON d.id=c.department_id "
                     "JOIN categories cat ON cat.id=c.category_id WHERE 1=1", request.args)
    return render_template("admin.html", rows=q(sql + " ORDER BY c.created_at DESC", p), stats=stats(), summary=summary(), **lookups())

@app.route("/api/stats")
@login_required("admin")
def api_stats(): return jsonify(stats())

@app.route("/admin/users", methods=["POST"])
@login_required("admin")
def set_role():
    email, role, dept = request.form["email"].strip().lower(), request.form["role"], request.form.get("department") or None
    if role not in ("student","head","faculty","admin") or (role in ("head","faculty") and not dept): flash("Head and faculty accounts need a department.")
    elif not q("SELECT id FROM users WHERE email=%s", (email,), one=True): flash("No user with that email.")
    else:
        q("UPDATE users SET role=%s,department_id=%s WHERE email=%s", (role, dept if role in ("head","faculty") else None, email), commit=True)
        flash(f"{email} is now {role}.")
    return redirect("/admin")

# ---------------- Notifications ----------------
@app.route("/notifications")
@login_required()
def notifications():
    rows = q("SELECT * FROM notifications WHERE user_id=%s ORDER BY created_at DESC LIMIT 100", (session["uid"],))
    q("UPDATE notifications SET is_read=1 WHERE user_id=%s", (session["uid"],), commit=True)
    return render_template("notes.html", rows=rows)

# ---------------- Automatic escalation ----------------
def escalate():
    for pr, hours in config.SLA_HOURS.items():
        for c in q("SELECT id,complaint_code,user_id FROM complaints WHERE status<>'Resolved' AND priority=%s AND "
                   "TIMESTAMPDIFF(HOUR, IF(escalation_level>0, updated_at, created_at), NOW()) >= %s", (pr, hours)):
            q("UPDATE complaints SET status='Escalated',escalation_level=escalation_level+1 WHERE id=%s", (c["id"],), commit=True)
            q("INSERT INTO updates(complaint_id,status,message) VALUES(%s,'Escalated','Auto-escalated: not resolved within the time limit')", (c["id"],), commit=True)
            for a in q("SELECT id FROM users WHERE role='admin'"): notify(a["id"], f"{c['complaint_code']} was escalated")
            notify(c["user_id"], f"{c['complaint_code']} has been escalated to the administrator.")

if __name__ == "__main__":
    sched = BackgroundScheduler(daemon=True)
    sched.add_job(escalate, "interval", minutes=config.ESCALATION_CHECK_MINUTES)
    sched.start()
    app.run(debug=False, use_reloader=False)