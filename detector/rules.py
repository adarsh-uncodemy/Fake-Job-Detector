"""Rule-based red flags: the 'security' half of the project.
Each rule has a weight (0-1). Rules marked hard are classic scam behaviour (money / private data)."""
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    id: str
    label: str
    weight: float
    reason: str
    patterns: tuple
    hard: bool = False


def _p(*pats):
    return tuple(re.compile(p, re.I) for p in pats)


RULES = [
    Rule("upfront_fee", "Asks for money upfront", 0.55,
         "Genuine employers never charge for registration, training, kits or security deposits.",
         _p(r"\b(?:registration|processing|training|security|application|joining|admin|verification|refundable|onboarding)\s+(?:fees?|deposits?|charges?|amount)\b",
            r"\b(?:pay|deposit|transfer|send)\b[^.\n]{0,40}\b(?:fees?|deposit|charges?)\b",
            r"\b(?:buy|purchase)\b[^.\n]{0,40}\b(?:equipment|laptop|kit|software|starter)\b"), hard=True),
    Rule("sensitive_info", "Asks for bank or ID details", 0.45,
         "Never share bank details, OTPs, Aadhaar/SSN or ID copies before a verified, written offer.",
         _p(r"\b(?:send|share|provide|submit|give|email|whatsapp)\b[^.\n]{0,50}\b(?:bank|account\s+number|credit\s+card|ssn|social\s+security|aadhaa?r|pan\s+card|passport|otp|cvv|pin)\b",
            r"\b(?:otp|cvv|upi\s+pin)\b"), hard=True),
    Rule("personal_email", "Uses a free personal email", 0.30,
         "Real companies hire from their own domain, not gmail / yahoo / outlook.",
         _p(r"[\w.+-]+@(?:gmail|yahoo|ymail|outlook|hotmail|rediffmail|aol|proton(?:mail)?)\.(?:com|in|me)\b")),
    Rule("chat_contact", "Moves you to WhatsApp / Telegram", 0.30,
         "Recruiters rarely run hiring over chat apps. Scammers do, to avoid a paper trail.",
         _p(r"\b(?:whats\s?app|telegram|wechat|hangouts)\b", r"\bsignal\s+app\b")),
    Rule("no_interview", "Hiring without an interview", 0.30,
         "Instant selection with no interview is a common bait.",
         _p(r"\bno\s+interview\b", r"\bwithout\s+(?:an?\s+)?interview\b",
            r"\b(?:instant(?:ly)?|direct(?:ly)?)\s+(?:hired|selected|joining|offer)\b")),
    Rule("unrealistic_pay", "Unrealistic or guaranteed pay", 0.30,
         "Very high pay for easy work, or guaranteed income, is a warning sign.",
         _p(r"\bearn\b[^.\n]{0,25}(?:\$|₹|rs\.?|inr|usd)\s?[\d,]+\s*k?\s*(?:per|a|/)\s*(?:day|week|hour)",
            r"(?:\$|₹|rs\.?)\s?[\d,]{4,}\s*(?:per|a|/)\s*(?:day|daily)",
            r"\b(?:guaranteed\s+(?:income|salary|earning)s?|unlimited\s+earnings?|easy\s+money|get\s+rich)\b")),
    Rule("easy_work", "Typical scam 'easy work'", 0.25,
         "Copy-paste, form filling, like-and-share and ad posting jobs are common scam types.",
         _p(r"\b(?:copy[\s-]?paste|form\s+filling|typing\s+jobs?|captcha|like\s+(?:and|&)\s+share|ad\s+posting)\b")),
    Rule("crypto_wire", "Mentions crypto, wire or gift cards", 0.35,
         "Payment by crypto, wire, gift cards or cheques to deposit is typical of fraud.",
         _p(r"\b(?:bitcoin|crypto(?:currency)?\s+wallet|wire\s+transfer|western\s+union|moneygram|gift\s+cards?|cashier'?s\s+che(?:ck|que)|deposit\s+the\s+che(?:ck|que))\b")),
    Rule("urgency", "Pressure and urgency", 0.20,
         "Scammers rush you so that you do not check the facts.",
         _p(r"\b(?:urgent(?:ly)?|immediate(?:ly)?\s+(?:joining|hiring|start)|limited\s+(?:seats|positions|vacancies)|apply\s+(?:now|today|immediately)|hurry|act\s+fast)\b")),
    Rule("short_url", "Shortened link", 0.15,
         "Shortened links hide where you are really going.",
         _p(r"\b(?:bit\.ly|tinyurl\.com|goo\.gl|cutt\.ly|rb\.gy|is\.gd|t\.co)/\S+")),
    Rule("no_experience", "'No experience needed'", 0.12,
         "Fine for entry roles, but suspicious when combined with high pay or other flags.",
         _p(r"\bno\s+(?:prior\s+)?(?:experience|skills?|qualification)s?\s+(?:needed|required|necessary)\b")),
    Rule("excess_exclaim", "Too many exclamation marks", 0.10,
         "Professional postings are written calmly.",
         _p(r"!{2,}")),
]

RULE_BY_ID = {r.id: r for r in RULES}


def analyze_rules(text: str):
    """Return (score 0-1, flags, spans). spans = (start, end, rule_id) for highlighting."""
    spans, hits = [], {}
    for r in RULES:
        for pat in r.patterns:
            for m in pat.finditer(text):
                spans.append((m.start(), m.end(), r.id))
                hits[r.id] = hits.get(r.id, 0) + 1

    # whole-text signals (nothing to highlight)
    letters = [c for c in text if c.isalpha()]
    if len(text) < 300:
        hits["too_short"] = 1
    if len(letters) > 60 and sum(c.isupper() for c in letters) / len(letters) > 0.35:
        hits["all_caps"] = 1

    flags = []
    for rid, n in hits.items():
        if rid in RULE_BY_ID:
            r = RULE_BY_ID[rid]
            flags.append({"id": rid, "label": r.label, "reason": r.reason, "weight": r.weight, "hard": r.hard, "count": n})
        elif rid == "too_short":
            flags.append({"id": rid, "label": "Very short posting", "reason": "Real postings usually describe the role, requirements and company in detail.", "weight": 0.12, "hard": False, "count": 1})
        elif rid == "all_caps":
            flags.append({"id": rid, "label": "Lots of CAPITAL LETTERS", "reason": "Shouting text is common in spam and scams.", "weight": 0.12, "hard": False, "count": 1})

    # noisy-or: every extra flag raises the score but it never exceeds 1
    keep = 1.0
    for f in flags:
        keep *= 1 - f["weight"]
    flags.sort(key=lambda f: (not f["hard"], -f["weight"]))
    return 1 - keep, flags, spans
