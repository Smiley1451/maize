from __future__ import annotations
import json, os
from pathlib import Path
from app.core.config import PROJECT_ROOT

class ProjectIndexer:
    @staticmethod
    def get_index_dir() -> Path:
        # Integrated index location
        d = PROJECT_ROOT / "19_FASTAPI_BACKEND" / "index"
        d.mkdir(parents=True, exist_ok=True)
        return d

    @staticmethod
    def load_chunks() -> list[dict]:
        index_dir = ProjectIndexer.get_index_dir()
        candidates = [
            index_dir / "chunks.jsonl",
            index_dir / "chunks.json",
            PROJECT_ROOT / "MAIZE_PHASE21_AI_RESEARCH_ASSISTANT_DROP_IN_V2" / "index" / "chunks.jsonl",
            PROJECT_ROOT / "MAIZE_PHASE21_AI_RESEARCH_ASSISTANT_DROP_IN_V2" / "index" / "chunks.json",
        ]
        for p in candidates:
            if not p.exists():
                continue
            try:
                if p.suffix == ".jsonl":
                    out: list[dict] = []
                    with p.open("r", encoding="utf-8") as f:
                        for line in f:
                            line = line.strip()
                            if line:
                                out.append(json.loads(line))
                    if out:
                        return out
                else:
                    data = json.loads(p.read_text(encoding="utf-8"))
                    if isinstance(data, list) and data:
                        return data
            except Exception:
                continue
        return []
