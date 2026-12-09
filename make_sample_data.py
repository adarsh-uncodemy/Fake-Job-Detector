"""Creates a small SYNTHETIC dataset so you can smoke-test the pipeline without Kaggle.
Do not use it to judge accuracy: it is far easier than real data."""
import csv
import random
from pathlib import Path

rnd = random.Random(42)
COMPANIES = ["Northwind Systems", "Bluepeak Analytics", "Orbit Logistics", "Greenfield Health", "Kite Software", "Aster Retail"]
ROLES = ["Software Engineer", "Data Analyst", "Project Coordinator", "Customer Support Executive", "QA Engineer", "Accountant", "Marketing Associate"]
REAL_TASKS = ["design and test features with the product team", "prepare weekly reports for management", "coordinate schedules between departments",
              "respond to customer tickets within agreed service levels", "review code and write unit tests", "reconcile monthly accounts"]
REAL_REQ = ["Bachelor's degree in a related field", "2+ years of relevant experience", "Strong written and verbal communication",
            "Proficiency with spreadsheets and ticketing tools", "Ability to work in a team"]
REAL_BEN = ["Health insurance", "Paid leave", "Learning budget", "Flexible hours", "Provident fund"]
FAKE_BITS = [
    "URGENT HIRING!!! Work from home, earn $500 per day. No interview, instant joining.",
    "Pay a refundable registration fee of Rs 1500 to confirm your seat. Limited vacancies, apply now.",
    "Send your Aadhaar and bank account details on WhatsApp to start immediately.",
    "Contact our HR manager at hr.career2026@gmail.com or on Telegram for quick selection.",
    "Simple copy paste and form filling jobs. No experience needed. Guaranteed income every week.",
    "We will send you a cheque; deposit the cheque and transfer the extra money by wire transfer to our vendor.",
    "Buy your own laptop kit from our partner, we will reimburse later. Easy money, unlimited earnings.",
    "Earn lakhs from home with ad posting and like and share tasks. Selected without interview.",
]


def real():
    c, r = rnd.choice(COMPANIES), rnd.choice(ROLES)
    return {
        "title": r,
        "company_profile": f"{c} is an established company serving customers across several regions with offices and a dedicated HR team.",
        "description": f"As a {r} you will {rnd.choice(REAL_TASKS)} and {rnd.choice(REAL_TASKS)}. You will report to a team lead and join regular planning meetings.",
        "requirements": ". ".join(rnd.sample(REAL_REQ, 3)),
        "benefits": ", ".join(rnd.sample(REAL_BEN, 3)),
        "fraudulent": 0,
    }


def fake():
    r = rnd.choice(["Data Entry Operator", "Online Typist", "Work From Home Executive", "Customer Care Associate", "Assistant Manager"])
    return {
        "title": r + (" - URGENT" if rnd.random() < 0.5 else ""),
        "company_profile": "" if rnd.random() < 0.6 else "Leading international company. Confidential.",
        "description": " ".join(rnd.sample(FAKE_BITS, 3)),
        "requirements": rnd.choice(["Smartphone and internet", "10th pass", "Anyone can apply", ""]),
        "benefits": rnd.choice(["High salary", "Weekly payment", "", "Daily income"]),
        "fraudulent": 1,
    }


if __name__ == "__main__":
    rows = [real() for _ in range(900)] + [fake() for _ in range(100)]
    rnd.shuffle(rows)
    out = Path("data/sample_jobs.csv")
    out.parent.mkdir(exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {len(rows)} synthetic rows to {out} (DEMO ONLY)")
