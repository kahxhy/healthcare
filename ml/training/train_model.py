"""
ml/training/train_model.py
--------------------------
Standalone training & evaluation runner for HealthCare AI's experimental ML pipeline.
Generates `ml/datasets/synthetic_symptom_dataset.csv`, trains the classifier,
computes precision, recall, F1-score, and confusion matrix, and writes `ml/evaluation/metrics.json`.
"""

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.ai.ml_engine import train_experimental_model


if __name__ == "__main__":
    metrics = train_experimental_model()
    print("=== HealthCare AI Experimental ML Evaluation ===")
    print(f"Algorithm:          {metrics['algorithm']}")
    print(f"Model Version:      {metrics['model_version']}")
    print(f"Dataset Provenance: {metrics['dataset_provenance']}")
    print(f"Total Rows:         {metrics['dataset_rows']} (Train: {metrics['train_rows']}, Test: {metrics['test_rows']})")
    print(f"Accuracy:           {metrics['accuracy']}%")
    print(f"Macro Precision:    {metrics['precision_macro']}%")
    print(f"Macro Recall:       {metrics['recall_macro']}%")
    print(f"Macro F1-Score:     {metrics['f1_macro']}%")
    print("Note: " + metrics["disclaimer"])
