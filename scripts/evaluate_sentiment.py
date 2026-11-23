import argparse, json, csv
from pathlib import Path
from sklearn.metrics import accuracy_score, f1_score, precision_recall_fscore_support, confusion_matrix

def load_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", default="data/processed/test.csv")
    ap.add_argument("--model-dir", default="models/rubert-news-sentiment")
    ap.add_argument("--out", default="data/reports/eval_report.json")
    args = ap.parse_args()
    rows = [r for r in load_csv(args.test) if (r.get("label") or "").strip()]
    from transformers import pipeline
    pipe = pipeline("text-classification", model=args.model_dir)
    LABEL_MAP = {"label_0":"negative","label_1":"neutral","label_2":"positive","negative":"negative","neutral":"neutral","positive":"positive"}
    y_true=[r["label"].strip().lower() for r in rows]
    y_pred=[]
    for r in rows:
        res = pipe(r["text"][:512])[0]
        raw = str(res.get("label","")).lower()
        y_pred.append(LABEL_MAP.get(raw, "neutral"))
    acc = accuracy_score(y_true, y_pred)
    macro = f1_score(y_true, y_pred, average="macro")
    p, rec, f1, sup = precision_recall_fscore_support(y_true, y_pred, labels=["negative","neutral","positive"], zero_division=0)
    cm = confusion_matrix(y_true, y_pred, labels=["negative","neutral","positive"]).tolist()
    report = {
        "n": len(rows),
        "accuracy": acc,
        "macro_f1": macro,
        "per_class": {c: {"precision": float(p[i]), "recall": float(rec[i]), "f1": float(f1[i]), "support": int(sup[i])} for i,c in enumerate(["negative","neutral","positive"])},
        "confusion_matrix": cm,
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
