"""CSV import: validate the file with Pandas and turn rows into expenses."""
import re
import pandas as pd

KEYWORDS = {
    "Food": ["swiggy", "zomato", "lunch", "dinner", "breakfast", "biriyani", "tea", "coffee", "snack", "food", "hotel"],
    "Travel": ["bus", "uber", "ola", "auto", "train", "petrol", "metro", "ticket"],
    "Shopping": ["dress", "amazon", "flipkart", "shirt", "shoes", "shopping"],
    "Education": ["book", "notebook", "pen", "fees", "course", "exam", "xerox"],
    "Entertainment": ["movie", "netflix", "game", "spotify"],
    "Healthcare": ["hospital", "medicine", "doctor", "pharmacy", "clinic"],
    "Bills": ["recharge", "electricity", "wifi", "bill", "rent"],
}


def guess_category(name):
    n = name.lower()
    for cat, words in KEYWORDS.items():
        if any(w in n for w in words):
            return cat
    return "Other"


def parse(file, categories, methods):
    """Returns (rows, skipped, error)."""
    try:
        df = pd.read_csv(file)
    except Exception:
        return None, 0, "Could not read this file. Please save it as a .csv file."
    df.columns = [str(c).strip().lower() for c in df.columns]
    if "name" in df.columns and "description" not in df.columns:
        df = df.rename(columns={"name": "description"})
    missing = {"date", "description", "amount"} - set(df.columns)
    if missing:
        return None, 0, "Missing column(s): " + ", ".join(sorted(missing)) + ". Required: date, description, amount."
    if len(df) > 2000:
        return None, 0, "Too many rows. Please upload up to 2000 rows."
    rows, skipped = [], 0
    for _, r in df.iterrows():
        try:
            raw = str(r["date"]).strip()
            iso = bool(re.match(r"^\d{4}-\d{1,2}-\d{1,2}", raw))  # 2026-11-28 is year-first; 28-11-2026 is day-first
            date = pd.to_datetime(raw, dayfirst=not iso).strftime("%Y-%m-%d")
            amount = round(float(r["amount"]), 2)
            name = str(r["description"]).strip()
        except Exception:
            skipped += 1
            continue
        if amount <= 0 or not name or name.lower() == "nan":
            skipped += 1
            continue
        cat = str(r.get("category", "")).strip().title()
        if cat not in categories:
            cat = guess_category(name)
        m = str(r.get("method", "")).strip()
        m = "UPI" if m.upper() == "UPI" else m.title()
        rows.append({"name": name[:80], "amount": amount, "category": cat, "date": date,
                     "method": m if m in methods else "Cash", "notes": "Imported from CSV"})
    if not rows:
        return None, skipped, "No valid rows found in this file."
    return rows, skipped, None
