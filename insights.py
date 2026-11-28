"""Rule-based spending insights. Uses only real numbers from the database."""
from datetime import datetime


def build(s, daily):
    total, pocket = s["total_spent"], s["pocket_money"]
    if total == 0:
        return [{"kind": "info", "title": "No spending yet", "text": "Add your first expense to see insights here."}]
    top = s["by_category"][0]
    tips = [{"kind": "info", "title": f"{top['category']} is your biggest category",
             "text": f"₹{top['total']:,.0f} is {top['total'] / total * 100:.0f}% of this month's spending."}]
    if pocket > 0:
        pct = total / pocket * 100
        if pct >= 100:
            tips.append({"kind": "bad", "title": "Over budget", "text": f"You have spent ₹{total - pocket:,.0f} more than your pocket money."})
        elif pct >= 80:
            tips.append({"kind": "warn", "title": "Close to your limit", "text": f"{pct:.0f}% used. Only ₹{pocket - total:,.0f} is left."})
        else:
            tips.append({"kind": "good", "title": "You are on track", "text": f"{pct:.0f}% used. ₹{pocket - total:,.0f} is still available."})
    weekend = sum(d["total"] for d in daily if datetime.strptime(d["date"], "%Y-%m-%d").weekday() >= 5)
    if weekend / total >= 0.4:
        tips.append({"kind": "warn", "title": "Weekend spending is high", "text": f"{weekend / total * 100:.0f}% of your money goes out on weekends. A weekend limit can help."})
    return tips
