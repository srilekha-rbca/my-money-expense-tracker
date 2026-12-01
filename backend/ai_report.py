"""Spending report. Uses the Claude API if ANTHROPIC_API_KEY is set, else a rule-based report.
The key is read on the server only and never reaches the browser."""
import os, json, urllib.request


def rule_based(d):
    total, pocket = d["total_spent"], d["pocket_money"]
    if total == 0:
        return "You have no expenses this month yet. Add some expenses or import a CSV to get your report."
    top = d["by_category"][0]
    out = [f"This month you spent ₹{total:,.0f} across {d['count']} expenses.",
           f"Your highest spending category is {top['category']}: ₹{top['total']:,.0f} ({top['total'] / total * 100:.0f}% of the total)."]
    if d["top_expenses"]:
        b = d["top_expenses"][0]
        out.append(f"Your biggest single expense was {b['name']} (₹{b['amount']:,.0f}) on {b['date']}.")
    if pocket > 0:
        out.append(f"You have used {total / pocket * 100:.0f}% of your ₹{pocket:,.0f} pocket money; ₹{pocket - total:,.0f} remains.")
    if d["prev_total"] > 0:
        diff = total - d["prev_total"]
        out.append(f"Compared with last month (₹{d['prev_total']:,.0f}), you spent ₹{abs(diff):,.0f} {'more' if diff > 0 else 'less'}.")
    out.append(f"Saving idea: try setting a limit for {top['category']}, and move whatever you do not spend into savings at the start of the month.")
    return "\n\n".join(out)


def ask_claude(d, key):
    prompt = ("You are a friendly money coach for a college student in India. Using ONLY the data below, write a short report "
              "(under 180 words, plain language, amounts in ₹): where most money went, spending pattern, 2-3 practical saving tips. "
              "Do not invent any number that is not in the data.\n\nDATA:\n" + json.dumps(d, ensure_ascii=False))
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", method="POST",
        data=json.dumps({"model": "claude-sonnet-5-5", "max_tokens": 600, "messages": [{"role": "user", "content": prompt}]}).encode(),
        headers={"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return "".join(b.get("text", "") for b in json.load(r)["content"]).strip()


def generate(d):
    key = os.environ.get("ANTHROPIC_API_KEY")
    if key and d["total_spent"] > 0:
        try:
            return {"source": "AI report (Claude)", "text": ask_claude(d, key)}
        except Exception:
            pass
    return {"source": "Basic report (no AI key set)", "text": rule_based(d)}
