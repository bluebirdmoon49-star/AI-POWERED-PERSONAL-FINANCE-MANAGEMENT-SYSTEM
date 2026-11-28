from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from datetime import date, datetime
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "finance.db"

app = Flask(__name__)
app.secret_key = "change-this-demo-secret-key"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                txn_date TEXT NOT NULL,
                description TEXT NOT NULL,
                category TEXT NOT NULL,
                txn_type TEXT NOT NULL CHECK(txn_type IN ('Income','Expense')),
                amount REAL NOT NULL CHECK(amount > 0)
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS budgets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL UNIQUE,
                monthly_limit REAL NOT NULL CHECK(monthly_limit >= 0)
            )
        """)
        count = db.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
        if count == 0:
            sample = [
                (date.today().replace(day=2).isoformat(), "Monthly salary", "Salary", "Income", 32000),
                (date.today().replace(day=4).isoformat(), "Food and groceries", "Food", "Expense", 4200),
                (date.today().replace(day=6).isoformat(), "Bus and cab travel", "Transport", "Expense", 1800),
                (date.today().replace(day=9).isoformat(), "Electricity and internet", "Bills", "Expense", 2300),
                (date.today().replace(day=12).isoformat(), "Online shopping", "Shopping", "Expense", 2600),
                (date.today().replace(day=15).isoformat(), "Freelance work", "Other income", "Income", 4500),
                (date.today().replace(day=18).isoformat(), "Movie and outing", "Entertainment", "Expense", 1200),
            ]
            db.executemany(
                "INSERT INTO transactions (txn_date,description,category,txn_type,amount) VALUES (?,?,?,?,?)",
                sample
            )
        default_budgets = [
            ("Food", 5000), ("Transport", 2500), ("Bills", 3000),
            ("Shopping", 2000), ("Entertainment", 1500), ("Other", 2000)
        ]
        for category, limit in default_budgets:
            db.execute("INSERT OR IGNORE INTO budgets (category, monthly_limit) VALUES (?,?)", (category, limit))

def dashboard_data():
    with get_db() as db:
        income = db.execute("SELECT COALESCE(SUM(amount),0) FROM transactions WHERE txn_type='Income'").fetchone()[0]
        expenses = db.execute("SELECT COALESCE(SUM(amount),0) FROM transactions WHERE txn_type='Expense'").fetchone()[0]
        transactions = db.execute("SELECT * FROM transactions ORDER BY txn_date DESC, id DESC LIMIT 8").fetchall()
        categories = db.execute("""
            SELECT category, SUM(amount) AS total FROM transactions
            WHERE txn_type='Expense' GROUP BY category ORDER BY total DESC
        """).fetchall()
        budgets = db.execute("""
            SELECT b.category, b.monthly_limit,
            COALESCE(SUM(CASE WHEN t.txn_type='Expense' THEN t.amount ELSE 0 END),0) AS spent
            FROM budgets b LEFT JOIN transactions t ON t.category=b.category
            GROUP BY b.category ORDER BY b.category
        """).fetchall()
    return income, expenses, transactions, categories, budgets

@app.route("/")
def index():
    income, expenses, transactions, categories, budgets = dashboard_data()
    return render_template("index.html", income=income, expenses=expenses,
                           balance=income-expenses, transactions=transactions,
                           categories=categories, budgets=budgets)

@app.route("/transactions", methods=["GET", "POST"])
def transactions_page():
    if request.method == "POST":
        txn_date = request.form.get("txn_date", "").strip()
        description = request.form.get("description", "").strip()
        category = request.form.get("category", "").strip()
        txn_type = request.form.get("txn_type", "").strip()
        try:
            amount = float(request.form.get("amount", "0"))
            datetime.strptime(txn_date, "%Y-%m-%d")
            if not description or not category or txn_type not in ("Income", "Expense") or amount <= 0:
                raise ValueError
        except ValueError:
            flash("Please enter valid transaction details and an amount greater than zero.", "error")
            return redirect(url_for("transactions_page"))
        with get_db() as db:
            db.execute("""INSERT INTO transactions
                (txn_date, description, category, txn_type, amount)
                VALUES (?,?,?,?,?)""", (txn_date, description, category, txn_type, amount))
        flash("Transaction added successfully.", "success")
        return redirect(url_for("transactions_page"))
    with get_db() as db:
        rows = db.execute("SELECT * FROM transactions ORDER BY txn_date DESC, id DESC").fetchall()
    return render_template("transactions.html", transactions=rows, today=date.today().isoformat())

@app.post("/transactions/delete/<int:txn_id>")
def delete_transaction(txn_id):
    with get_db() as db:
        db.execute("DELETE FROM transactions WHERE id=?", (txn_id,))
    flash("Transaction deleted.", "success")
    return redirect(url_for("transactions_page"))

@app.route("/budget", methods=["GET", "POST"])
def budget():
    if request.method == "POST":
        category = request.form.get("category", "").strip()
        try:
            limit = float(request.form.get("monthly_limit", "0"))
            if not category or limit < 0:
                raise ValueError
        except ValueError:
            flash("Enter a valid category and budget amount.", "error")
            return redirect(url_for("budget"))
        with get_db() as db:
            db.execute("""INSERT INTO budgets (category, monthly_limit) VALUES (?,?)
                ON CONFLICT(category) DO UPDATE SET monthly_limit=excluded.monthly_limit""",
                (category, limit))
        flash("Budget saved successfully.", "success")
        return redirect(url_for("budget"))
    _, _, _, _, budgets = dashboard_data()
    return render_template("budget.html", budgets=budgets)

@app.route("/analysis")
def analysis():
    with get_db() as db:
        categories = db.execute("""
            SELECT category, SUM(amount) AS total FROM transactions
            WHERE txn_type='Expense' GROUP BY category ORDER BY total DESC
        """).fetchall()
        totals = db.execute("""
            SELECT txn_type, COALESCE(SUM(amount),0) AS total
            FROM transactions GROUP BY txn_type
        """).fetchall()
        monthly = db.execute("""
            SELECT substr(txn_date,1,7) AS month,
            SUM(CASE WHEN txn_type='Income' THEN amount ELSE 0 END) AS income,
            SUM(CASE WHEN txn_type='Expense' THEN amount ELSE 0 END) AS expenses
            FROM transactions GROUP BY substr(txn_date,1,7) ORDER BY month
        """).fetchall()
        budgets = db.execute("""
            SELECT b.category, b.monthly_limit,
            COALESCE(SUM(CASE WHEN t.txn_type='Expense' THEN t.amount ELSE 0 END),0) AS spent
            FROM budgets b LEFT JOIN transactions t ON t.category=b.category
            GROUP BY b.category
        """).fetchall()
    income = next((r["total"] for r in totals if r["txn_type"] == "Income"), 0)
    expenses = next((r["total"] for r in totals if r["txn_type"] == "Expense"), 0)
    savings_rate = ((income-expenses)/income*100) if income else 0
    insights = []
    if income and expenses > income:
        insights.append("Your recorded expenses are higher than your income. Review non-essential spending.")
    elif income:
        insights.append(f"You have a positive balance of ₹{income-expenses:,.2f}. Consider moving part of it into savings.")
    if categories:
        top = categories[0]
        insights.append(f"{top['category']} is your highest recorded expense category at ₹{top['total']:,.2f}.")
    for b in budgets:
        if b["monthly_limit"] > 0 and b["spent"] > b["monthly_limit"]:
            insights.append(f"You have crossed the {b['category']} budget by ₹{b['spent']-b['monthly_limit']:,.2f}.")
    if not insights:
        insights.append("Add transactions to receive personalised spending insights.")
    return render_template("analysis.html", categories=categories, monthly=monthly,
                           income=income, expenses=expenses, savings_rate=savings_rate,
                           insights=insights)

@app.route("/assistant", methods=["GET", "POST"])
def assistant():
    answer = None
    question = ""
    if request.method == "POST":
        question = request.form.get("question", "").strip().lower()
        with get_db() as db:
            income = db.execute("SELECT COALESCE(SUM(amount),0) FROM transactions WHERE txn_type='Income'").fetchone()[0]
            expenses = db.execute("SELECT COALESCE(SUM(amount),0) FROM transactions WHERE txn_type='Expense'").fetchone()[0]
            top = db.execute("""SELECT category, SUM(amount) AS total FROM transactions
                WHERE txn_type='Expense' GROUP BY category ORDER BY total DESC LIMIT 1""").fetchone()
        if any(word in question for word in ["balance", "left", "remaining"]):
            answer = f"Your current recorded balance is ₹{income-expenses:,.2f} (income minus expenses)."
        elif any(word in question for word in ["save", "saving"]):
            answer = "Try the 50/30/20 guideline as a starting point: 50% for needs, 30% for wants and 20% for savings. Adjust it to your real situation."
        elif any(word in question for word in ["expense", "spend", "cost"]):
            answer = f"Your recorded expenses total ₹{expenses:,.2f}. " + (f"Your highest category is {top['category']}." if top else "Add expenses to identify your highest category.")
        elif any(word in question for word in ["budget", "limit"]):
            answer = "Set a realistic monthly limit for each category on the Budget Planner page. Review it weekly and reduce optional spending when you approach the limit."
        elif any(word in question for word in ["invest", "stock", "share"]):
            answer = "Before investing, build an emergency fund, understand your risk level and research regulated financial products. This demo does not provide investment advice."
        else:
            answer = "I can help with your balance, expenses, budget and savings. Try asking: 'What is my balance?', 'How can I save?' or 'Show my expenses'."
    return render_template("assistant.html", answer=answer, question=question)

@app.route("/about")
def about():
    return render_template("about.html")

@app.route("/api/chart-data")
def chart_data():
    with get_db() as db:
        rows = db.execute("""SELECT category, SUM(amount) AS total FROM transactions
            WHERE txn_type='Expense' GROUP BY category ORDER BY total DESC""").fetchall()
    return jsonify({"labels": [r["category"] for r in rows],
                    "values": [r["total"] for r in rows]})

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
