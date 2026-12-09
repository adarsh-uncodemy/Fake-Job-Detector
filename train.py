"""Train the fake-job classifier.

  python train.py                 # uses data/fake_job_postings.csv (Kaggle)
  python train.py --demo          # uses synthetic data/sample_jobs.csv (smoke test only)
  python train.py --tune          # also searches the regularisation strength C
"""
import argparse
import json
import sys
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, confusion_matrix, f1_score, precision_recall_curve,
                             precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import train_test_split

from detector.features import build_text, clean_text

KAGGLE_HELP = """Dataset not found: {path}
Download 'Real / Fake Job Posting Prediction' (fake_job_postings.csv) from Kaggle:
  kaggle datasets download -d shivamb/real-or-fake-fake-jobposting-prediction --unzip -p data
or download it in the browser and place the CSV at {path}.
To only test the pipeline, run:  python make_sample_data.py && python train.py --demo"""


def best_threshold(y, p):
    prec, rec, thr = precision_recall_curve(y, p)
    f1 = 2 * prec[:-1] * rec[:-1] / (prec[:-1] + rec[:-1] + 1e-12)
    return float(thr[f1.argmax()]) if len(thr) else 0.5


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/fake_job_postings.csv")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--tune", action="store_true")
    ap.add_argument("--C", type=float, default=3.0)
    args = ap.parse_args()
    path = Path("data/sample_jobs.csv" if args.demo else args.data)
    if not path.exists():
        sys.exit(KAGGLE_HELP.format(path=path))

    df = pd.read_csv(path)
    if "fraudulent" not in df.columns:
        sys.exit("The CSV needs a 'fraudulent' column (0 = real, 1 = fake).")
    df["text"] = df.apply(build_text, axis=1).map(clean_text)
    df = df[df["text"].str.len() > 20].drop_duplicates("text")
    X, y = df["text"], df["fraudulent"].astype(int)
    print(f"{len(df)} postings, {y.mean():.1%} fraudulent")

    # 70% train, 15% validation (choose threshold / C), 15% test (final report only)
    X_tr, X_tmp, y_tr, y_tmp = train_test_split(X, y, test_size=0.30, stratify=y, random_state=42)
    X_val, X_te, y_val, y_te = train_test_split(X_tmp, y_tmp, test_size=0.50, stratify=y_tmp, random_state=42)
    if y_val.sum() < 10:
        print("WARNING: very few fake postings in validation data; the threshold may be unreliable.")

    vec = TfidfVectorizer(token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z']+\b", ngram_range=(1, 2), min_df=3, max_df=0.9,
                          max_features=60000, sublinear_tf=True)
    Xtr, Xval, Xte = vec.fit_transform(X_tr), vec.transform(X_val), vec.transform(X_te)

    best_c, best_ap = args.C, -1
    for c in ([0.5, 1, 2, 5, 10, 20] if args.tune else [args.C]):
        m = LogisticRegression(C=c, max_iter=3000).fit(Xtr, y_tr)
        ap_ = average_precision_score(y_val, m.predict_proba(Xval)[:, 1])
        print(f"  C={c:<5} validation PR-AUC={ap_:.4f}")
        if ap_ > best_ap:
            best_c, best_ap = c, ap_
    clf = LogisticRegression(C=best_c, max_iter=3000).fit(Xtr, y_tr)

    thr = best_threshold(y_val, clf.predict_proba(Xval)[:, 1])
    p_te = clf.predict_proba(Xte)[:, 1]
    pred = (p_te >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_te, pred, labels=[0, 1]).ravel()
    metrics = {
        "trained_on": "synthetic demo data (NOT real accuracy)" if args.demo else path.name,
        "rows": int(len(df)), "fraud_rate": round(float(y.mean()), 4), "C": best_c, "threshold": round(thr, 4),
        "test": {
            "precision": round(precision_score(y_te, pred, zero_division=0), 4),
            "recall": round(recall_score(y_te, pred, zero_division=0), 4),
            "f1": round(f1_score(y_te, pred, zero_division=0), 4),
            "roc_auc": round(roc_auc_score(y_te, p_te), 4),
            "pr_auc": round(average_precision_score(y_te, p_te), 4),
            "confusion": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        },
    }
    names, coef = vec.get_feature_names_out(), clf.coef_[0]
    order = coef.argsort()
    metrics["top_fake_terms"] = [names[i] for i in order[::-1][:25]]
    metrics["top_real_terms"] = [names[i] for i in order[:25]]

    joblib.dump({"vectorizer": vec, "classifier": clf, "threshold": thr}, "model.joblib")
    Path("metrics.json").write_text(json.dumps(metrics, indent=2))
    print(json.dumps(metrics["test"], indent=2))
    print("Saved model.joblib and metrics.json")


if __name__ == "__main__":
    main()
