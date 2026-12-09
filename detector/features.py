"""Text preparation shared by training and prediction (they MUST match)."""
import re

TEXT_COLUMNS = ["title", "company_profile", "description", "requirements", "benefits"]

_TAGS = re.compile(r"<[^>]+>")
_PLACEHOLDER = re.compile(r"#(URL|EMAIL|PHONE)_[0-9a-fA-F]+#")  # Kaggle data hides these as #EMAIL_xxx#
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_URL = re.compile(r"(?:https?://|www\.)\S+", re.I)
_PHONE = re.compile(r"(?<!\w)\+?\d[\d\s().-]{8,}\d(?!\w)")


def clean_text(text: str) -> str:
    """Remove HTML, and turn emails / links / phone numbers into tokens so the model sees the same
    signal for real input and for the anonymised Kaggle placeholders."""
    t = _TAGS.sub(" ", text or "")
    t = _PLACEHOLDER.sub(lambda m: f" {m.group(1).lower()}token ", t)
    t = _EMAIL.sub(" emailtoken ", t)
    t = _URL.sub(" urltoken ", t)
    t = _PHONE.sub(" phonetoken ", t)
    return re.sub(r"\s+", " ", t).strip()


def build_text(row) -> str:
    """Join the text columns of one dataset row into a single string."""
    parts = []
    for col in TEXT_COLUMNS:
        v = row.get(col, "") if hasattr(row, "get") else ""
        if isinstance(v, str) and v.strip():
            parts.append(v)
    return " ".join(parts)
