"""Combines the ML model (TF-IDF + Logistic Regression) with the rule engine."""
import json
import os
import re
from pathlib import Path

import joblib

from .features import clean_text
from .rules import RULE_BY_ID, analyze_rules

ROOT = Path(__file__).resolve().parent.parent
MAX_CHARS = 20000
TIPS = {
    "real": ["Still verify the company on its official website or LinkedIn before applying.",
             "Check that the recruiter email uses the company domain."],
    "suspicious": ["Do not share documents, bank details or money until you have verified the company.",
                   "Search the company name plus 'scam' and check reviews.",
                   "Ask for an interview on an official video platform and an offer letter on company letterhead."],
    "fake": ["Do not pay anything and do not share ID or bank details.",
             "Report the post on the job site where you found it.",
             "In India you can report cyber fraud at cybercrime.gov.in or call 1930."],
}


class Detector:
    def __init__(self, model_path=None):
        self.model_path = Path(model_path or os.environ.get("MODEL_PATH", ROOT / "model.joblib"))
        self.vec = self.clf = self.names = None
        self.threshold = 0.5
        self.metrics = None
        if self.model_path.exists():
            bundle = joblib.load(self.model_path)
            self.vec, self.clf, self.threshold = bundle["vectorizer"], bundle["classifier"], float(bundle["threshold"])
            self.names = self.vec.get_feature_names_out()
            mfile = self.model_path.with_name("metrics.json")
            if mfile.exists():
                self.metrics = json.loads(mfile.read_text())

    @property
    def ready(self):
        return self.clf is not None

    # ---------- ML part ----------
    def _ml(self, text):
        x = self.vec.transform([clean_text(text)])
        p = float(self.clf.predict_proba(x)[0, 1])
        thr = min(max(self.threshold, 0.02), 0.98)
        score = p / (2 * thr) if p < thr else 0.5 + 0.5 * (p - thr) / (1 - thr)  # threshold maps to 0.5
        coo = x.tocoo()
        contrib = sorted(((float(v * self.clf.coef_[0][j]), self.names[j]) for j, v in zip(coo.col, coo.data)), reverse=True)
        return p, score, [(c, t) for c, t in contrib if c > 0.05][:12]

    def _ml_spans(self, text, terms, taken):
        spans = []
        for _, term in terms:
            if "token" in term:
                continue
            pat = re.compile(r"\b" + r"\W+".join(re.escape(w) for w in term.split()) + r"\b", re.I)
            for m in pat.finditer(text):
                if not any(m.start() < e and s < m.end() for s, e, _ in taken + spans):
                    spans.append((m.start(), m.end(), "ml:" + term))
        return spans

    # ---------- main ----------
    def analyze(self, text: str):
        text = text.strip()[:MAX_CHARS]
        r_score, flags, r_spans = analyze_rules(text)
        hard = any(f["hard"] for f in flags)

        ml = None
        spans = list(r_spans)
        if self.ready:
            p, m_score, terms = self._ml(text)
            ml = {"probability": round(p, 4), "score": round(m_score, 4)}
            final = 0.6 * m_score + 0.4 * r_score
            if m_score >= 0.5:  # only highlight model terms when the model itself leans fake
                spans += self._ml_spans(text, terms, r_spans)
        else:
            final = r_score
        if hard:
            final = max(final, 0.7)

        score = round(min(max(final, 0), 1) * 100)
        level = "fake" if score >= 60 else "suspicious" if score >= 35 else "real"
        verdict = {"fake": "Likely fake", "suspicious": "Suspicious", "real": "Looks real"}[level]
        return {
            "score": score, "level": level, "verdict": verdict,
            "mode": "ml+rules" if self.ready else "rules-only",
            "ml": ml, "rules": {"score": round(r_score, 4)},
            "flags": flags, "segments": self._segments(text, spans), "tips": TIPS[level],
        }

    @staticmethod
    def _segments(text, spans):
        """Split the text into plain and highlighted pieces (rules win over ML terms on overlap)."""
        chosen = []
        for s, e, rid in sorted(spans, key=lambda x: (x[2].startswith("ml:"), x[0], -(x[1] - x[0]))):
            if not any(s < ce and cs < e for cs, ce, _ in chosen):
                chosen.append((s, e, rid))
        chosen.sort()
        out, pos = [], 0
        for s, e, rid in chosen:
            if s > pos:
                out.append({"text": text[pos:s], "flag": None})
            if rid.startswith("ml:"):
                flag = {"kind": "ml", "label": "Common in fake postings", "reason": f"The model links “{rid[3:]}” with fake job posts."}
            else:
                r = RULE_BY_ID[rid]
                flag = {"kind": "rule", "label": r.label, "reason": r.reason}
            out.append({"text": text[s:e], "flag": flag})
            pos = e
        if pos < len(text):
            out.append({"text": text[pos:], "flag": None})
        return out
