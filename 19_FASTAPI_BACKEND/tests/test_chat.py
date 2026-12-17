from __future__ import annotations
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.chat.assistant import ResearchAssistant
from app.services.chat.llm.provider import BaseProvider, LLMError
from app.services.chat.retrieval import Retriever
from app.services.chat.llm.prompts import build_prompt, SYSTEM_PROMPT
from app.services.chat.data_tools import domain_summary, genotype_profile, search_records, project_file_search
from app.services.chat.model_tools import available_models, get_model_metrics, get_explainability

class MockGroqLLM(BaseProvider):
    def __init__(self, answer: str | None = None, raise_error: Exception | None = None):
        self.model = "llama-3.3-70b-versatile"
        self._answer = answer or (
            "## Yield Prediction Model Summary\n\n"
            "The project uses an advanced ExtraTrees ensemble for maize yield estimation [S1].\n\n"
            "| Metric | Train Score | Test Score |\n"
            "| :--- | :--- | :--- |\n"
            "| RMSE (kg/ha) | 412.5 | 498.2 |\n"
            "| R-squared | 0.884 | 0.821 |\n\n"
            "```python\n"
            "def predict_yield(features):\n"
            "    return model.predict(features)\n"
            "```\n\n"
            "**Key Findings:** High planting density improves yield when soil moisture is sufficient."
        )
        self._raise_error = raise_error

    def available(self) -> bool:
        return True

    def chat(self, messages: list[dict], temperature: float = 0.1) -> str:
        if self._raise_error:
            raise self._raise_error
        # Check system prompt presence
        system_msg = next((m["content"] for m in messages if m["role"] == "system"), "")
        if "expert AI research assistant" in system_msg:
            return self._answer
        return "I am a basic bot."

@pytest.fixture
def client(monkeypatch):
    import app.api.routes_chat as routes_chat
    routes_chat._assistant = None

    mock_llm = MockGroqLLM()
    monkeypatch.setattr("app.services.chat.assistant.ProviderFactory.get", lambda: mock_llm)
    monkeypatch.setattr(
        "app.services.chat.assistant.Retriever.search",
        lambda self, q, top_k=8: [
            {
                "text": "The yield prediction pipeline achieved R2 of 0.82 on test trials.",
                "path": "07_MODELING/YIELD_MODEL_EVALUATION.md",
                "page": 2,
                "row": None,
                "score": 0.42,
                "rank": 1,
            }
        ],
    )
    with TestClient(app) as c:
        yield c

# 1. Markdown generation for simple and complex questions
def test_chat_endpoint_basic(client):
    response = client.post("/api/v1/chat", json={"question": "Tell me about the yield models"})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "## Yield Prediction Model Summary" in data["answer"]
    assert "**Key Findings:**" in data["answer"]
    assert "[S1]" in data["answer"]
    assert len(data["sources"]) > 0
    assert "07_MODELING/YIELD_MODEL_EVALUATION.md (page 2)" in data["sources"]

# 2. Compatibility alias route
def test_chat_compatibility_alias(client):
    response = client.post("/api/v1/assistant/chat", json={"question": "Tell me about the project"})
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

# 3. Validation: Empty or whitespace question rejected
def test_chat_empty_question_rejected(client):
    response = client.post("/api/v1/chat", json={"question": "   "})
    assert response.status_code == 400

# 4. Correct table and code-block output in response
def test_chat_markdown_tables_and_code_blocks(client):
    response = client.post("/api/v1/chat", json={"question": "Show me a comparison table and code"})
    assert response.status_code == 200
    answer = response.json()["answer"]
    assert "| Metric | Train Score | Test Score |" in answer
    assert "| :--- | :--- | :--- |" in answer
    assert "```python" in answer
    assert "def predict_yield(features):" in answer

# 5. Conversation history integration
def test_chat_with_history(client, monkeypatch):
    captured_messages = []

    class CapturingMockLLM(MockGroqLLM):
        def chat(self, messages, temperature=0.1):
            nonlocal captured_messages
            captured_messages = messages
            return super().chat(messages, temperature)

    monkeypatch.setattr("app.services.chat.assistant.ProviderFactory.get", lambda: CapturingMockLLM())
    import app.api.routes_chat as routes_chat
    routes_chat._assistant = None

    history = [
        {"role": "user", "content": "What is TLB?"},
        {"role": "assistant", "content": "TLB stands for Turcicum Leaf Blight."},
    ]
    response = client.post("/api/v1/chat", json={
        "question": "What models predict it?",
        "history": history,
    })
    assert response.status_code == 200

    roles = [m["role"] for m in captured_messages]
    assert "system" in roles
    contents = [m["content"] for m in captured_messages]
    assert any("What is TLB?" in c for c in contents)
    assert any("Turcicum Leaf Blight" in c for c in contents)
    assert any("What models predict it?" in c for c in contents)

# 6. Relevant and irrelevant retrieval context
def test_retrieval_relevance_threshold():
    retriever = Retriever()
    # Mock chunks
    retriever.chunks = [
        {"text": "Maize grain yield prediction using Random Forest and ExtraTrees models.", "path": "models.md"},
        {"text": "Weather rainfall and temperature data processing.", "path": "weather.md"},
    ]
    retriever.refresh()
    # Search for something present
    relevant = retriever.search("maize grain yield", top_k=2, min_score=0.01)
    assert len(relevant) >= 1
    # Search for completely irrelevant query with high threshold
    irrelevant = retriever.search("quantum cryptography astrophysics satellite", top_k=2, min_score=0.2)
    assert len(irrelevant) == 0

# 7. Missing source metadata handling
def test_missing_source_metadata():
    chunk_with_none = {"path": "raw_notes.txt", "page": None, "row": None, "text": "Notes"}
    label = Retriever.source_label(chunk_with_none)
    assert label == "raw_notes.txt"
    assert "page" not in label
    assert "row" not in label

    s_dict = Retriever.source_dict(chunk_with_none)
    assert s_dict["path"] == "raw_notes.txt"
    assert s_dict["page"] is None
    assert s_dict["row"] is None
    assert s_dict["label"] == "raw_notes.txt"

# 8. Unsupported project claims: prompt grounding instruction
def test_unsupported_project_claims_instruction():
    messages = build_prompt(
        question="What were the results of the 2099 Mars trial?",
        evidence=[],
        tool_results=[],
    )
    user_msg = next(m["content"] for m in messages if m["role"] == "user")
    assert "No direct project document chunks were retrieved" in user_msg
    assert "state clearly that direct project evidence is missing" in user_msg

# 9. Groq API errors and timeouts: graceful local fallback
def test_groq_api_error_fallback(client, monkeypatch):
    error_llm = MockGroqLLM(raise_error=LLMError("Groq 429: Rate limit exceeded or timeout"))
    monkeypatch.setattr("app.services.chat.assistant.ProviderFactory.get", lambda: error_llm)
    import app.api.routes_chat as routes_chat
    routes_chat._assistant = None

    response = client.post("/api/v1/chat", json={"question": "What yield models are available?"})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["provider"] == "local_fallback"
    # Local fallback generates Markdown
    assert "## Project Research Assistant Response" in data["answer"]
    assert "### Available Machine Learning Models" in data["answer"]
    assert "| Model Key | Package Type |" in data["answer"]

# 10. Fallback when LLM is completely unconfigured
def test_local_mode_when_no_llm(client, monkeypatch):
    monkeypatch.setattr("app.services.chat.assistant.ProviderFactory.get", lambda: None)
    import app.api.routes_chat as routes_chat
    routes_chat._assistant = None

    response = client.post("/api/v1/chat", json={"question": "What yield models exist?"})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["provider"] == "local"
    assert "### Available Machine Learning Models" in data["answer"]

# 11. Response schema compatibility
def test_response_schema_compatibility(client):
    response = client.post("/api/v1/chat", json={"question": "Overview of models"})
    assert response.status_code == 200
    data = response.json()
    expected_fields = {"answer", "sources", "source_details", "tools_used", "provider", "model", "status"}
    assert expected_fields <= data.keys()
    assert isinstance(data["answer"], str)
    assert isinstance(data["sources"], list)
    assert isinstance(data["source_details"], list)
    assert isinstance(data["tools_used"], list)

# 12. Assistant status endpoint
def test_assistant_status(client):
    response = client.get("/api/v1/assistant/status")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] in {"online", "local_mode"}
    assert "llm_available" in data
    assert "index_size" in data
    assert "indexed_chunks" in data

def test_chat_status_endpoint(client):
    response = client.get("/api/v1/chat/status")
    assert response.status_code == 200
    assert response.json()["project_grounding"] == "enabled"

# 13. Direct data and model tools execution (no crashes)
def test_tools_execution_no_crash():
    summary = domain_summary("yield")
    assert summary["available"] is True
    assert summary["rows"] > 0

    models = available_models()
    assert len(models) >= 1

    metrics = get_model_metrics("yield", "regression")
    assert "available" in metrics

    explain = get_explainability("yield")
    assert "available" in explain

    profile = genotype_profile("KMH-22-5")
    assert "match_count" in profile

    files = project_file_search("eval", limit=5)
    assert isinstance(files, list)
