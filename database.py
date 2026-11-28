"""Database layer: all SQLite operations live here."""
import sqlite3, os

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "database", "mymoney.db")
CATEGORIES = ["Food", "Travel", "Shopping", "Education", "Entertainment", "Healthcare", "Bills", "Other"]


def conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c


def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    with conn() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS expenses(
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, amount REAL NOT NULL,
            category TEXT NOT NULL, date TEXT NOT NULL, method TEXT DEFAULT 'Cash', notes TEXT DEFAULT '')""")
        c.execute("CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT)")
        c.execute("INSERT OR IGNORE INTO settings VALUES('pocket_money','0')")
        c.execute("INSERT OR IGNORE INTO settings VALUES('savings_goal','0')")
        c.execute("CREATE TABLE IF NOT EXISTS budgets(category TEXT PRIMARY KEY, amount REAL NOT NULL)")


def list_expenses(category="", start="", end=""):
    q, p = "SELECT * FROM expenses WHERE 1=1", []
    if category: q += " AND category=?"; p.append(category)
    if start: q += " AND date>=?"; p.append(start)
    if end: q += " AND date<=?"; p.append(end)
    with conn() as c:
        return [dict(r) for r in c.execute(q + " ORDER BY date DESC, id DESC", p)]


def add_expense(d):
    with conn() as c:
        cur = c.execute("INSERT INTO expenses(name,amount,category,date,method,notes) VALUES(?,?,?,?,?,?)",
                        (d["name"], d["amount"], d["category"], d["date"], d["method"], d["notes"]))
        return cur.lastrowid


def update_expense(eid, d):
    with conn() as c:
        cur = c.execute("UPDATE expenses SET name=?,amount=?,category=?,date=?,method=?,notes=? WHERE id=?",
                        (d["name"], d["amount"], d["category"], d["date"], d["method"], d["notes"], eid))
        return cur.rowcount > 0


def delete_expense(eid):
    with conn() as c:
        return c.execute("DELETE FROM expenses WHERE id=?", (eid,)).rowcount > 0


def get_pocket_money():
    with conn() as c:
        return float(c.execute("SELECT value FROM settings WHERE key='pocket_money'").fetchone()[0])


def set_pocket_money(v):
    with conn() as c:
        c.execute("UPDATE settings SET value=? WHERE key='pocket_money'", (str(v),))


def month_summary(month, today):
    """month = 'YYYY-MM'. Everything is calculated from the database."""
    with conn() as c:
        total = c.execute("SELECT COALESCE(SUM(amount),0) FROM expenses WHERE substr(date,1,7)=?", (month,)).fetchone()[0]
        day = c.execute("SELECT COALESCE(SUM(amount),0) FROM expenses WHERE date=?", (today,)).fetchone()[0]
        cats = c.execute("SELECT category, SUM(amount) t FROM expenses WHERE substr(date,1,7)=? GROUP BY category ORDER BY t DESC", (month,)).fetchall()
    pocket = get_pocket_money()
    return {"pocket_money": pocket, "total_spent": total, "remaining": pocket - total,
            "today_spent": day, "by_category": [{"category": r[0], "total": r[1]} for r in cats]}


def daily_totals(month):
    with conn() as c:
        rows = c.execute("SELECT date, SUM(amount) FROM expenses WHERE substr(date,1,7)=? GROUP BY date ORDER BY date", (month,)).fetchall()
    return [{"date": r[0], "total": r[1]} for r in rows]


def monthly_totals(n=6):
    with conn() as c:
        rows = c.execute("SELECT substr(date,1,7) m, SUM(amount) FROM expenses GROUP BY m ORDER BY m DESC LIMIT ?", (n,)).fetchall()
    return [{"month": r[0], "total": r[1]} for r in reversed(rows)]


def get_goal():
    with conn() as c:
        return float(c.execute("SELECT value FROM settings WHERE key='savings_goal'").fetchone()[0])


def set_goal(v):
    with conn() as c:
        c.execute("UPDATE settings SET value=? WHERE key='savings_goal'", (str(v),))


def set_budget(category, amount):
    with conn() as c:
        if amount <= 0:
            c.execute("DELETE FROM budgets WHERE category=?", (category,))
        else:
            c.execute("INSERT OR REPLACE INTO budgets VALUES(?,?)", (category, amount))


def budgets_status(month):
    """One row per category: budget (0 = no limit), spent this month, percent used."""
    with conn() as c:
        spent = dict(c.execute("SELECT category, SUM(amount) FROM expenses WHERE substr(date,1,7)=? GROUP BY category", (month,)).fetchall())
        budgets = dict(c.execute("SELECT category, amount FROM budgets").fetchall())
    out = []
    for cat in CATEGORIES:
        b, s = budgets.get(cat, 0), spent.get(cat, 0)
        out.append({"category": cat, "budget": b, "spent": s, "pct": round(s / b * 100) if b else 0})
    return out


def reset_all():
    with conn() as c:
        c.execute("DELETE FROM expenses")
        c.execute("DELETE FROM budgets")
        c.execute("UPDATE settings SET value='0'")
