import sqlite3, os
from flask import Flask, request, redirect, session, render_template_string
app = Flask(__name__)
app.secret_key = "diamond-secret-2026"
DB = "diamond.db"
def db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c
def init():
    c = db()
    c.execute("CREATE TABLE IF NOT EXISTS members(id INTEGER PRIMARY KEY, name TEXT UNIQUE, user TEXT, pass TEXT, savings REAL DEFAULT 0, loan REAL DEFAULT 0, welfare REAL DEFAULT 0, deleted INTEGER DEFAULT 0)")
    c.execute("CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY, text TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS requests(id INTEGER PRIMARY KEY, user TEXT, name TEXT, amount REAL, reason TEXT, status TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS settings(id INTEGER PRIMARY KEY, monthly REAL, interest REAL, fine REAL, welfare_total REAL)")
    if not c.execute("SELECT * FROM settings").fetchone():
        c.execute("INSERT INTO settings VALUES(1,500,15,50,0)")
    if not c.execute("SELECT * FROM members WHERE user='namakando'").fetchone():
        c.execute("INSERT INTO members(name,user,pass,savings,loan) VALUES('Namakando','namakando','1234',500,3300)")
    c.commit(); c.close()
init()
def S(): return db().execute("SELECT * FROM settings WHERE id=1").fetchone()
def add_hist(t):
    c=db(); c.execute("INSERT INTO history(text) VALUES(?)",(t,)); c.commit(); c.close()
HTML = """
<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Diamond Savings</title><style>
body{font-family:Arial;background:#eef2f7;margin:0;padding:10px}
.header{background:linear-gradient(90deg,#0b3d91,#9333ea);color:white;padding:18px;border-radius:12px;text-align:center}
.card{background:white;padding:15px;border-radius:12px;margin-top:10px}
button{padding:11px 16px;border:none;border-radius:9px;font-weight:bold;margin:3px;cursor:pointer}
.blue{background:#0b3d91;color:white}.green{background:#16a34a;color:white}
.orange{background:#ea580c;color:white}.purple{background:#9333ea;color:white}
.red{background:#dc2626;color:white}.gray{background:#6b7280;color:white}
input{padding:11px;width:95%;margin:5px 0;border:1px solid #ccc;border-radius:9px}
.top{display:flex;gap:10px;flex-wrap:wrap}.top div{flex:1;background:white;padding:12px;border-radius:12px;text-align:center;min-width:130px}
</style></head><body>
<div class="header"><h2>💎 DIAMOND SAVINGS GROUP - SHARED</h2><p>{{who}} | Interest {{s.interest}}% | Monthly K{{s.monthly}} | Fine K{{s.fine}}</p></div>
<div class="top"><div><b>💰 Total Savings</b><h3>K{{ts}}</h3></div><div><b>📋 Total Loans</b><h3>K{{tl}}</h3></div><div><b>❤️ Welfare</b><h3>K{{s.welfare_total}}</h3></div><div><b>👥 Members</b><h3>{{members|length}}</h3></div><div><b>⏳ Pending</b><h3>{{pend|length}}</h3></div></div>
{% if not logged %}
<div class="card"><h3>🔐 Login</h3><form method="post" action="/login">
<input name="u" placeholder="Admin: admin | Member: namakando"><input name="p" type="password" placeholder="Password">
<button class="blue">Login</button></form><p><b>ADMIN:</b> admin / admin123<br><b>MEMBER:</b> namakando / 1234</p></div>
{% else %}
<div class="card"><a href="/logout"><button class="red">Logout</button></a> <a href="/report"><button class="gray">📤 Share Report</button></a></div>
{% if is_admin %}
<div class="card"><h3>➕ Add Member</h3><form method="post" action="/add_member"><input name="name" placeholder="Full Name"><button class="blue">Add Member</button></form></div>
<div class="card"><h3>💰 Add Contribution</h3><form method="post" action="/contrib"><input name="member" placeholder="Member name"><input name="amt" type="number" placeholder="Amount"><button class="green">Record Contribution</button></form></div>
<div class="card"><h3>⚡ Direct Loan - Max 3x Savings</h3><form method="post" action="/direct_loan"><input name="member" placeholder="Member name"><input name="amt" type="number" placeholder="Amount"><button class="orange">Give Direct Loan</button></form></div>
<div class="card"><h3>⚙️ Settings</h3><form method="post" action="/settings">Monthly <input name="monthly" type="number" value="{{s.monthly}}"> Interest % <input name="interest" type="number" value="{{s.interest}}"> Fine <input name="fine" type="number" value="{{s.fine}}"><button class="blue">Save Rates</button></form>
<form method="post" action="/reset_pass"><input name="member" placeholder="Member name to reset"><button class="orange">Reset to 1234</button></form></div>
{% endif %}
<div class="card"><h3>💰 Loan Repayment</h3><form method="post" action="/repay"><input name="member" placeholder="Member name"><input name="amt" type="number" placeholder="Amount"><button class="green">Record Repayment</button></form></div>
<div class="card"><h3>📝 Request Loan - Max 3x Savings</h3><form method="post" action="/request_loan"><input name="member" placeholder="Member name"><input name="amt" type="number" placeholder="Amount"><input name="reason" placeholder="Reason"><button class="orange">Send Request</button></form></div>
<div class="card"><h3>❤️ Welfare</h3><form method="post" action="/welfare_add"><input name="member" placeholder="Member name"><input name="amt" type="number" placeholder="Amount"><button class="purple">Contribute</button></form>
<form method="post" action="/welfare_pay"><input name="member" placeholder="Member name"><input name="amt" type="number" placeholder="Amount"><button class="orange">Pay Welfare Help</button></form></div>
{% if is_admin %}
<div class="card"><h3>⏳ Pending Loans</h3>{% for r in pend %}<p><b>{{r.name}}</b> wants <b>K{{r.amount}}</b> - {{r.reason}} <a href="/approve/{{r.id}}"><button class="green">✅ Approve</button></a> <a href="/reject/{{r.id}}"><button class="red">❌ Reject</button></a></p>{% endfor %}{% if not pend %}No pending{% endif %}</div>
<div class="card"><h3>🗑️ Recycle Bin</h3>{% for m in bin %}<p>{{m.name}} <a href="/restore/{{m.id}}"><button class="green">Restore</button></a> <a href="/forever/{{m.id}}"><button class="red">Forever</button></a></p>{% endfor %}{% if not bin %}Bin empty{% endif %}</div>
{% endif %}
<div class="card"><h3>👥 Members</h3>{% for m in members %}<p><b>{{m.name}}</b> - Savings K{{m.savings}} | Loan K{{m.loan}} | Max K{{m.savings*3}} | Login: {{m.user}} / {{m.pass}} {% if is_admin %}<a href="/delete/{{m.id}}"><button class="red">Delete</button></a>{% endif %}</p>{% endfor %}</div>
<div class="card"><h3>📜 History</h3>{% if is_admin %}<a href="/clear_history"><button class="gray">🧹 Clear History</button></a>{% endif %}{% for h in hist %}<p>• {{h.text}}</p>{% endfor %}</div>
{% endif %}</body></html>
"""
def get_member(name):
    c=db(); m=c.execute("SELECT * FROM members WHERE deleted=0 AND (lower(name)=? OR lower(user)=? OR lower(name) LIKE ?)",(name.lower(),name.lower(),f"%{name.lower()}%")).fetchone(); c.close(); return m
@app.route("/")
def home():
    c=db(); s=S()
    members=c.execute("SELECT * FROM members WHERE deleted=0").fetchall()
    if session.get("user")!="admin" and session.get("user"):
        members=[m for m in members if m["user"]==session.get("user")]
    binm=c.execute("SELECT * FROM members WHERE deleted=1").fetchall()
    pend=c.execute("SELECT * FROM requests WHERE status='pending'").fetchall()
    hist=c.execute("SELECT * FROM history ORDER BY id DESC LIMIT 40").fetchall()
    ts=sum(m["savings"] for m in c.execute("SELECT * FROM members WHERE deleted=0").fetchall())
    tl=sum(m["loan"] for m in c.execute("SELECT * FROM members WHERE deleted=0").fetchall())
    c.close()
    return render_template_string(HTML, s=s, members=members, bin=binm, pend=pend, hist=hist, ts=ts, tl=tl, logged=bool(session.get("user")), is_admin=session.get("user")=="admin", who="👑 ADMIN" if session.get("user")=="admin" else session.get("name","Please Login"))
@app.route("/login", methods=["POST"])
def login():
    u=request.form["u"].strip().lower(); p=request.form["p"].strip()
    if u=="admin" and p=="admin123":
        session["user"]="admin"; session["name"]="ADMIN"; return redirect("/")
    c=db(); m=c.execute("SELECT * FROM members WHERE lower(user)=? OR lower(name)=?",(u,u)).fetchone(); c.close()
    if m and m["pass"]==p:
        session["user"]=m["user"]; session["name"]=m["name"]; return redirect("/")
    return "Wrong login! <a href='/'>Back</a>"
@app.route("/logout")
def logout(): session.clear(); return redirect("/")
@app.route("/add_member", methods=["POST"])
def add_member():
    name=request.form["name"].strip()
    if not name or name.lower()=="admin": return "Invalid name <a href='/'>Back</a>"
    base=name.split()[0].lower(); user=base; n=1; c=db()
    while c.execute("SELECT * FROM members WHERE user=?",(user,)).fetchone(): user=base+str(n); n+=1
    try: c.execute("INSERT INTO members(name,user,pass) VALUES(?,?, '1234')",(name,user))
    except: return "Duplicate! <a href='/'>Back</a>"
    c.commit(); c.close(); add_hist(f"Member Added - {name}"); return redirect("/")
@app.route("/contrib", methods=["POST"])
def contrib():
    m=get_member(request.form["member"]); a=float(request.form["amt"] or 0)
    if not m: return "Member not found <a href='/'>Back</a>"
    c=db(); c.execute("UPDATE members SET savings=savings+? WHERE id=?",(a,m["id"])); c.commit(); c.close()
    add_hist(f"Contribution - {m['name']} - K{a}"); return redirect("/")
@app.route("/repay", methods=["POST"])
def repay():
    m=get_member(request.form["member"]); a=float(request.form["amt"] or 0)
    if not m or a>m["loan"]: return f"Blocked! Only owes K{m['loan']} <a href='/'>Back</a>" if m else "Member not found"
    c=db(); c.execute("UPDATE members SET loan=loan-? WHERE id=?",(a,m["id"])); c.commit(); c.close()
    add_hist(f"Repayment - {m['name']} - K{a}"); return redirect("/")
@app.route("/request_loan", methods=["POST"])
def req_loan():
    m=get_member(request.form["member"]); a=float(request.form["amt"] or 0); reason=request.form.get("reason","")
    if not m: return "Member not found"
    if a>m["savings"]*3: return f"Blocked! Max K{m['savings']*3} <a href='/'>Back</a>"
    c=db(); c.execute("INSERT INTO requests(user,name,amount,reason,status) VALUES(?,?,?,?, 'pending')",(m["user"],m["name"],a,reason)); c.commit(); c.close()
    add_hist(f"Loan REQUEST - {m['name']} - K{a} - {reason}"); return redirect("/")
@app.route("/approve/<int:rid>")
def approve(rid):
    c=db(); r=c.execute("SELECT * FROM requests WHERE id=?",(rid,)).fetchone(); m=c.execute("SELECT * FROM members WHERE user=?",(r["user"],)).fetchone(); s=S()
    intr=round(r["amount"]*s["interest"]/100); c.execute("UPDATE members SET loan=loan+? WHERE id=?",(r["amount"]+intr,m["id"])); c.execute("UPDATE requests SET status='approved' WHERE id=?",(rid,)); c.commit(); c.close()
    add_hist(f"Loan APPROVED - {m['name']} - K{r['amount']} + interest K{intr}"); return redirect("/")
@app.route("/reject/<int:rid>")
def reject(rid):
    c=db(); c.execute("UPDATE requests SET status='rejected' WHERE id=?",(rid,)); c.commit(); c.close(); return redirect("/")
@app.route("/direct_loan", methods=["POST"])
def direct():
    m=get_member(request.form["member"]); a=float(request.form["amt"] or 0); s=S()
    if not m or a>m["savings"]*3: return "Blocked! Over 3x <a href='/'>Back</a>"
    intr=round(a*s["interest"]/100); c=db(); c.execute("UPDATE members SET loan=loan+? WHERE id=?",(a+intr,m["id"])); c.commit(); c.close()
    add_hist(f"Direct Loan - {m['name']} - K{a} + interest K{intr}"); return redirect("/")
@app.route("/welfare_add", methods=["POST"])
def w_add():
    m=get_member(request.form["member"]); a=float(request.form["amt"] or 0)
    c=db(); c.execute("UPDATE settings SET welfare_total=welfare_total+? WHERE id=1",(a,)); c.execute("UPDATE members SET welfare=welfare+? WHERE id=?",(a,m["id"])); c.commit(); c.close()
    add_hist(f"Welfare Contribution - {m['name']} - K{a}"); return redirect("/")
@app.route("/welfare_pay", methods=["POST"])
def w_pay():
    m=get_member(request.form["member"]); a=float(request.form["amt"] or 0); s=S()
    if a>s["welfare_total"]: return "Not enough welfare fund"
    c=db(); c.execute("UPDATE settings SET welfare_total=welfare_total-? WHERE id=1",(a,)); c.execute("UPDATE members SET savings=savings+? WHERE id=?",(a,m["id"])); c.commit(); c.close()
    add_hist(f"Welfare Help PAID - {m['name']} - K{a}"); return redirect("/")
@app.route("/settings", methods=["POST"])
def settings():
    c=db(); c.execute("UPDATE settings SET monthly=?, interest=?, fine=? WHERE id=1",(request.form["monthly"],request.form["interest"],request.form["fine"])); c.commit(); c.close(); return redirect("/")
@app.route("/reset_pass", methods=["POST"])
def reset_pass():
    m=get_member(request.form["member"])
    c=db(); c.execute("UPDATE members SET pass='1234' WHERE id=?",(m["id"],)); c.commit(); c.close(); return redirect("/")
@app.route("/delete/<int:mid>")
def delete(mid):
    c=db(); c.execute("UPDATE members SET deleted=1 WHERE id=?",(mid,)); c.commit(); c.close(); return redirect("/")
@app.route("/restore/<int:mid>")
def restore(mid):
    c=db(); c.execute("UPDATE members SET deleted=0 WHERE id=?",(mid,)); c.commit(); c.close(); return redirect("/")
@app.route("/forever/<int:mid>")
def forever(mid):
    c=db(); c.execute("DELETE FROM members WHERE id=?",(mid,)); c.commit(); c.close(); return redirect("/")
@app.route("/clear_history")
def clear_history():
    c=db(); c.execute("DELETE FROM history"); c.commit(); c.close(); return redirect("/")
@app.route("/report")
def report():
    c=db(); ms=c.execute("SELECT * FROM members WHERE deleted=0").fetchall(); c.close()
    txt="💎 DIAMOND REPORT\n"+"\n".join([f"{m['name']}: Savings K{m['savings']} | Loan K{m['loan']}" for m in ms])
    from urllib.parse import quote
    return redirect("https://wa.me/?text="+quote(txt))
if __name__=="__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT",5000)))