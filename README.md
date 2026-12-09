# Fake Job Posting Detector (Python, NLP, Flask)

Paste a job description and get a **Real / Suspicious / Likely fake** score with the red-flag words highlighted.
Optional Chrome extension: select text on any job page and check it in one click.

It combines two ideas:
1. **Machine learning (NLP):** TF-IDF word and bigram features + Logistic Regression, trained on the Kaggle *Real / Fake Job Posting Prediction* dataset.
2. **Security rules:** scam patterns such as upfront fees, requests for bank or ID details, free personal email, WhatsApp / Telegram contact, "no interview", unrealistic pay, urgency.

Final score = 60% model + 40% rules. If a "hard" rule fires (money or private data requested) the score is at least 70.

## Setup
Python 3.10+
```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 1. Get the dataset
Download **fake_job_postings.csv** (about 17.9k postings, roughly 5% fraudulent) and put it in `data/`:
```bash
kaggle datasets download -d shivamb/real-or-fake-fake-jobposting-prediction --unzip -p data
```
(or download from Kaggle in the browser).

### 2. Train
```bash
python train.py            # add --tune to search the regularisation strength
```
It prints precision, recall, F1, ROC-AUC and PR-AUC on a held-out test set and writes `model.joblib` and `metrics.json`.
Because only about 5% of postings are fake, **accuracy is a misleading metric here**. Look at recall and precision for the fake class.

> No Kaggle account yet? `python make_sample_data.py && python train.py --demo` trains on a tiny synthetic set so you can test the app.
> Its metrics are meaningless (perfect scores on easy fake data). Re-train on the real dataset before trusting any result.

### 3. Run the app
```bash
python app.py              # http://127.0.0.1:5000
```
Without `model.joblib` the app still works in **rules-only** mode and says so.

### 4. Tests
```bash
python -m unittest discover -s tests -t .
```

## Chrome extension (optional)
1. Keep `python app.py` running.
2. Open `chrome://extensions`, turn on **Developer mode**, click **Load unpacked** and choose the `extension/` folder.
3. On any job page, select the description text, click the extension icon and press **Check selected text**.

To use a hosted server, change `API` in `extension/popup.js` and add the URL to `host_permissions` in `extension/manifest.json`.

## How it works
| Part | File |
|---|---|
| Text cleaning (HTML, emails, links, phones to tokens) | `detector/features.py` |
| Red-flag rules and weights | `detector/rules.py` |
| Model loading, blending, highlight segments | `detector/analyze.py` |
| Training, threshold choice, metrics | `train.py` |
| API and rate limit | `app.py` |
| UI | `templates/index.html`, `static/` |

The decision threshold is chosen on a validation split (best F1) and mapped to 0.5 on the model score, so the model and rules share one 0-100 scale.
Highlights: rule matches are orange; model terms (words with the largest positive weight in the text) are yellow and only shown when the model itself leans fake.

## API
- `POST /api/analyze` with `{ "text": "..." }` returns `score`, `level`, `verdict`, `flags`, `segments` (text pieces with optional flag info) and `tips`
- `GET /api/model-info`, `GET /api/health`

## Limits and honest notes
- The Kaggle data is English, mostly US-centric and several years old. The model learns its patterns, so new scam styles can slip through. The rules add coverage (including common India-specific tricks) but are not complete.
- A high score is a warning, not proof, and a low score is not a guarantee. Always verify the company yourself.
- The server does not store pasted text. Do not expose it publicly without HTTPS, and keep the in-memory rate limit or add a stronger one.
- BERT (for example DistilBERT fine-tuning) is a natural upgrade for better recall on subtle fakes. It is not included because it needs a GPU and much more setup.
