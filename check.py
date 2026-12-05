"""Self-test: logs in as each role and opens every main page. Prints the exact error if something is broken.
Run:  python check.py"""
import sys, traceback
try:
    import app as A
except Exception:
    traceback.print_exc()
    sys.exit("\nCould not even import app.py. Copy the error above and send it to me.")
A.app.config["PROPAGATE_EXCEPTIONS"] = True
TESTS = [("student@scms.com", "Student@123", ["/student", "/submit", "/community", "/notifications"]),
         ("head.it@scms.com", "Head@123", ["/dept", "/community"]),
         ("admin@scms.com", "Admin@123", ["/admin", "/api/stats"])]
bad = 0
for email, pw, pages in TESTS:
    c = A.app.test_client()
    with c.session_transaction() as s: s["csrf"] = "t"
    try:
        r = c.post("/login", data={"email": email, "password": pw, "csrf": "t"})
        print(f"login {email}: HTTP {r.status_code}")
    except Exception:
        print(f"FAILED at login {email}"); traceback.print_exc(); bad += 1; continue
    for p in pages:
        try:
            r = c.get(p); print(f"   {p}: HTTP {r.status_code}")
            if r.status_code >= 400: bad += 1
        except Exception:
            print(f"   {p}: FAILED"); traceback.print_exc(); bad += 1
print("\nALL GOOD - the website code and database work." if not bad else f"\n{bad} problem(s) found. Copy EVERYTHING above and send it to me.")