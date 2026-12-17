# MAIZE AI Chatbot: Frontend Parsing & Display Readme

This guide provides complete instructions on how to integrate with the backend chatbot API, parse its response, and display rich, ChatGPT-style answers (with tables, code blocks, lists, citations, and metadata) in your user interface.

For an in-depth reference including full React and Vanilla JS code implementations and production CSS stylesheets, refer to [`CHATBOT_FRONTEND_PARSING_AND_DISPLAY_GUIDE.md`](./CHATBOT_FRONTEND_PARSING_AND_DISPLAY_GUIDE.md).

---

## 1. Chatbot Endpoints

The AI chatbot is served by the integrated FastAPI backend on port **9095**:

| Endpoint | Method | Purpose |
| :--- | :--- | :--- |
| `/api/v1/chat` | `POST` | Primary chat endpoint (supports conversation history) |
| `/api/v1/assistant/chat` | `POST` | Compatibility alias for `/api/v1/chat` |
| `/api/v1/assistant/status` | `GET` | Readiness, indexed chunk count (55,317), and LLM status |
| `/api/v1/chat/status` | `GET` | Alias to assistant status |

---

## 2. Request Structure

### `POST /api/v1/chat`
**Headers:**
- `Content-Type: application/json`
- `X-API-Key: <your_key>` *(optional, if API key auth is enabled in backend `.env`)*

**Payload:**
```json
{
  "question": "What yield models and datasets are available in the project?",
  "history": [
    {
      "role": "user",
      "content": "Hi! Can you help me explore maize research findings?"
    },
    {
      "role": "assistant",
      "content": "Hello! I am the Maize Research AI Assistant. I can help explore yield models, disease data, and genotypes."
    }
  ]
}
```

- `question` (*string, required*): The user's prompt (1–10,000 characters).
- `history` (*array of objects, optional*): Prior turns (`role`: `"user"` or `"assistant"`, `content`: `string`).

---

## 3. Response Structure

The backend returns a standard JSON object containing the Markdown answer and source metadata:

```json
{
  "answer": "## Project Research Assistant Response\n\n**Query:** What yield models and datasets are available in the project?\n\n### Available Machine Learning Models\n\nFound **5** registered model artifacts in the pipeline:\n\n| Model Key | Package Type | Features | Status | Artifact Path |\n| :--- | :--- | :--- | :--- | :--- |\n| **yield** | Pipeline | 10 | Ready | `MAIZE_PHASES_13_15_DROP_IN/models/yield_advanced_selected.joblib` |\n| **tlb_regression** | Pipeline | 10 | Ready | `MAIZE_PHASES_13_15_DROP_IN/models/tlb_advanced_regression_selected.joblib` |\n\n### YIELD Dataset Summary\n\n- **Total Observations:** 117 rows\n- **Primary Path:** `10_12_NEXT_PHASES/outputs/PHASE_11_PRODUCTION_DATASETS/YIELD_PRODUCTION_STRICT.csv`\n- **Total Columns:** 42\n\n### Grounded Evidence from Project Documents\n\n- **[S1]** `07_MODELING/YIELD_MODEL_EVALUATION.md (page 1)`: *\"# Yield Model Evaluation Report...\"*\n",
  "sources": [
    "07_MODELING/YIELD_MODEL_EVALUATION.md (page 1)",
    "08_AUTOMATED_PIPELINE/outputs/STAGE_9_MODEL_TRAINING/YIELD_MODEL_EVALUATION.md (page 1)",
    "10_12_NEXT_PHASES/outputs/PHASE_11_PRODUCTION_DATASETS/YIELD_PRODUCTION_STRICT.csv"
  ],
  "source_details": [
    {
      "path": "07_MODELING/YIELD_MODEL_EVALUATION.md",
      "page": 1,
      "row": null,
      "source_type": "text",
      "score": 0.4079,
      "rank": 1,
      "label": "07_MODELING/YIELD_MODEL_EVALUATION.md (page 1)"
    }
  ],
  "tools_used": [
    "available_models",
    "domain_summary_yield"
  ],
  "provider": "GroqProvider",
  "model": "llama-3.3-70b-versatile",
  "status": "ok",
  "note": null
}
```

---

## 4. How to Parse and Display on Screen

### Step 1: Parse the JSON Response
```javascript
const response = await fetch("http://127.0.0.1:9095/api/v1/chat", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ question: userQuery, history: chatHistory })
});

const data = await response.json();
// data.answer -> The Markdown text
// data.sources -> Array of citations matching [S1], [S2]
// data.tools_used -> Array of tools executed (e.g. ['available_models'])
// data.provider -> "GroqProvider" or "local"
```

### Step 2: Render Markdown (Tables, Headings, Code Fences)
The `answer` field contains valid GitHub-Flavored Markdown. **Do not display it as raw text (`<div>{data.answer}</div>`).** Use a Markdown renderer:

#### In React:
```bash
npm install react-markdown remark-gfm rehype-highlight
```

```jsx
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import rehypeHighlight from 'rehype-highlight';

function BotAnswer({ answer }) {
  return (
    <div className="markdown-content">
      <ReactMarkdown 
        remarkPlugins={[remarkGfm]} 
        rehypePlugins={[rehypeHighlight]}
        components={{
          // Ensure tables are scrollable on smaller screens
          table: ({ node, ...props }) => (
            <div style={{ overflowX: 'auto', margin: '1rem 0' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse' }} {...props} />
            </div>
          )
        }}
      >
        {answer}
      </ReactMarkdown>
    </div>
  );
}
```

#### In Vanilla JavaScript:
```html
<script src="https://cdn.jsdelivr.net/npm/marked/marked.min.js"></script>
<script>
  marked.setOptions({ gfm: true, breaks: true });
  const html = marked.parse(data.answer);
  document.getElementById("chat-box").innerHTML = html;
</script>
```

### Step 3: Render Citations `[S1]`, `[S2]`
Inline citations like `[S1]` and `[S2]` in `data.answer` directly map to `data.sources[0]` and `data.sources[1]`.
Render a dedicated sources container at the bottom of the message:

```jsx
{data.sources && data.sources.length > 0 && (
  <div className="sources-container">
    <h4>Grounded Sources:</h4>
    <ul>
      {data.sources.map((src, idx) => (
        <li key={idx}><strong>[S{idx + 1}]</strong> {src}</li>
      ))}
    </ul>
  </div>
)}
```

### Step 4: Render Tool Badges
Display what backend tools were used to verify project facts:
```jsx
{data.tools_used && data.tools_used.length > 0 && (
  <div className="tools-badge-container">
    <span>Tools used:</span>
    {data.tools_used.map(t => (
      <span key={t} className="tool-pill">{t}</span>
    ))}
  </div>
)}
```

---

## 5. CSS Table & Code Block Styling Reference

```css
/* Responsive Markdown Tables */
table {
  width: 100%;
  border-collapse: collapse;
  margin: 1rem 0;
  font-size: 0.9rem;
}

th, td {
  border: 1px solid #cbd5e1;
  padding: 8px 12px;
  text-align: left;
}

th {
  background-color: #f1f5f9;
  font-weight: 600;
}

tr:nth-child(even) {
  background-color: #f8fafc;
}

/* Fenced Code Blocks */
pre {
  background-color: #0f172a;
  color: #f8fafc;
  padding: 12px;
  border-radius: 8px;
  overflow-x: auto;
  font-family: monospace;
}

/* Inline Code */
code {
  background-color: #f1f5f9;
  padding: 2px 6px;
  border-radius: 4px;
  font-family: monospace;
}
```
