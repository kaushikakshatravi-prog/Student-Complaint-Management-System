# ===== EDIT ONLY THIS FILE FOR SETTINGS =====
DB = dict(host="localhost", port=3306, user="root",
          password="akshat@123",   # <-- put your MySQL root password here
          database="scms")
SECRET_KEY = "change-this-to-any-long-random-text"
# Hours allowed before a complaint is auto-escalated (per priority)
SLA_HOURS = {"Urgent": 24, "High": 48, "Medium": 96, "Low": 168}
ESCALATION_CHECK_MINUTES = 30
VOTES_TO_PROMOTE = 10