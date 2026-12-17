from __future__ import annotations
import json
from pathlib import Path
from typing import Any
import pandas as pd
import numpy as np

from app.core.config import PROJECT_ROOT
from ..data_service import DataService

def _find_csv(*names: str) -> Path | None:
    for name in names:
        for p in PROJECT_ROOT.rglob(name):
            if not any(skip in p.parts for skip in {".git", ".pytest_cache", "__pycache__", "node_modules", ".venv", "venv"}):
                return p
    return None

def _csv_payload(path: Path | str | None, max_rows: int = 50) -> dict[str, Any]:
    if not path:
        return {"available": False, "items": []}
    p = Path(path)
    if not p.exists():
        return {"available": False, "items": []}
    try:
        df = pd.read_csv(p, low_memory=False)
        sub = df.head(max_rows)
        return {
            "available": True,
            "path": str(p.relative_to(PROJECT_ROOT)).replace("\\", "/"),
            "total_rows": int(len(df)),
            "columns": list(df.columns),
            "items": sub.where(pd.notna(sub), None).to_dict(orient="records"),
        }
    except Exception as exc:
        return {"available": False, "path": str(p), "error": str(exc), "items": []}

def search_records(query: str, domain: str | None = None, limit: int = 10) -> list[dict[str, Any]]:
    ds = DataService()
    domains = [domain] if domain in {"yield", "tlb", "sdm", "multi_trait"} else ["yield", "tlb", "sdm", "multi_trait"]
    hits: list[dict[str, Any]] = []
    q = (query or "").strip().casefold()
    if not q:
        return hits

    for d in domains:
        try:
            df, path = ds.load(d)
            if df is None or df.empty:
                continue
            cols = [c for c in df.columns if not c.startswith("Unnamed")]
            sub = ds.search(df, q, cols)
            if not sub.empty:
                for idx, row in sub.head(limit).iterrows():
                    hits.append({
                        "domain": d,
                        "path": str(path.relative_to(PROJECT_ROOT)).replace("\\", "/") if path else d,
                        "row": int(idx) + 2,
                        "record": {k: (None if pd.isna(v) else v) for k, v in row.items()},
                    })
                    if len(hits) >= limit:
                        return hits
        except Exception:
            continue
    return hits

def genotype_profile(genotype: str) -> dict[str, Any]:
    import re
    ds = DataService()
    g = (genotype or "").strip()
    if not g:
        return {"genotype": "", "match_count": 0, "domains": {}}

    detail = ds.genotype_detail(g)
    domains_summary: dict[str, Any] = {}
    total_records = 0
    for dom, dinfo in detail.get("domains", {}).items():
        rows = dinfo.get("rows", [])
        total_records += len(rows)
        dataset_path = str(Path(dinfo.get("dataset", "")).relative_to(PROJECT_ROOT)).replace("\\", "/") if dinfo.get("dataset") else dom
        domains_summary[dom] = {
            "dataset": dataset_path,
            "matched_rows": len(rows),
            "sample_records": rows[:4],
        }

    # If exact match returned 0, try normalized token matching (e.g. 'KMH-22-5' matches 'KMH 22-5')
    if total_records == 0:
        norm_g = re.sub(r"[^a-zA-Z0-9]", "", g).casefold()
        if norm_g:
            for dom in ["yield", "tlb", "sdm", "multi_trait"]:
                try:
                    df, path = ds.load(dom)
                    if df is None or df.empty:
                        continue
                    geno_cols = [c for c in ["canonical_genotype_candidate", "canonical_genotype", "genotype", "entity_name", "raw_genotype_names"] if c in df.columns]
                    matched_df = pd.DataFrame()
                    for col in geno_cols:
                        m = df[col].astype(str).apply(lambda x: re.sub(r"[^a-zA-Z0-9]", "", str(x)).casefold() == norm_g)
                        if m.any():
                            matched_df = df.loc[m]
                            break
                    if not matched_df.empty:
                        rows = ds.page(matched_df.reset_index(drop=True), 100, 0)["items"]
                        total_records += len(rows)
                        dataset_path = str(path.relative_to(PROJECT_ROOT)).replace("\\", "/") if path else dom
                        domains_summary[dom] = {
                            "dataset": dataset_path,
                            "matched_rows": len(rows),
                            "sample_records": rows[:4],
                        }
                except Exception:
                    continue

    return {
        "genotype": g,
        "match_count": total_records,
        "domains": domains_summary,
    }

def domain_summary(domain: str) -> dict[str, Any]:
    ds = DataService()
    d = (domain or "yield").strip().lower()
    p = ds.locate(d)
    if not p:
        return {"domain": d, "available": False, "message": f"Dataset for domain '{d}' not found."}

    try:
        df, path = ds.load(d)
        if df is None:
            return {"domain": d, "available": False, "message": f"Failed to load dataset for domain '{d}'."}

        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        stats: list[dict[str, Any]] = []
        for col in numeric_cols[:12]:
            s = df[col].dropna()
            if not s.empty:
                stats.append({
                    "feature": col,
                    "mean": round(float(s.mean()), 3),
                    "min": round(float(s.min()), 3),
                    "max": round(float(s.max()), 3),
                    "std": round(float(s.std()), 3) if len(s) > 1 else 0.0,
                })

        return {
            "domain": d,
            "available": True,
            "path": str(path.relative_to(PROJECT_ROOT)).replace("\\", "/") if path else str(p),
            "rows": int(len(df)),
            "columns": list(df.columns),
            "numeric_summary": stats,
        }
    except Exception as exc:
        return {"domain": d, "available": False, "error": str(exc)}

def project_file_search(query: str, limit: int = 20) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    q = (query or "").strip().casefold()
    if not q:
        return items

    for p in PROJECT_ROOT.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(PROJECT_ROOT)
        parts = set(rel.parts)
        if parts & {".git", ".pytest_cache", "__pycache__", "node_modules", ".venv", "venv", ".idea"}:
            continue
        if q in p.name.casefold() or q in str(rel).casefold():
            try:
                items.append({
                    "path": str(rel).replace("\\", "/"),
                    "size_bytes": p.stat().st_size,
                })
                if len(items) >= limit:
                    break
            except OSError:
                continue
    return items
