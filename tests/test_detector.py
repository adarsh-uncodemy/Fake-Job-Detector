import unittest
from detector import Detector
from detector.rules import analyze_rules
import app as flask_app

FAKE = ("URGENT HIRING!!! Earn $500 per day with copy paste jobs. No interview. Pay a refundable registration fee of Rs 1500. "
        "Send your Aadhaar and bank account details on WhatsApp or email hr.jobs@gmail.com")
REAL = ("Data Analyst at Bluepeak Analytics. We are a 120 person company with offices in Bengaluru and Pune. You will build dashboards, "
        "write SQL queries for the finance team and present findings in weekly planning meetings. Requirements: a bachelor's degree, "
        "two years of SQL and Python experience and clear written communication. Benefits include health insurance, paid leave and a learning "
        "budget. Apply on our careers page; shortlisted candidates have two video interviews with the hiring team.")


class RuleTests(unittest.TestCase):
    def test_fake_has_hard_flags(self):
        score, flags, spans = analyze_rules(FAKE)
        ids = {f["id"] for f in flags}
        self.assertTrue({"upfront_fee", "sensitive_info", "personal_email", "chat_contact", "no_interview"} <= ids)
        self.assertGreater(score, 0.9)
        self.assertTrue(spans)

    def test_real_has_no_flags(self):
        score, flags, _ = analyze_rules(REAL)
        self.assertEqual(flags, [])
        self.assertEqual(score, 0)


class DetectorTests(unittest.TestCase):
    def setUp(self):
        self.d = Detector(model_path="/nonexistent/model.joblib")  # rules-only

    def test_levels(self):
        self.assertEqual(self.d.analyze(FAKE)["level"], "fake")
        self.assertEqual(self.d.analyze(REAL)["level"], "real")

    def test_segments_rebuild_text(self):
        r = self.d.analyze(FAKE)
        self.assertEqual("".join(s["text"] for s in r["segments"]), FAKE)
        self.assertTrue(any(s["flag"] for s in r["segments"]))

    def test_hard_flag_floor(self):
        r = self.d.analyze("Please send your bank account details to start. " + REAL)
        self.assertGreaterEqual(r["score"], 70)


class ApiTests(unittest.TestCase):
    def setUp(self):
        flask_app.app.testing = True
        flask_app._hits.clear()
        self.c = flask_app.app.test_client()

    def test_validation(self):
        self.assertEqual(self.c.post("/api/analyze", json={"text": "short"}).status_code, 400)
        self.assertEqual(self.c.post("/api/analyze", data="nope").status_code, 400)

    def test_ok_and_html_not_executed(self):
        r = self.c.post("/api/analyze", json={"text": "<script>alert(1)</script> " + FAKE})
        self.assertEqual(r.status_code, 200)
        self.assertIn("score", r.get_json())  # raw text is returned as data; the UI inserts it with textContent

    def test_rate_limit(self):
        for _ in range(30):
            self.c.post("/api/analyze", json={"text": FAKE})
        self.assertEqual(self.c.post("/api/analyze", json={"text": FAKE}).status_code, 429)


if __name__ == "__main__":
    unittest.main()
