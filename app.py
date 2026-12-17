from flask import Flask, render_template, request, redirect, url_for, flash, make_response
import sqlite3, os
from datetime import date, datetime

app = Flask(__name__)
app.secret_key = "change-this-secret-key"
DB = os.path.join(os.path.dirname(__file__), "hari_har.db")

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    con = db()
    con.executescript("""
    CREATE TABLE IF NOT EXISTS parties(
      id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, phone TEXT,
      address TEXT, email TEXT, notes TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS staff(
      id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, phone TEXT,
      role TEXT, salary REAL DEFAULT 0, joining_date TEXT, address TEXT, active TEXT DEFAULT 'Yes');
    CREATE TABLE IF NOT EXISTS events(
      id INTEGER PRIMARY KEY AUTOINCREMENT, party_id INTEGER, event_name TEXT,
      event_date TEXT, venue TEXT, guests INTEGER DEFAULT 0, menu TEXT,
      status TEXT DEFAULT 'Booked', notes TEXT,
      FOREIGN KEY(party_id) REFERENCES parties(id));
    CREATE TABLE IF NOT EXISTS invoices(
      id INTEGER PRIMARY KEY AUTOINCREMENT, invoice_no TEXT UNIQUE, party_id INTEGER,
      event_id INTEGER, invoice_date TEXT, description TEXT, subtotal REAL DEFAULT 0,
      discount REAL DEFAULT 0, tax_rate REAL DEFAULT 0, tax_amount REAL DEFAULT 0,
      total REAL DEFAULT 0, paid REAL DEFAULT 0, status TEXT DEFAULT 'Unpaid',
      FOREIGN KEY(party_id) REFERENCES parties(id));
    CREATE TABLE IF NOT EXISTS payments(
      id INTEGER PRIMARY KEY AUTOINCREMENT, party_id INTEGER, invoice_id INTEGER,
      payment_date TEXT, amount REAL, method TEXT, note TEXT);
    CREATE TABLE IF NOT EXISTS expenses(
      id INTEGER PRIMARY KEY AUTOINCREMENT, expense_date TEXT, category TEXT,
      description TEXT, amount REAL, paid_to TEXT);
    CREATE TABLE IF NOT EXISTS attendance(
      id INTEGER PRIMARY KEY AUTOINCREMENT, staff_id INTEGER, work_date TEXT,
      status TEXT, note TEXT);
    CREATE TABLE IF NOT EXISTS salary_payments(
      id INTEGER PRIMARY KEY AUTOINCREMENT, staff_id INTEGER, pay_date TEXT,
      amount REAL, note TEXT);
    """)
    con.commit()
    con.close()

@app.template_filter("money")
def money(v):
    return "₹{:,.2f}".format(v or 0)

@app.context_processor
def business():
    return {"business_name":"HARI HAR CATERING",
            "phone1":"8780085947", "phone2":"9924056641",
            "business_address":"193, Patel Vas, Kochrab, Paldi, Ahmedabad, Gujarat"}

@app.route("/")
def dashboard():
    con=db()
    stats={
      "parties":con.execute("SELECT COUNT(*) FROM parties").fetchone()[0],
      "staff":con.execute("SELECT COUNT(*) FROM staff WHERE active='Yes'").fetchone()[0],
      "events":con.execute("SELECT COUNT(*) FROM events WHERE status='Booked'").fetchone()[0],
      "sales":con.execute("SELECT COALESCE(SUM(total),0) FROM invoices").fetchone()[0],
      "received":con.execute("SELECT COALESCE(SUM(amount),0) FROM payments").fetchone()[0],
      "expenses":con.execute("SELECT COALESCE(SUM(amount),0) FROM expenses").fetchone()[0],
      "due":con.execute("SELECT COALESCE(SUM(total-paid),0) FROM invoices").fetchone()[0]
    }
    recent=con.execute("""SELECT i.*,p.name party FROM invoices i LEFT JOIN parties p ON p.id=i.party_id
                          ORDER BY i.id DESC LIMIT 6""").fetchall()
    con.close()
    return render_template("dashboard.html", stats=stats, recent=recent)

@app.route("/parties", methods=["GET","POST"])
def parties():
    con=db()
    if request.method=="POST":
        con.execute("INSERT INTO parties(name,phone,address,email,notes) VALUES(?,?,?,?,?)",
          (request.form["name"],request.form.get("phone"),request.form.get("address"),
           request.form.get("email"),request.form.get("notes")))
        con.commit(); con.close(); flash("Party/customer saved."); return redirect(url_for("parties"))
    rows=con.execute("SELECT * FROM parties ORDER BY name").fetchall()
    con.close(); return render_template("parties.html", rows=rows)

@app.route("/staff", methods=["GET","POST"])
def staff():
    con=db()
    if request.method=="POST":
        con.execute("""INSERT INTO staff(name,phone,role,salary,joining_date,address)
          VALUES(?,?,?,?,?,?)""",(request.form["name"],request.form.get("phone"),
          request.form.get("role"),float(request.form.get("salary") or 0),
          request.form.get("joining_date"),request.form.get("address")))
        con.commit(); con.close(); flash("Staff member added."); return redirect(url_for("staff"))
    rows=con.execute("SELECT * FROM staff ORDER BY active DESC,name").fetchall()
    con.close(); return render_template("staff.html", rows=rows)

@app.route("/events", methods=["GET","POST"])
def events():
    con=db()
    if request.method=="POST":
        con.execute("""INSERT INTO events(party_id,event_name,event_date,venue,guests,menu,notes)
          VALUES(?,?,?,?,?,?,?)""",(request.form.get("party_id") or None,
          request.form.get("event_name"),request.form.get("event_date"),request.form.get("venue"),
          int(request.form.get("guests") or 0),request.form.get("menu"),request.form.get("notes")))
        con.commit(); con.close(); flash("Event booking saved."); return redirect(url_for("events"))
    rows=con.execute("""SELECT e.*,p.name party FROM events e LEFT JOIN parties p ON p.id=e.party_id
                        ORDER BY e.event_date DESC""").fetchall()
    parties_list=con.execute("SELECT * FROM parties ORDER BY name").fetchall()
    con.close(); return render_template("events.html", rows=rows, parties=parties_list)

@app.route("/invoices", methods=["GET","POST"])
def invoices():
    con=db()
    if request.method=="POST":
        subtotal=float(request.form.get("subtotal") or 0)
        discount=float(request.form.get("discount") or 0)
        rate=float(request.form.get("tax_rate") or 0)
        taxable=max(0,subtotal-discount); tax=taxable*rate/100; total=taxable+tax
        paid=float(request.form.get("paid") or 0)
        no="HHC-"+datetime.now().strftime("%y%m%d%H%M%S")
        status="Paid" if paid>=total else ("Partial" if paid>0 else "Unpaid")
        cur=con.execute("""INSERT INTO invoices(invoice_no,party_id,event_id,invoice_date,description,
          subtotal,discount,tax_rate,tax_amount,total,paid,status) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
          (no,request.form.get("party_id") or None,request.form.get("event_id") or None,
           request.form.get("invoice_date"),request.form.get("description"),subtotal,discount,
           rate,tax,total,paid,status))
        inv_id=cur.lastrowid
        if paid>0:
            con.execute("INSERT INTO payments(party_id,invoice_id,payment_date,amount,method,note) VALUES(?,?,?,?,?,?)",
              (request.form.get("party_id") or None,inv_id,request.form.get("invoice_date"),paid,
               request.form.get("method"),"Initial invoice payment"))
        con.commit(); con.close(); flash("Invoice created: "+no); return redirect(url_for("invoice_detail", invoice_id=inv_id))
    rows=con.execute("""SELECT i.*,p.name party FROM invoices i LEFT JOIN parties p ON p.id=i.party_id
                        ORDER BY i.id DESC""").fetchall()
    parties_list=con.execute("SELECT * FROM parties ORDER BY name").fetchall()
    events_list=con.execute("SELECT * FROM events ORDER BY event_date DESC").fetchall()
    con.close(); return render_template("invoices.html", rows=rows, parties=parties_list, events=events_list)

@app.route("/invoice/<int:invoice_id>")
def invoice_detail(invoice_id):
    con=db()
    inv=con.execute("""SELECT i.*,p.name party,p.phone,p.address FROM invoices i
      LEFT JOIN parties p ON p.id=i.party_id WHERE i.id=?""",(invoice_id,)).fetchone()
    con.close()
    if not inv: return "Invoice not found",404
    return render_template("invoice_detail.html", inv=inv)

@app.route("/payments", methods=["GET","POST"])
def payments():
    con=db()
    if request.method=="POST":
        party_id=request.form.get("party_id") or None
        invoice_id=request.form.get("invoice_id") or None
        amount=float(request.form.get("amount") or 0)
        con.execute("INSERT INTO payments(party_id,invoice_id,payment_date,amount,method,note) VALUES(?,?,?,?,?,?)",
          (party_id,invoice_id,request.form.get("payment_date"),amount,request.form.get("method"),request.form.get("note")))
        if invoice_id:
            con.execute("UPDATE invoices SET paid=paid+?, status=CASE WHEN paid+?>=total THEN 'Paid' ELSE 'Partial' END WHERE id=?",
                        (amount,amount,invoice_id))
        con.commit(); con.close(); flash("Payment recorded."); return redirect(url_for("payments"))
    rows=con.execute("""SELECT pay.*,p.name party,i.invoice_no FROM payments pay
      LEFT JOIN parties p ON p.id=pay.party_id LEFT JOIN invoices i ON i.id=pay.invoice_id
      ORDER BY pay.payment_date DESC,pay.id DESC""").fetchall()
    parties_list=con.execute("SELECT * FROM parties ORDER BY name").fetchall()
    invs=con.execute("SELECT * FROM invoices ORDER BY id DESC").fetchall()
    con.close(); return render_template("payments.html", rows=rows, parties=parties_list, invoices=invs)

@app.route("/expenses", methods=["GET","POST"])
def expenses():
    con=db()
    if request.method=="POST":
        con.execute("INSERT INTO expenses(expense_date,category,description,amount,paid_to) VALUES(?,?,?,?,?)",
          (request.form.get("expense_date"),request.form.get("category"),request.form.get("description"),
           float(request.form.get("amount") or 0),request.form.get("paid_to")))
        con.commit(); con.close(); flash("Expense saved."); return redirect(url_for("expenses"))
    rows=con.execute("SELECT * FROM expenses ORDER BY expense_date DESC,id DESC").fetchall()
    total=con.execute("SELECT COALESCE(SUM(amount),0) FROM expenses").fetchone()[0]
    con.close(); return render_template("expenses.html", rows=rows, total=total)

@app.route("/attendance", methods=["GET","POST"])
def attendance():
    con=db()
    if request.method=="POST":
        con.execute("INSERT INTO attendance(staff_id,work_date,status,note) VALUES(?,?,?,?)",
          (request.form.get("staff_id"),request.form.get("work_date"),request.form.get("status"),request.form.get("note")))
        con.commit(); con.close(); flash("Attendance saved."); return redirect(url_for("attendance"))
    rows=con.execute("""SELECT a.*,s.name staff,s.role FROM attendance a JOIN staff s ON s.id=a.staff_id
                        ORDER BY a.work_date DESC,a.id DESC""").fetchall()
    staff_list=con.execute("SELECT * FROM staff WHERE active='Yes' ORDER BY name").fetchall()
    con.close(); return render_template("attendance.html", rows=rows, staff=staff_list)

@app.route("/salaries", methods=["GET","POST"])
def salaries():
    con=db()
    if request.method=="POST":
        con.execute("INSERT INTO salary_payments(staff_id,pay_date,amount,note) VALUES(?,?,?,?)",
          (request.form.get("staff_id"),request.form.get("pay_date"),
           float(request.form.get("amount") or 0),request.form.get("note")))
        con.commit(); con.close(); flash("Salary payment recorded."); return redirect(url_for("salaries"))
    rows=con.execute("""SELECT sp.*,s.name staff FROM salary_payments sp JOIN staff s ON s.id=sp.staff_id
                        ORDER BY sp.pay_date DESC,sp.id DESC""").fetchall()
    staff_list=con.execute("SELECT * FROM staff ORDER BY name").fetchall()
    con.close(); return render_template("salaries.html", rows=rows, staff=staff_list)

@app.route("/reports")
def reports():
    con=db()
    monthly=con.execute("""SELECT substr(invoice_date,1,7) month, SUM(total) sales, SUM(paid) received
                           FROM invoices GROUP BY substr(invoice_date,1,7) ORDER BY month DESC LIMIT 12""").fetchall()
    totals={
      "sales":con.execute("SELECT COALESCE(SUM(total),0) FROM invoices").fetchone()[0],
      "received":con.execute("SELECT COALESCE(SUM(amount),0) FROM payments").fetchone()[0],
      "due":con.execute("SELECT COALESCE(SUM(total-paid),0) FROM invoices").fetchone()[0],
      "expenses":con.execute("SELECT COALESCE(SUM(amount),0) FROM expenses").fetchone()[0],
      "salaries":con.execute("SELECT COALESCE(SUM(amount),0) FROM salary_payments").fetchone()[0]}
    con.close(); return render_template("reports.html", monthly=monthly, totals=totals)

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
