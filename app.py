"""Flask app: routes and input validation. Run: python app.py"""

import os
import sys
import csv
import io
from datetime import date, datetime, timedelta

from flask import Flask, jsonify, request, send_from_directory, Response

# Project directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

import database as db
import insights
import csv_processing
import ai_report

# Frontend folder
FRONT = os.path.join(BASE_DIR, "frontend")

app = Flask(
    __name__,
    static_folder=os.path.join(FRONT, "static"),
    static_url_path="/static"
)

METHODS = ["Cash", "UPI", "Card", "Other"]


# Initialize database for both local and Render deployment
db.init_db()


def clean(d):
    """Validate one expense. Returns (data, error)."""

    d = d or {}

    name = str(d.get("name", "")).strip()

    if not name:
        return None, "Enter the expense name."

    try:
        amount = round(float(d.get("amount")), 2)
    except (TypeError, ValueError):
        return None, "Amount must be a number."

    if amount <= 0:
        return None, "Amount must be more than ₹0."

    if d.get("category") not in db.CATEGORIES:
        return None, "Pick a category."

    try:
        datetime.strptime(str(d.get("date")), "%Y-%m-%d")
    except ValueError:
        return None, "Pick a valid date."

    method = d.get("method") if d.get("method") in METHODS else "Cash"

    return {
        "name": name[:80],
        "amount": amount,
        "category": d["category"],
        "date": d["date"],
        "method": method,
        "notes": str(d.get("notes", ""))[:200]
    }, None


def budget_alert(category, day):
    """Message if category is close to or over monthly budget."""

    row = next(
        (b for b in db.budgets_status(day[:7])
         if b["category"] == category),
        None
    )

    if not row or row["budget"] <= 0:
        return None

    if row["spent"] > row["budget"]:
        return f"Over {category} budget by ₹{row['spent'] - row['budget']:,.0f}"

    if row["pct"] >= 80:
        return f"{row['pct']}% of your {category} budget is used"

    return None


# Home page
@app.get("/")
def home():
    return send_from_directory(FRONT, "index.html")


@app.get("/welcome")
def welcome():
    return send_from_directory(FRONT, "landing.html")


# Categories and payment methods
@app.get("/api/meta")
def meta():
    return jsonify(
        categories=db.CATEGORIES,
        methods=METHODS
    )


# Get expenses
@app.get("/api/expenses")
def expenses():
    a = request.args

    return jsonify(
        db.list_expenses(
            a.get("category", ""),
            a.get("start", ""),
            a.get("end", "")
        )
    )


# Add expense
@app.post("/api/expenses")
def create():
    d, err = clean(request.get_json(silent=True))

    if err:
        return jsonify(error=err), 400

    eid = db.add_expense(d)

    return jsonify(
        id=eid,
        alert=budget_alert(d["category"], d["date"])
    ), 201


# Edit expense
@app.put("/api/expenses/<int:eid>")
def edit(eid):
    d, err = clean(request.get_json(silent=True))

    if err:
        return jsonify(error=err), 400

    if not db.update_expense(eid, d):
        return jsonify(error="Expense not found."), 404

    return jsonify(ok=True)


# Delete expense
@app.delete("/api/expenses/<int:eid>")
def remove(eid):
    if not db.delete_expense(eid):
        return jsonify(error="Expense not found."), 404

    return jsonify(ok=True)


# Dashboard summary
@app.get("/api/summary")
def summary():
    today = date.today().isoformat()
    month = request.args.get("month") or today[:7]

    s = db.month_summary(month, today)
    s["daily"] = db.daily_totals(month)
    s["recent"] = db.list_expenses()[:5]
    s["insights"] = insights.build(s, s["daily"])

    return jsonify(s)


# Pocket money
@app.put("/api/pocket-money")
def pocket():
    try:
        v = round(
            float((request.get_json(silent=True) or {}).get("amount")),
            2
        )
    except (TypeError, ValueError):
        return jsonify(error="Amount must be a number."), 400

    if v < 0:
        return jsonify(error="Amount cannot be negative."), 400

    db.set_pocket_money(v)

    return jsonify(ok=True)


# CSV upload
@app.post("/api/upload-csv")
def upload_csv():
    f = request.files.get("file")

    if not f or not f.filename.lower().endswith(".csv"):
        return jsonify(error="Please choose a .csv file."), 400

    rows, skipped, err = csv_processing.parse(
        f, db.CATEGORIES, METHODS
    )

    if err:
        return jsonify(error=err), 400

    for r in rows:
        db.add_expense(r)

    return jsonify(
        imported=len(rows),
        skipped=skipped,
        total=round(sum(r["amount"] for r in rows), 2)
    )


# Sample CSV
@app.get("/sample.csv")
def sample():
    path = os.path.join(BASE_DIR, "sample_expenses.csv")

    with open(path, encoding="utf-8") as f:
        content = f.read()

    return Response(
        content,
        mimetype="text/csv",
        headers={
            "Content-Disposition":
            "attachment; filename=sample_expenses.csv"
        }
    )


# Export CSV
@app.get("/export.csv")
def export_csv():
    a = request.args

    rows = db.list_expenses(
        a.get("category", ""),
        a.get("start", ""),
        a.get("end", "")
    )

    buf = io.StringIO()
    w = csv.writer(buf)

    w.writerow([
        "date", "description", "amount", "category", "method"
    ])

    for r in sorted(rows, key=lambda r: (r["date"], r["id"])):
        name = r["name"]

        if name[:1] in "=+-@":
            name = "'" + name

        w.writerow([
            r["date"],
            name,
            r["amount"],
            r["category"],
            r["method"]
        ])

    return Response(
        buf.getvalue().encode("utf-8-sig"),
        mimetype="text/csv",
        headers={
            "Content-Disposition":
            f"attachment; filename=my_expenses_{date.today().isoformat()}.csv"
        }
    )


# Budgets
@app.get("/api/budgets")
def budgets():
    return jsonify(
        db.budgets_status(date.today().strftime("%Y-%m"))
    )


@app.put("/api/budgets")
def set_budget():
    d = request.get_json(silent=True) or {}

    if d.get("category") not in db.CATEGORIES:
        return jsonify(error="Pick a valid category."), 400

    try:
        amount = round(float(d.get("amount")), 2)
    except (TypeError, ValueError):
        return jsonify(error="Amount must be a number."), 400

    if amount < 0:
        return jsonify(error="Budget cannot be negative."), 400

    db.set_budget(d["category"], amount)

    return jsonify(ok=True)


# Savings goal
@app.get("/api/goal")
def goal():
    today = date.today()

    s = db.month_summary(
        today.strftime("%Y-%m"),
        today.isoformat()
    )

    g = db.get_goal()
    saved = max(s["remaining"], 0)

    return jsonify(
        goal=g,
        saved=saved,
        pocket_money=s["pocket_money"],
        spent=s["total_spent"],
        pct=min(round(saved / g * 100), 100) if g > 0 else 0
    )


@app.put("/api/goal")
def set_goal():
    try:
        v = round(
            float((request.get_json(silent=True) or {}).get("amount")),
            2
        )
    except (TypeError, ValueError):
        return jsonify(error="Amount must be a number."), 400

    if v < 0:
        return jsonify(error="Goal cannot be negative."), 400

    db.set_goal(v)

    return jsonify(ok=True)


# Reset data
@app.post("/api/reset")
def reset():
    if (request.get_json(silent=True) or {}).get("confirm") != "DELETE":
        return jsonify(error="Type DELETE to confirm."), 400

    db.reset_all()

    return jsonify(ok=True)


# Analytics
@app.get("/api/analytics")
def analytics():
    return jsonify(
        monthly=db.monthly_totals()
    )


# AI report
@app.get("/api/report")
def report():
    today = date.today()
    month = today.strftime("%Y-%m")

    prev = (
        today.replace(day=1) - timedelta(days=1)
    ).strftime("%Y-%m")

    s = db.month_summary(month, today.isoformat())

    items = db.list_expenses(
        start=month + "-01",
        end=month + "-31"
    )

    data = {
        "month": month,
        "total_spent": s["total_spent"],
        "pocket_money": s["pocket_money"],
        "remaining": s["remaining"],
        "by_category": s["by_category"],
        "count": len(items),
        "prev_total": db.month_summary(
            prev, today.isoformat()
        )["total_spent"],
        "top_expenses": [
            {
                "name": i["name"],
                "amount": i["amount"],
                "date": i["date"]
            }
            for i in sorted(
                items,
                key=lambda i: -i["amount"]
            )[:3]
        ]
    }

    return jsonify(ai_report.generate(data))


# Run locally
if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )