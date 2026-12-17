from __future__ import annotations
import joblib
import pandas as pd
import numpy as np
from pathlib import Path
from app.core.config import PROJECT_ROOT
from ..model_service import ModelService

def available_models(include_metadata: bool = False) -> list[dict]:
    # Delegate to ModelService.info() in Phase 19
    ms = ModelService()
    models = ms.info()
    if include_metadata:
        for m in models:
            if m.get("path"):
                path = PROJECT_ROOT / m["path"]
                try:
                    obj = joblib.load(path)
                    m["estimator_type"] = type(obj).__name__
                    m["n_features_in"] = getattr(obj, "n_features_in_", None)
                except Exception:
                    pass
    return models

def get_model_metrics(domain: str, kind: str = "regression") -> dict:
    from .data_tools import _csv_payload
    names = {
        ("yield", "regression"): ["YIELD_MODEL_COMPARISON.csv", "TUNING_RESULTS.csv", "ADVANCED_YIELD_MODEL_COMPARISON.csv"],
        ("tlb", "regression"): ["TLB_REGRESSION_MODEL_COMPARISON.csv", "DISEASE_TUNING_RESULTS.csv"],
        ("tlb", "classification"): ["TLB_CLASSIFICATION_MODEL_COMPARISON.csv", "DISEASE_CLASSIFICATION_TUNING_RESULTS.csv"],
        ("sdm", "regression"): ["SDM_REGRESSION_MODEL_COMPARISON.csv", "DISEASE_TUNING_RESULTS.csv"],
        ("sdm", "classification"): ["SDM_CLASSIFICATION_MODEL_COMPARISON.csv", "DISEASE_CLASSIFICATION_TUNING_RESULTS.csv"],
    }.get((domain, kind), [])
    
    found_path = None
    for name in names:
        for p in PROJECT_ROOT.rglob(name):
            if not any(skip in p.parts for skip in {".git", ".pytest_cache", "__pycache__", "node_modules", ".venv", "venv"}):
                found_path = p
                break
        if found_path:
            break
            
    local = _csv_payload(found_path)
    local.update({"domain": domain, "kind": kind, "source": "local_artifact"})
    return local

def get_explainability(key: str) -> dict:
    from .data_tools import _csv_payload
    name_map = {
        "yield": ["YIELD_PERMUTATION_IMPORTANCE.csv", "YIELD_REGRESSION_PERMUTATION_IMPORTANCE.csv"],
        "tlb_regression": ["TLB_PERMUTATION_IMPORTANCE.csv", "TLB_REGRESSION_PERMUTATION_IMPORTANCE.csv"],
        "tlb_classifier": ["TLB_CLASSIFIER_PERMUTATION_IMPORTANCE.csv", "TLB_CLASSIFICATION_PERMUTATION_IMPORTANCE.csv"],
        "sdm_regression": ["SDM_PERMUTATION_IMPORTANCE.csv", "SDM_REGRESSION_PERMUTATION_IMPORTANCE.csv"],
        "sdm_classifier": ["SDM_CLASSIFIER_PERMUTATION_IMPORTANCE.csv", "SDM_CLASSIFICATION_PERMUTATION_IMPORTANCE.csv"],
    }.get(key, [])
    
    found_path = None
    for name in name_map:
        for p in PROJECT_ROOT.rglob(name):
            if not any(skip in p.parts for skip in {".git", ".pytest_cache", "__pycache__", "node_modules", ".venv", "venv"}):
                found_path = p
                break
        if found_path:
            break
            
    local = _csv_payload(found_path)
    local.update({"model_key": key, "source": "local_artifact"})
    return local
