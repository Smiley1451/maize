from __future__ import annotations
import json
import re
from typing import Any

from app.core.logging_setup import logger
from .retrieval import Retriever
from .data_tools import search_records, genotype_profile, domain_summary, project_file_search
from .model_tools import available_models, get_model_metrics, get_explainability
from .llm.provider import ProviderFactory, BaseProvider, LLMError
from .llm.prompts import build_prompt

class ResearchAssistant:
    def __init__(self, retriever: Retriever | None = None, llm: BaseProvider | None = None):
        self.retriever = retriever if retriever is not None else Retriever()
        self.llm = llm if llm is not None else ProviderFactory.get()

    def refresh(self) -> dict[str, Any]:
        """Refreshes the local vector/TF-IDF retrieval index."""
        self.retriever.refresh()
        return {"status": "ok", "index_size": len(self.retriever.chunks)}

    def route_tools(self, question: str) -> list[dict[str, Any]]:
        """
        Deterministically selects and executes verified data/model tools
        relevant to the user's question.
        """
        tool_results: list[dict[str, Any]] = []
        q = question.casefold()

        # 1. Models and Registry
        if any(w in q for w in ["model", "predict", "classifier", "estimator", "registry"]):
            tool_results.append({
                "tool": "available_models",
                "result": available_models(include_metadata=False),
            })

        # 2. Evaluation Metrics
        if any(w in q for w in ["metric", "rmse", "mae", "r2", "r²", "accuracy", "f1", "comparison", "benchmark"]):
            metrics: dict[str, Any] = {}
            for dom in ["yield", "tlb", "sdm"]:
                for kind in ["regression", "classification"]:
                    if dom == "yield" and kind == "classification":
                        continue
                    m = get_model_metrics(dom, kind)
                    if m.get("available") and m.get("items"):
                        metrics[f"{dom}_{kind}"] = m["items"][:5]
            if metrics:
                tool_results.append({"tool": "model_metrics", "result": metrics})

        # 3. Model Explainability & Feature Importance
        if any(w in q for w in ["explain", "feature_importance", "importance", "shap", "permutation"]):
            keys = []
            if "tlb" in q:
                keys.extend(["tlb_regression", "tlb_classifier"])
            if "sdm" in q:
                keys.extend(["sdm_regression", "sdm_classifier"])
            if "yield" in q or not keys:
                keys.append("yield")
            exp_data = {}
            for k in keys:
                res = get_explainability(k)
                if res.get("available") and res.get("items"):
                    exp_data[k] = res["items"][:8]
            if exp_data:
                tool_results.append({"tool": "model_explainability", "result": exp_data})

        # 4. Domain Summaries
        for dom in ["yield", "tlb", "sdm", "multi_trait"]:
            if dom in q or (dom == "multi_trait" and ("multi-trait" in q or "breeding" in q)):
                summary = domain_summary(dom)
                if summary.get("available"):
                    tool_results.append({"tool": f"domain_summary_{dom}", "result": summary})

        # 5. Genotype Profiling
        # Regex matches patterns like MAH-22-17, KMH-22-5, BS 652, G123, BAUMH 21-4
        geno_matches = re.findall(r"\b[A-Za-z]{2,5}[ -]?\d{1,4}(?:[- ][A-Za-z0-9]+)*\b", question)
        # Filter out common false-positive words
        ignore_words = {"phase", "step", "table", "python", "model", "yield", "stage", "task"}
        candidates = [g for g in geno_matches if g.lower() not in ignore_words]
        if candidates or "genotype" in q or "inbred" in q or "hybrid" in q:
            target_geno = candidates[-1] if candidates else None
            if target_geno:
                profile = genotype_profile(target_geno)
                if profile.get("match_count", 0) > 0:
                    tool_results.append({"tool": f"genotype_profile_{target_geno}", "result": profile})

        # 6. Project Files / Scripts
        if any(w in q for w in ["script", "pipeline", "phase", "file", "log", "powershell"]):
            files = project_file_search(q.split()[-1] if len(q.split()) > 1 else q, limit=10)
            if files:
                tool_results.append({"tool": "project_file_search", "result": files})

        return tool_results

    def answer_local(
        self,
        question: str,
        tool_results: list[dict[str, Any]],
        evidence: list[dict[str, Any]],
    ) -> str:
        """
        Generates a deterministic, beautifully formatted Markdown response
        when the external LLM provider is offline, rate-limited, or unconfigured.
        """
        sections: list[str] = []

        # 1. Direct answer summary
        sections.append("## Project Research Assistant Response\n")
        sections.append(f"**Query:** {question.strip()}\n")

        # 2. Tool Results Presentation
        has_tools = False
        for t in tool_results:
            tool_name = t.get("tool", "")
            res = t.get("result")

            if tool_name == "available_models" and isinstance(res, list):
                has_tools = True
                sections.append("### Available Machine Learning Models\n")
                sections.append(f"Found **{len(res)}** registered model artifacts in the pipeline:\n")
                sections.append("| Model Key | Package Type | Features | Status | Artifact Path |")
                sections.append("| :--- | :--- | :--- | :--- | :--- |")
                for m in res:
                    m_key = m.get("model_key", "-")
                    pkg = m.get("package_type", "-") or "Pipeline"
                    fc = m.get("feature_count", len(m.get("features", [])))
                    avail = "Ready" if m.get("available") else "Unavailable"
                    p = m.get("path") or "-"
                    sections.append(f"| **{m_key}** | {pkg} | {fc} | {avail} | `{p}` |")
                sections.append("")

            elif tool_name.startswith("domain_summary_") and isinstance(res, dict):
                has_tools = True
                dom = res.get("domain", "").upper()
                rows = res.get("rows", 0)
                path = res.get("path", "")
                sections.append(f"### {dom} Dataset Summary\n")
                sections.append(f"- **Total Observations:** {rows:,} rows")
                sections.append(f"- **Primary Path:** `{path}`")
                sections.append(f"- **Total Columns:** {len(res.get('columns', []))}")

                numeric = res.get("numeric_summary", [])
                if numeric:
                    sections.append("\n**Key Feature Statistics:**\n")
                    sections.append("| Feature | Mean | Min | Max | Std Dev |")
                    sections.append("| :--- | :--- | :--- | :--- | :--- |")
                    for row in numeric[:8]:
                        sections.append(f"| `{row.get('feature')}` | {row.get('mean')} | {row.get('min')} | {row.get('max')} | {row.get('std')} |")
                sections.append("")

            elif tool_name.startswith("genotype_profile_") and isinstance(res, dict):
                has_tools = True
                g = res.get("genotype", "")
                cnt = res.get("match_count", 0)
                sections.append(f"### Genotype Profile: **{g}**\n")
                sections.append(f"Total verified observations found: **{cnt}** across research datasets.\n")
                domains = res.get("domains", {})
                if domains:
                    sections.append("| Domain | Matched Rows | Dataset Reference |")
                    sections.append("| :--- | :--- | :--- |")
                    for dom, dinfo in domains.items():
                        sections.append(f"| **{dom.upper()}** | {dinfo.get('matched_rows', 0)} | `{dinfo.get('dataset', '')}` |")
                sections.append("")

            elif tool_name == "model_metrics" and isinstance(res, dict):
                has_tools = True
                sections.append("### Model Evaluation Metrics\n")
                for key, items in res.items():
                    sections.append(f"**Task: {key.upper()}**\n")
                    if isinstance(items, list) and items:
                        first = items[0]
                        headers = [k for k in first.keys() if k not in {"Unnamed: 0", "index"}][:5]
                        sections.append("| " + " | ".join(h.replace("_", " ").title() for h in headers) + " |")
                        sections.append("| " + " | ".join(":---" for _ in headers) + " |")
                        for item in items[:4]:
                            sections.append("| " + " | ".join(str(item.get(h, "-")) for h in headers) + " |")
                        sections.append("")

            elif tool_name == "project_file_search" and isinstance(res, list):
                has_tools = True
                sections.append("### Relevant Repository Files\n")
                for f in res[:8]:
                    sections.append(f"- `{f.get('path')}` ({f.get('size_bytes', 0):,} bytes)")
                sections.append("")

        # 3. Retrieved Grounded Evidence
        if evidence:
            sections.append("### Grounded Evidence from Project Documents\n")
            for i, e in enumerate(evidence[:5], start=1):
                loc = Retriever.source_label(e)
                text = (e.get("text") or "").strip().replace("\n", " ")
                if len(text) > 300:
                    text = text[:300] + "..."
                sections.append(f"- **[S{i}]** `{loc}`: *\"{text}\"*")
            sections.append("")

        if not has_tools and not evidence:
            sections.append(
                "No direct grounded project documents or verified records were found for this query in the local index.\n\n"
                "**Recommendations:**\n"
                "- Verify specific identifiers (e.g. genotype names like `MAH-22-17` or `KMH-22-5`).\n"
                "- Run an index refresh via `/api/v1/assistant/refresh-index` if new documents were added."
            )

        return "\n".join(sections)

    def ask(self, question: str, history: list[dict] | None = None) -> dict[str, Any]:
        """
        Main entry point for answering research questions.
        Coordinates retrieval, tool execution, LLM synthesis via Groq/OpenAI,
        and fallback to local structured Markdown synthesis.
        """
        q = (question or "").strip()
        if not q:
            return {
                "answer": "Question cannot be empty. Please ask a valid research question.",
                "sources": [],
                "source_details": [],
                "tools_used": [],
                "provider": "validation_error",
                "model": "none",
                "status": "error",
            }

        # 1. Execute retrieval
        evidence = self.retriever.search(q, top_k=8)

        # 2. Execute relevant tools
        tool_results = self.route_tools(q)
        tools_used = [t.get("tool", "unknown") for t in tool_results]

        # 3. Extract sources
        sources: list[str] = [Retriever.source_label(e) for e in evidence]
        source_details: list[dict[str, Any]] = [Retriever.source_dict(e) for e in evidence]

        # Also add tool-derived dataset paths to sources if not already present
        seen_sources = set(sources)
        for t in tool_results:
            res = t.get("result")
            if isinstance(res, dict) and "path" in res and res["path"]:
                p = str(res["path"]).replace("\\", "/")
                if p not in seen_sources:
                    seen_sources.add(p)
                    sources.append(p)
                    source_details.append({"path": p, "page": None, "row": None, "source_type": "tool", "score": 1.0, "rank": len(sources), "label": p})

        # 4. Synthesize answer with LLM or fallback
        if self.llm and self.llm.available():
            messages = build_prompt(q, evidence, tool_results, history=history)
            try:
                answer = self.llm.chat(messages)
                provider_name = getattr(self.llm, "__class__", {}).__name__
                model_name = getattr(self.llm, "model", "groq")
                return {
                    "answer": answer,
                    "sources": sources,
                    "source_details": source_details,
                    "tools_used": tools_used,
                    "provider": provider_name,
                    "model": model_name,
                    "status": "ok",
                }
            except Exception as exc:
                logger.warning("LLM synthesis failed: %s; falling back to local synthesis.", exc)
                local_answer = self.answer_local(q, tool_results, evidence)
                return {
                    "answer": local_answer,
                    "sources": sources,
                    "source_details": source_details,
                    "tools_used": tools_used,
                    "provider": "local_fallback",
                    "model": "local",
                    "status": "ok",
                    "note": f"Synthesized locally because LLM was unavailable: {exc}",
                }

        # 5. Fallback when LLM provider is not configured
        local_answer = self.answer_local(q, tool_results, evidence)
        return {
            "answer": local_answer,
            "sources": sources,
            "source_details": source_details,
            "tools_used": tools_used,
            "provider": "local",
            "model": "local",
            "status": "ok",
        }

    def get_status(self) -> dict[str, Any]:
        """Returns assistant readiness status compatible with both frontend and API contracts."""
        is_llm_ready = bool(self.llm and self.llm.available())
        provider_name = getattr(self.llm, "__class__", {}).__name__ if self.llm else "none"
        model_name = getattr(self.llm, "model", "none") if self.llm else "none"
        chunk_count = len(self.retriever.chunks)

        return {
            "status": "online" if is_llm_ready else "local_mode",
            "llm_available": is_llm_ready,
            "llm_configured": is_llm_ready,
            "index_size": chunk_count,
            "indexed_chunks": chunk_count,
            "project_grounding": "enabled",
            "provider": provider_name,
            "model": model_name,
        }
