# MoodNews Dataset Preparation Pipeline

## Install
```bash
pip install -r requirements-dataset.txt
```

## Export DB (read-only)
```bash
cd /home/lina/news-sentiment
python scripts/dataset/export_db.py --output data/raw/moodnews_export.csv
```

## Download public dataset (verify repo first)
```bash
python scripts/dataset/download_datasets.py --dataset <org/name> --split train --output data/raw/<name>.jsonl
```

## Normalize & merge
```bash
python scripts/dataset/normalize_merge.py --inputs data/raw/moodnews_export.csv data/raw/*.jsonl --output data/interim/merged.jsonl
```

## Label template (optional predictions, unverified)
```bash
python scripts/dataset/label_template.py --input data/interim/merged.jsonl --output data/processed/news_sentiment.csv
# or with preliminary predictions:
python scripts/dataset/label_template.py --input data/interim/merged.jsonl --output data/processed/news_sentiment.csv --predict
```

## Clean & validate
```bash
python scripts/dataset/clean_validate.py --input data/processed/news_sentiment.csv --output data/processed/news_sentiment_cleaned.csv
```

## Split
```bash
python scripts/dataset/split.py --input data/processed/news_sentiment_cleaned.csv --seed 42
```

## Report
```bash
python scripts/dataset/report.py
```

## Tests
```bash
python -m unittest tests.dataset.test_pipeline -v
```

Synthetic tests only; not real data.
EOF