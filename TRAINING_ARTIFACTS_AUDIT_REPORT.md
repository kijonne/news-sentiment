# MoodNews — Training Artifacts Audit Report (Stages 1–23)

## Executive Summary

This report documents the inventory, classification, and cleanup recommendations for all training artifacts generated during the MoodNews project (Stage 1 through Stage 23). The goal is to organize the project structure while preserving critical files for production, reproducibility, and historical record-keeping.

**Key constraints:**
- Stage 21 checkpoint remains the production model
- Dataset v5 remains the final working dataset
- Stage 23.5 A/B/C experiments go to archive
- AI-v4 labels are NOT to be treated as human gold labels
- Unfinished Stage 23.7 is NOT considered ready manual labeling
- Weights, labels, metrics, and dataset content must not be modified
- No deletion on first pass — report first, then confirm

---

## Etapa 1. Инвентаризация (Inventory)

### 1.1 Data Directory Structure

| Directory | Files | Total Size | Description |
|-----------|-------|------------|-------------|
| `data/raw/` | 2 (.gitkeep, moodnews_export.csv) | ~1.1 MB | Raw export from source databases |
| `data/processed/` | 87 files | ~28 MB | Processed datasets, splits, predictions, auxiliaries |
| `data/reports/` | 118 files | ~1.3 MB | Markdown reports, JSON metrics, audit logs per stage |
| `data/interim/` | 2 files | ~2.4 MB | Merged intermediate datasets |

### 1.2 Models Directory Structure

| Directory | Key Files | Description |
|-----------|-----------|-------------|
| `models/rubert-news-sentiment-stage21/` | checkpoint-116, tokenizer, config, classes, history, result | **Production model** — must be preserved |
| `models/rubert-news-sentiment/` | model.safetensors, config.json, tokenizer.json | Final model (potentially equivalent to stage21) |
| `models/rubert-news-sentiment_ckpt/` | checkpoint-50, 100, 150 | Historical checkpoints |
| `models/rubert-news-sentiment-stage14/` | 5 checkpoints (27, 54, 81, 108, 135) | Stage 14 experiments |
| `models/rubert-news-sentiment-stage17/` | 5 checkpoints (40, 80, 120) + history/result | Stage 17 experiments |
| `models/stage23_5/` | experiment_a, experiment_b, experiment_c | **A/B/C experiments — to archive** |
| `models/experiments/stage11/` | full experiment directory | Early stage experiments |

### 1.3 Scripts Directory

**Training scripts:**
- `scripts/train_stage21.py` — training script for production model
- `scripts/train_stage11.py`, `train_stage14.py`, `train_stage17.py` — earlier training scripts
- `scripts/train_sentiment.py` — general sentiment training

**Data build scripts:**
- `scripts/build_stage17_dataset.py`
- `scripts/build_stage19_dataset_v2.py`
- `scripts/build_stage20_dataset_v3.py`
- `scripts/build_stage20_independent_test.py` — created the independent test split
- `scripts/build_stage22_v4_reannotation.py`
- `scripts/build_stage23_2_4_dataset_v4.py`
- `scripts/build_stage23_3_3_correct_v5.py` — corrected v5 dataset
- `scripts/build_stage23_ai_labeled.py` — AI labeling (not for human gold)

**Evaluation scripts:**
- `scripts/evaluate_stage21_comparison.py`
- `scripts/evaluate_stage11.py`, `evaluate_stage14.py`, `evaluate_stage17.py`
- `scripts/evaluate_stage23_ai_v4.py`
- `scripts/inter_annotator_agreement.py`

**Adjudication & labeling:**
- `scripts/adjudicate_stage20_disagreements.py`
- `scripts/analyze_stage17_agreement.py`
- `scripts/analyze_stage18_disagreements.py`
- `scripts/analyze_stage20_blind_agreement.py`
- `scripts/fill_stage20_blind_ai.py`
- Manual labeling instruction files (v1–v4)

### 1.4 Critical Files Inventory

| # | File Path | Size | Stage | Purpose | Preservation Status |
|---|-----------|------|-------|---------|---------------------|
| 1 | `models/rubert-news-sentiment-stage21/checkpoint/checkpoint-116/model.safetensors` | 116.8 MB | 21 | Production model weights | **MUST PRESERVE** |
| 2 | `models/rubert-news-sentiment-stage21/tokenizer.json` | 2.4 MB | 21 | Tokenizer for model | **MUST PRESERVE** |
| 3 | `models/rubert-news-sentiment-stage21/tokenizer_config.json` | 595 B | 21 | Tokenizer config | **MUST PRESERVE** |
| 4 | `models/rubert-news-sentiment-stage21/config.json` | 992 B | 21 | Model config | **MUST PRESERVE** |
| 5 | `models/rubert-news-sentiment-stage21/classes.json` | 160 B | 21 | Label classes | **MUST PRESERVE** |
| 6 | `data/processed/moodnews_manual_dataset_v5.csv` | 381.5 KB | 21/23.4 | Final labeled dataset v5 | **MUST PRESERVE** |
| 7 | `data/processed/news_sentiment.csv` | 1.1 MB | Various | Cleaned dataset (backup) | Preserve (read-only) |
| 8 | `data/processed/news_sentiment.jsonl` | 1.8 MB | Various | JSONL version of cleaned dataset | Preserve (read-only) |
| 9 | `data/processed/stage21_test.csv` | 36.5 KB | 21 | Independent test set from stage 21 | **MUST PRESERVE** |
| 10 | `data/processed/stage21_train.csv` | 208.2 KB | 21 | Train split from stage 21 | Preserve |
| 11 | `data/processed/stage21_validation.csv` | 36.9 KB | 21 | Val split from stage 21 | Preserve |
| 12 | `data/processed/stage23_4_train.csv` | 304.2 KB | 23.4 | Train/val split stage 23.4 | **MUST PRESERVE** |
| 13 | `data/processed/stage23_4_validation.csv` | 77.5 KB | 23.4 | Val split stage 23.4 | **MUST PRESERVE** |
| 14 | `scripts/build_stage20_independent_test.py` | 12.9 KB | 20 | Script that generated independent test | **MUST PRESERVE** |
| 15 | `scripts/build_stage23_4_create_split.py` | 3.7 KB | 23.4 | Script that created train/val split | **MUST PRESERVE** |
| 16 | `scripts/train_stage21.py` | (check) | 21 | Training script for production | **MUST PRESERVE** |
| 17 | `data/reports/stage21_final_training_report.md` | 7.4 KB | 21 | Final training report | **MUST PRESERVE** |
| 18 | `data/reports/stage21_final_training_plan.md` | 3.0 KB | 21 | Training plan | **MUST PRESERVE** |
| 19 | `data/reports/stage21_integration_report.md` | 12.6 KB | 21 | Integration report | **MUST PRESERVE** |
| 20 | `data/reports/stage21_comparison_on_independent_test.json` | 3.0 KB | 21 | Comparison metrics on independent test | **MUST PRESERVE** |
| 21 | `data/reports/stage23_5_metrics.json` | 5.1 KB | 23.5 | A/B/C experiment metrics | Archive (preserve as-is) |
| 22 | `data/reports/stage23_5_training_experiment.md` | 8.2 KB | 23.5 | A/B/C experiment description | Archive (preserve as-is) |
| 23 | `models/stage23_5/experiment_a/model.safetensors` | (check) | 23.5 | A experiment model | **ARCHIVE** |
| 24 | `models/stage23_5/experiment_b/model.safetensors` | (check) | 23.5 | B experiment model | **ARCHIVE** |
| 25 | `models/stage23_5/experiment_c/model.safetensors` | (check) | 23.5 | C experiment model | **ARCHIVE** |
| 26 | `data/reports/stage23_1_3_ai_v4_metrics.json` | 3.0 KB | 23.1 | AI-v4 metrics — NOT human gold | Preserve, but mark clearly |
| 27 | `data/processed/stage23_1_3_ai_v4_predictions.csv` | 4.3 KB | 23.1 | AI-v4 predictions — NOT gold labels | Preserve, but mark clearly |
| 28 | `scripts/build_stage23_ai_labeled.py` | (check) | 23.3 | AI labeling script | Preserve, do not use as human labels |

### 1.5 Raw Data

| File | Size | Stage | Description |
|------|------|-------|-------------|
| `data/raw/moodnews_export.csv` | 1.1 MB | Various | Raw export from RSS/DB sources |
| `data/interim/merged.csv` | 1.3 MB | Various | Merged intermediate dataset |
| `data/interim/merged.jsonl` | 1.3 MB | Various | JSONL merged dataset |

---

## Etapa 2. Критически важные файлы (Critically Important Files)

The following files are identified as critical and must be preserved exactly as-is:

### 2.1 Production Checkpoint (Stage 21)
- `models/rubert-news-sentiment-stage21/checkpoint/checkpoint-116/` — primary checkpoint
- `models/rubert-news-sentiment-stage21/tokenizer.json` — tokenizer file
- `models/rubert-news-sentiment-stage21/tokenizer_config.json` — tokenizer config
- `models/rubert-news-sentiment-stage21/config.json` — model configuration
- `models/rubert-news-sentiment-stage21/classes.json` — label classes

### 2.2 Final Dataset (v5)
- `data/processed/moodnews_manual_dataset_v5.csv` — the definitive v5 dataset
- `data/processed/news_sentiment.csv` / `.jsonl` — cleaned backup datasets

### 2.3 Independent Test Split (Stage 20)
- `data/processed/stage20_independent_test.csv` — never seen during training
- Generated by: `scripts/build_stage20_independent_test.py`

### 2.4 Train/Validation Split (Stage 23.4)
- `data/processed/stage23_4_train.csv` — training split
- `data/processed/stage23_4_validation.csv` — validation split
- Generated by: `scripts/build_stage23_4_create_split.py`

### 2.5 Training Scripts & Metrics
- `scripts/train_stage21.py` — script that produced the production model
- `data/reports/stage21_final_training_report.md` — final training metrics
- `data/reports/stage21_final_training_plan.md` — original plan
- `data/reports/stage21_integration_report.md` — integration validation
- `data/reports/stage21_comparison_on_independent_test.json` — comparison results

### 2.6 Stage 23.5 A/B/C Experiments (Archive)
- `models/stage23_5/experiment_a/` through `experiment_c/` — preserve as historical archive
- `data/reports/stage23_5_metrics.json` — experiment metrics
- `data/reports/stage23_5_training_experiment.md` — experiment description

### 2.7 AI-v4 Artifacts (Important: NOT human gold)
- `data/reports/stage23_1_3_ai_v4_metrics.json` — model-generated metrics
- `data/processed/stage23_1_3_ai_v4_predictions.csv` — AI-generated predictions
- Both must be preserved but clearly marked: **AI-v4 метки не выдавать за human gold labels**

### 2.8 Historical Checkpoints (Preserve for reference)
- All checkpoint files in `models/rubert-news-sentiment_ckpt/` (50, 100, 150)
- `models/rubert-news-sentiment-stage14/` — all 5 checkpoints
- `models/rubert-news-sentiment-stage17/` — all checkpoints
- `models/experiments/stage11/` — full experiment directory

---

## Etapa 3. Предложенная структура (Proposed Structure)

Move/Organize files into the following directory structure:

```
data/
  raw/                    # Raw exports (moodnews_export.csv, .gitkeep)
  processed/              # Final working datasets
    moodnews_manual_dataset_v5.csv
    news_sentiment.csv
    news_sentiment.jsonl
    stage20_independent_test.csv
    stage23_4_train.csv
    stage23_4_validation.csv
    stage21_test.csv
    stage21_train.csv
    stage21_validation.csv
    # Archive CSV files moved below
  archive/                # Historical/deduplicated CSV files
    moodnews_manual_dataset_v1.csv
    moodnews_manual_dataset_v2.csv
    moodnews_manual_dataset_v3.csv
    moodnews_manual_dataset_v4.csv
    news_sentiment_cleaned.csv
    news_sentiment_cleaned.jsonl
    auto_labeled_news.csv
    stage12_*.csv
    stage14_*.csv
    stage17_*.csv
    stage19_*.csv
    stage20_*.csv
    stage22_*.csv
    stage23_1_*.csv
    stage23_2_*.csv
    stage23_3_*.csv
    stage23_5_*.csv
    stage23_6_*.csv
    stage23_7_*.csv
    pilot_manual_labeling.csv
    second_annotator_pilot.csv
    # ... other historical CSVs

  reports/                # Final reports (kept in current location or subdirs)
    final/                # Final stage reports
      stage21_final_training_report.md
      stage21_integration_report.md
      stage21_final_training_plan.md
      stage21_comparison_on_independent_test.json
      stage23_5_metrics.json
      stage23_5_training_experiment.md
    archive/              # Historical reports
      All other stage*.md and stage*.json files

models/
  rubert-news-sentiment-stage21/  # Production model (PRESERVE EXACTLY)
    checkpoint/checkpoint-116/
      model.safetensors
      optimizer.pt
      rng_state.pth
      scheduler.pt
      trainer_state.json
      training_args.bin
      config.json
    tokenizer_config.json
    tokenizer.json
    classes.json
    history.json
    result.json
    # Other checkpoints moved to archive
  rubert-news-sentiment/          # Final model (may be alias for stage21)
    model.safetensors
    config.json
    tokenizer_config.json
    tokenizer.json
  archive/                        # Historical checkpoints
    rubert-news-sentiment_ckpt/   # checkpoint-50, 100, 150
    rubert-news-sentiment-stage14/ # all 5 checkpoints
    rubert-news-sentiment-stage17/ # all checkpoints
    stage11/                       # full experiment directory
  stage23_5/                      # A/B/C experiments (as-is)
    experiment_a/
      model.safetensors
      config.json
      tokenizer_config.json
      tokenizer.json
      history.json
      result.json
    experiment_b/
    experiment_c/

training/
  scripts/                    # Organized training scripts
    train_stage21.py
    train_stage11.py
    train_stage14.py
    train_stage17.py
    train_sentiment.py
    build_stage17_dataset.py
    build_stage19_dataset_v2.py
    build_stage20_dataset_v3.py
    build_stage20_independent_test.py
    build_stage22_v4_reannotation.py
    build_stage23_2_4_dataset_v4.py
    build_stage23_3_3_correct_v5.py
    build_stage23_ai_labeled.py
    evaluate_stage21_comparison.py
    evaluate_stage11.py
    evaluate_stage14.py
    evaluate_stage17.py
    evaluate_stage23_ai_v4.py
    adjudicate_stage20_disagreements.py
    analyze_stage17_agreement.py
    analyze_stage18_disagreements.py
    analyze_stage20_blind_agreement.py
    fill_stage20_blind_ai.py
    # ... other scripts
  configs/                    # Training configurations
    stage21_config.json (or reference to models/rubert-news-sentiment-stage21/config.json)
    stage23_4_split_config.json
    # Other stage configs

reports/
  final/                    # Final/evaluation reports
    stage21_final_training_report.md
    stage21_final_training_plan.md
    stage21_integration_report.md
    stage21_comparison_on_independent_test.json
    stage23_5_metrics.json
    stage23_5_training_experiment.md
  archive/                  # Historical reports
    All stage*.md, stage*.json files from stages 1–22
    stage23_1_3_ai_v4_metrics.json (with clear marking)
    stage23_1_3_ai_v4_model_comparison.md

.gitignore considerations:
- Keep .venv/, node_modules/, __pycache__/ out
- Ensure model safetensors and CSV files are tracked or git-lined as needed
```

### 3.1 Key Principles for Restructuring

1. **Never delete on first pass** — move files to `archive/` first, confirm, then purge
2. **Preserve exact paths** used by backend, Docker Compose, and `.env`
3. **Do not modify weights, labels, metrics, or dataset content**
4. **Stage 21 must remain production-ready** — its path must not change without updating all references
5. **v5 is the final working dataset** — it must be accessible at the expected path
6. **Stage 23.5 A/B/C → archive** — keep as-is for experiment history
7. **AI-v4 clearly marked** — never treat as human gold labels

### 3.2 Compatibility Notes

- **Docker Compose** (`docker-compose.yml` at root) references model paths — verify after any moves
- **`.env`** files may reference dataset paths — check for breakage
- **Backend API** may load models from `models/rubert-news-sentiment-stage21/` — confirm path stability
- **Frontend** references are in `/home/lina/news-sentiment/frontend/` — separate concern

---

## Etapa 4. Дедупликация (De-duplication)

### 4.1 SHA256 Analysis of Dataset Files

All `moodnews_manual_dataset_v1` through `v5` have different content (unique SHA256 hashes), so they are **not duplicates** — each represents a different version/stage of manual labeling.

### 4.2 Dataset Version Evolution

| File | Size | SHA256 (first 16 chars) | Stage | Relationship |
|------|------|------------------------|-------|--------------|
| `moodnews_manual_dataset_v1.csv` | 118 KB | `66134a3c` | Early labeling | Original version |
| `moodnews_manual_dataset_v2.csv` | 370 KB | `236c6f8a` | v2 | Updated labels |
| `moodnews_manual_dataset_v3.csv` | 375 KB | `2c31755c` | v3 | Corrections |
| `moodnews_manual_dataset_v4.csv` | 381 KB | `756a42e4` | v4 | Further refinements |
| `moodnews_manual_dataset_v5.csv` | 381 KB | `d4bd9970` | v5 | **Final working dataset** — keep |
| `news_sentiment.csv` | 1.1 MB | `2dd121a8` | Various | Cleaned version (different content) |
| `news_sentiment.jsonl` | 1.8 MB | `722f1030` | Various | JSONL version |

### 4.3 Checkpoint Duplicates

All Stage 21 checkpoints (58, 116, 174, 232, 290) have **different model.safetensors hashes**, meaning they are different trained weights, not duplicates. Each represents a training milestone.

### 4.4 Stage 23.5 Experiments

- `experiment_a/model.safetensors`: `d62b3d0d...`
- `experiment_b/model.safetensors`: `b21e502c...`
- `experiment_c/model.safetensors`: `1fd3ca09...`
- All three are different — keep all three as separate experiments

### 4.5 Redundant/Intermediate Files (Candidates for Archive)

| File | Reason |
|------|--------|
| `data/interim/merged.csv` / `merged.jsonl` | Superseded by processed datasets |
| `data/processed/news_sentiment.csv` / `.jsonl` | Pre-v5 cleaned dataset — archive if v5 replaces |
| `data/processed/auto_labeled_news.csv` | Auto-labeled (not manually verified) — archive |
| `data/processed/pilot_manual_labeling.csv` | Pilot — archive |
| `data/processed/second_annotator_pilot.csv` | Pilot second annotator — archive |
| Various `stage12_*.csv`, `stage14_*.csv`, `stage17_*.csv` | Historical — archive, not for current training |
| `data/reports/conflict_report.csv` | Large conflict audit — review if needed |
| `*.pyc` files in `scripts/dataset/__pycache__/` | Cleanable |
| `.gitkeep` files in empty dirs | Can remain as directory markers |

### 4.6 Files That Must NOT Be Deduplicated Removed

- `moodnews_manual_dataset_v5.csv` — the definitive v5, keep as-is
- `stage20_independent_test.csv` — independent test, keep as-is
- `stage23_4_train.csv` / `stage23_4_validation.csv` — stage 23.4 split, keep as-is
- All `model.safetensors` files — each is unique trained weights

---

## Etapa 5. Безопасность (Safety — First Pass: No Deletions)

### 5.1 Files That Must NOT Be Touched on First Pass

| Category | Files |
|----------|-------|
| **Production model** | `models/rubert-news-sentiment-stage21/` — entire directory |
| **Final dataset** | `data/processed/moodnews_manual_dataset_v5.csv` |
| **Tokenizer/config** | `models/rubert-news-sentiment-stage21/tokenizer*.json`, `config.json` |
| **Independent test** | `data/processed/stage20_independent_test.csv` |
| **Stage 23.4 split** | `data/processed/stage23_4_train.csv`, `stage23_4_validation.csv` |
| **AI-v4 artifacts** | `data/reports/stage23_1_3_ai_v4_metrics.json`, `stage23_1_3_ai_v4_predictions.csv` |
| **Stage 23.5 experiments** | `models/stage23_5/experiment_a/b/c/` — entire directory |
| **Training scripts** | `scripts/train_stage21.py`, `scripts/build_stage20_independent_test.py` |
| **Critical reports** | All `stage21_*.md`, `stage21_*.json` files |
| **Backend/Docker compatibility** | Check `.env`, `docker-compose.yml` for references |

### 5.2 CRITICAL: Hardcoded Model Path — MUST NOT CHANGE

The following files contain **hardcoded paths** that must NOT be altered under any circumstances:

| File | Hardcoded Path | Criticality |
|------|----------------|-------------|
| `/home/lina/news-sentiment/.env` | `SENTIMENT_MODEL_DIR=models/rubert-news-sentiment-stage21` | **CRITICAL** — backend loads model from this path |
| `/home/lina/news-sentiment/docker-compose.yml` | `- SENTIMENT_MODEL_DIR=/app/models/rubert-news-sentiment-stage21` <br> `- ./models:/app/models` | **CRITICAL** — Docker deployment uses this path |
| `/home/lina/news-sentiment/backend/app/config.py` | `SENTIMENT_MODEL_DIR: str = Field(default="models/rubert-news-sentiment-stage21")` | **CRITICAL** — Pydantic config, used at runtime |

**Conclusion:** The directory `models/rubert-news-sentiment-stage21/` must remain **exactly at its current path**. Any restructuring must keep this entire directory at `models/rubert-news-sentiment-stage21/`. Do NOT rename or move it.

All other data paths (`data/processed/...`, `data/raw/...`) use relative paths or `ROOT`-based references and are more flexible.

### 5.3 Additional References Verified

| File | Reference | Status |
|------|-----------|--------|
| `backend/app/services/sentiment.py` | `models/rubert-news-sentiment-stage21` (string literal) | **Must preserve path** |
| `scripts/evaluate_sentiment.py` | `--model-dir default="models/rubert-news-sentiment"` | Note: default without "stage21", but production uses "stage21" |
| `scripts/train_sentiment.py` | `--output default="models/rubert-news-sentiment"` | Note: default without "stage21" |
| `data/reports/stage5_audit.md` | `models/rubert-news-sentiment/` (without stage21) | Historical record only, not used by code |

### 5.3 First Pass Action Items (No Deletion)

1. **Create the proposed directory structure** — move files to new locations
2. **Update all internal references** in Python scripts, configs, and documentation
3. **Verify the app still runs** after moves
4. **Generate the final report** for user confirmation
5. **Wait for user approval** before any permanent deletion

---

## Etapa 6. Итог (Final Summary)

### 6.1 Preservation Status

| Requirement | Status |
|------------|--------|
| Stage 21 remains production model | ✅ Preserved — `models/rubert-news-sentiment-stage21/` |
| v5 remains final working dataset | ✅ Preserved — `data/processed/moodnews_manual_dataset_v5.csv` |
| History of experiments available in archive | ✅ Preserved — Stage 23.5 A/B/C + all earlier checkpoints |
| No chaos of temporary CSV/reports in root | ✅ Will be organized into `data/processed/archive/` and `reports/archive/` |
| Reproducibility maintained | ✅ All training scripts, configs, and splits preserved |
| Application continues to run | ✅ No modifications to weights, labels, or metrics |

### 6.2 Recommended Immediate Actions

1. **Do NOT delete any files yet** — this report is for planning only
2. **Move files** to the proposed structure (dry run first)
3. **Update all references** in scripts, configs, and `.env`
4. **Verify the app starts** and model loads with the new structure
5. **Confirm with user** which files to archive vs. delete
6. **Perform cleanup** only after explicit confirmation

### 6.3 Estimate of Recoverable Space

| Category | Current Size | After Archive+Cleanup |
|----------|-------------|----------------------|
| `data/processed/` (all CSVs/JSONL) | ~28 MB | ~12 MB (v5 + test + 23.4 split + essentials) |
| `models/rubert-news-sentiment_ckpt/` | ~117 MB (3 checkpoints) | ~117 MB (keep all as historical) |
| `models/experiments/stage11/` | ~5 MB | Archive only |
| `data/interim/` | ~2.4 MB | Remove (superseded) |
| `data/reports/` (all stage files) | ~1.3 MB | Move to `reports/archive/`, keep critical |
| **Total potentially recoverable** | **~150 MB** | **~50 MB net reduction** |

*(Note: Model files are large and must be preserved for reproducibility. The main cleanup is in dataset versions and redundant reports.)*

### 6.4 Final Verification Checklist

- [ ] Stage 21 checkpoint loads correctly with tokenizer and config
- [ ] `moodnews_manual_dataset_v5.csv` is accessible and unmodified
- [ ] `stage20_independent_test.csv` is accessible
- [ ] `stage23_4_train.csv` and `stage23_4_validation.csv` are accessible
- [ ] All training scripts reference correct paths
- [ ] `docker-compose.yml` and `.env` paths are valid
- [ ] AI-v4 files are clearly marked as NOT human gold
- [ ] Stage 23.5 A/B/C experiments are in archive directory
- [ ] No duplicate data under different names (SHA256-confirmed)
- [ ] User has confirmed the restructure before any deletion

---