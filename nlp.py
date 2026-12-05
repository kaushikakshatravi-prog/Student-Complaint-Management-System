"""NLP helper: predicts category and priority from complaint text and gives writing tips.
Small demo model (TF-IDF + Logistic Regression). Improve it by adding real labelled complaints to SEED."""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

SEED = [
 ("exam marks wrong result grade not updated in portal","Exam/Grades","Medium"),
 ("semester result revaluation answer sheet marks missing","Exam/Grades","Medium"),
 ("professor not taking classes teaching quality poor","Faculty Issue","Medium"),
 ("faculty rude behaviour in class syllabus not completed","Faculty Issue","Medium"),
 ("hostel room fan broken water leakage bathroom","Hostel Maintenance","Medium"),
 ("hostel mess food quality bad room cleaning not done","Hostel Maintenance","Low"),
 ("seniors are ragging juniors forcing threatening","Ragging","Urgent"),
 ("ragging in hostel humiliating new students","Ragging","Urgent"),
 ("sexual harassment inappropriate behaviour touching","Harassment","Urgent"),
 ("bullying abuse mental harassment threatening messages","Harassment","Urgent"),
 ("wifi internet not working slow network computer lab","Wi-Fi/Network","Low"),
 ("college portal login not working server down email","Wi-Fi/Network","Medium"),
 ("fee payment receipt not generated scholarship not credited","Fees/Admin","High"),
 ("bonafide certificate delay id card admission documents","Fees/Admin","Medium"),
 ("library books not available journals access issue","Library Resources","Low"),
 ("library closed early study room seats fine wrongly charged","Library Resources","Low"),
]
URGENT = ("urgent","emergency","immediately","threat","unsafe","danger","fire","assault","blackmail","abuse","ragging","harass")
_cat = _pri = None

def train(data=SEED):
    global _cat, _pri
    X = [d[0] for d in data]
    _cat = make_pipeline(TfidfVectorizer(ngram_range=(1,2)), LogisticRegression(max_iter=1000)).fit(X, [d[1] for d in data])
    _pri = make_pipeline(TfidfVectorizer(ngram_range=(1,2)), LogisticRegression(max_iter=1000)).fit(X, [d[2] for d in data])
train()

def suggest(title, text):
    t = f"{title} {text}".lower()
    cat, pri = _cat.predict([t])[0], _pri.predict([t])[0]
    if "ragging" in t: cat = "Ragging"
    elif any(w in t for w in ("harass","abuse","assault")): cat = "Harassment"
    if any(w in t for w in URGENT): pri = "Urgent"
    tips = []
    if len(text.split()) < 20: tips.append("Add more detail: what happened, where, and since when?")
    if not any(w in t for w in ("since","yesterday","today","week","month","date"," on ")): tips.append("Mention when the issue occurred.")
    if not any(w in t for w in ("room","lab","block","class","hostel","library","office","building")): tips.append("Mention the exact location.")
    tips.append("State the resolution you expect.")
    return {"category": cat, "priority": pri, "tips": tips}