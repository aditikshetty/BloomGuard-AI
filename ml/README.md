# BloomGuard AI — Machine Learning Workspace

This directory houses offline dataset metadata, exploratory notebooks, model training/calibration scripts, evaluation reports, and versioned artifacts consumed by `backend/app/ml/`.

## Structure
- `datasets/`: Local blossom image datasets (git-ignored for raw media; place class-labeled folders here).
- `notebooks/`: Prototyping notebooks for feature engineering and model transfer learning.
- `training/`: Training and calibration scripts (`train_classifier.py`) outputting JSON weights or model artifacts.
- `evaluation/`: Model validation scripts (`evaluate_model.py`) computing confusion metrics across synthetic or field samples.
- `model_registry/`: Versioned model artifacts (`blossom_model_v1.json`) loaded by `ModelRegistryLoader`.
