# Stage 7 — Dataset validation, training and evaluation

Stage 7 consumes Stage 6 CSV exports and produces a canonical 131-feature dataset,
signer-independent model evaluation, trained model artifacts and reports.

## 1. Environment

Run commands from the repository root. Use the same Python environment in which
MediaPipe 0.10.21 and OpenCV were installed for the earlier extraction stages.

```powershell
python -m pip install -r ml/requirements.txt
```

## 2. Prepare one language dataset

The input folder must contain Stage 6 CSV exports for exactly one language.
Do not place an ISL CSV under the ASL directory or combine languages.

Example for the ISL pilot:

```powershell
New-Item -ItemType Directory -Force data\interim\isl\all_csv
Copy-Item data\interim\isl\external_pilot.csv data\interim\isl\all_csv\
python ml/scripts/prepare_stage6_csv.py --language isl --input data/interim/isl/all_csv --output data/processed/isl/dataset.csv
```

For ASL, use `data/interim/asl/all_csv`, `--language asl`, and
`data/processed/asl/dataset.csv`. Only run this after ASL Stage 6 exports exist.

The preparation script validates metadata, the 131-feature vector, language
consistency, sample IDs and duplicate IDs across input files. It writes the
output atomically after all source files pass validation.

## 3. Audit the canonical dataset

```powershell
python ml/scripts/audit_dataset.py --input data/processed/isl/dataset.csv --report reports/isl/dataset_audit.json
```

Review the class counts, signer counts, session counts and duplicate-feature
warning before training. An audit report is descriptive; it does not certify
that an external image collection contains independent human signers.

## 4. Train and evaluate

```powershell
python ml/scripts/train_models.py --language isl --input data/processed/isl/dataset.csv
```

Optional model selection:

```powershell
python ml/scripts/train_models.py --language isl --input data/processed/isl/dataset.csv --models logistic_regression svm
```

The script compares models on validation signers and evaluates the selected
model once on held-out test signers. A signer ID must never appear in more than
one partition. The split uses stratified group folds to improve class coverage.

**Important data limitation:** the external-image extractor uses source-folder
pseudo-signer IDs because the original dataset usually does not provide real
participant identities. If the dataset has only one pseudo-signer per class,
the training script intentionally stops. Do not invent signer IDs or report
such an evaluation as signer-independent. Collect labelled samples from at
least three real participants per class for the three-way evaluation.

## 5. Predict a sample

After a successful training run:

```powershell
python ml/scripts/predict_sample.py --language isl --input data/processed/isl/dataset.csv --row 0
```

The printed probability is the model's predicted class probability and is not
necessarily calibrated.

## 6. Run Stage 7 tests

```powershell
python -m pytest ml/tests/test_stage7_dataset.py ml/tests/test_stage7_dataset_loader.py ml/tests/test_stage7_splits.py -v
```

Run the full ML test suite with:

```powershell
python -m pytest ml/tests -v
```

## Outputs

- `data/processed/{language}/dataset.csv` — canonical metadata + 131 features
- `artifacts/{language}/static/model.joblib` — selected classifier
- `artifacts/{language}/static/model_metadata.json` — feature schema and evaluation metadata
- `reports/{language}/dataset_audit.json` — dataset quality summary
- `reports/{language}/model_comparison.json` — validation model comparison
- `reports/{language}/test_metrics.json` — held-out test metrics
- `reports/{language}/*_confusion_matrix.png` and classification report CSV
