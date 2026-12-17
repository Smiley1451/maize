# MAIZE AI Chatbot: Frontend Response Parsing & Display Guide

This comprehensive guide details **how to parse, process, and render** the responses from the upgraded **MAIZE AI Research Assistant** backend.

The backend produces ChatGPT-style structured Markdown with tables, code blocks, lists, citations, tool badges, and rich source metadata.

---

## 1. Overview & Architecture

The AI Chatbot is served directly by the FastAPI backend on port `9095`.

- **Primary Chat Endpoint:** `POST http://127.0.0.1:9095/api/v1/chat`
- **Compatibility Alias:** `POST http://127.0.0.1:9095/api/v1/assistant/chat`
- **Status / Health Endpoint:** `GET http://127.0.0.1:9095/api/v1/assistant/status`
- **Transport:** HTTP `application/json` (UTF-8)
- **Optional Header:** `X-API-Key: <your_key>` (if authentication is enabled in backend `.env`)

---

## 2. API Contracts: Request & Response

### A. Request Payload (`ChatRequest`)

Send the current query and optionally preceding conversation turns for contextual memory:

```json
{
  "question": "What are the key yield models and datasets in the project?",
  "history": [
    {
      "role": "user",
      "content": "Hi, what does this project do?"
    },
    {
      "role": "assistant",
      "content": "This project digitizes maize research data, trains ML yield and disease models, and provides explainability."
    }
  ]
}
```

#### Request Fields
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `question` | `string` | **Yes** | The user prompt (1 to 10,000 characters). Cannot be empty or pure whitespace. |
| `history` | `array` | No | Previous conversation turns. Each item must have `role` (`"user"` or `"assistant"`) and `content` (`string`). |

---

### B. Response Payload (`ChatResponse`)

The backend returns a standard JSON response containing the raw Markdown answer, source citation list, structured metadata, and tool execution history:

```json
{
  "answer": "## Project Research Assistant Response\n\n**Query:** What are the key yield models and datasets in the project?\n\n### Available Machine Learning Models\n\nFound **5** registered model artifacts in the pipeline:\n\n| Model Key | Package Type | Features | Status | Artifact Path |\n| :--- | :--- | :--- | :--- | :--- |\n| **yield** | Pipeline | 10 | Ready | `MAIZE_PHASES_13_15_DROP_IN/models/yield_advanced_selected.joblib` |\n| **tlb_regression** | Pipeline | 10 | Ready | `MAIZE_PHASES_13_15_DROP_IN/models/tlb_advanced_regression_selected.joblib` |\n\n### YIELD Dataset Summary\n\n- **Total Observations:** 117 rows\n- **Primary Path:** `10_12_NEXT_PHASES/outputs/PHASE_11_PRODUCTION_DATASETS/YIELD_PRODUCTION_STRICT.csv`\n- **Total Columns:** 42\n\n### Grounded Evidence from Project Documents\n\n- **[S1]** `07_MODELING/YIELD_MODEL_EVALUATION.md (page 1)`: *\"Production yield prediction model selected is an optimized ExtraTreesRegressor...\"*\n",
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
    },
    {
      "path": "10_12_NEXT_PHASES/outputs/PHASE_11_PRODUCTION_DATASETS/YIELD_PRODUCTION_STRICT.csv",
      "page": null,
      "row": null,
      "source_type": "tool",
      "score": 1.0,
      "rank": 2,
      "label": "10_12_NEXT_PHASES/outputs/PHASE_11_PRODUCTION_DATASETS/YIELD_PRODUCTION_STRICT.csv"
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

#### Response Fields
| Field | Type | Description |
| :--- | :--- | :--- |
| `answer` | `string` | **Raw Markdown string**. Contains headings (`##`), bold terms (`**bold**`), tables (`\|...\|`), lists, code blocks, and citations `[S1]`, `[S2]`. |
| `sources` | `string[]` | Formatted labels of retrieved project documents/files. Index 0 corresponds to `[S1]`, index 1 corresponds to `[S2]`, etc. |
| `source_details`| `object[]` | Detailed objects per source (`path`, `page`, `row`, `source_type`, `score`, `rank`, `label`). |
| `tools_used` | `string[]` | List of backend tools executed for fact retrieval (e.g., `available_models`, `domain_summary_yield`, `genotype_profile_MAH-22-17`). |
| `provider` | `string` | Provider that generated the text: `"GroqProvider"`, `"local"`, or `"local_fallback"`. |
| `model` | `string` | Model identifier used (e.g., `"llama-3.3-70b-versatile"` or `"local"`). |
| `status` | `string` | Status of query processing: `"ok"` or `"error"`. |
| `note` | `string \| null` | Diagnostic information (e.g., if fallback occurred due to network timeout or rate limits). |

---

## 3. How to Parse the Response in the Frontend

### Step 1: Validate HTTP Status & JSON Payload

```typescript
interface ChatResponse {
  answer: string;
  sources: string[];
  source_details?: Array<{
    path: string;
    page: number | null;
    row: number | null;
    source_type: string | null;
    score: number | null;
    rank: number | null;
    label: string;
  }>;
  tools_used?: string[];
  provider?: string;
  model?: string;
  status: string;
  note?: string | null;
}

async function sendChatMessage(
  question: string,
  history: Array<{ role: 'user' | 'assistant'; content: string }>
): Promise<ChatResponse> {
  const response = await fetch('/api/v1/chat', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      // Optional: 'X-API-Key': 'YOUR_API_KEY'
    },
    body: JSON.stringify({ question, history }),
  });

  if (!response.ok) {
    const errorBody = await response.json().catch(() => ({}));
    throw new Error(errorBody.detail || `Request failed with status ${response.status}`);
  }

  const data: ChatResponse = await response.json();
  return data;
}
```

### Step 2: Handle Citations Mapping (`[S1]`, `[S2]`)

The backend outputs citations in standard academic brackets: `[S1]`, `[S2]`, etc. These correspond directly to 1-indexed positions in `data.sources`:
- `[S1]` -> `data.sources[0]`
- `[S2]` -> `data.sources[1]`

You can either:
1. Render inline interactive pills that display a tooltip or highlight the source card on hover/click.
2. Render a "Sources & Grounded Evidence" drawer or card at the bottom of the message.

---

## 4. How to Display the Chatbot Response on Screen

To render ChatGPT-quality responses, the frontend must render Markdown with **GitHub Flavored Markdown (GFM)** support. This enables:
- **Markdown Tables** with headers, aligned columns, and zebra striping.
- **Fenced Code Blocks** with language badges and syntax highlighting.
- **Bullet & Numbered Lists** with proper indentation.
- **Bold / Italic Emphasis** for key biological or mathematical terms.

---

### React Component Implementation (Recommended)

Install the standard Markdown packages:
```bash
npm install react-markdown remark-gfm rehype-highlight lucide-react
```

#### `ChatMessage.tsx`

```tsx
import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import rehypeHighlight from 'rehype-highlight';
import { Database, Bot, User, Check, Copy, Wrench, ShieldCheck, FileText } from 'lucide-react';
import 'highlight.js/styles/github-dark.css'; // or your preferred theme

interface MessageProps {
  role: 'user' | 'assistant';
  answer: string;
  sources?: string[];
  toolsUsed?: string[];
  provider?: string;
  model?: string;
}

export const ChatMessageItem: React.FC<MessageProps> = ({
  role,
  answer,
  sources = [],
  toolsUsed = [],
  provider,
  model,
}) => {
  const [copied, setCopied] = useState(false);

  const copyToClipboard = () => {
    navigator.clipboard.writeText(answer);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className={`chat-message ${role === 'user' ? 'chat-user' : 'chat-assistant'}`}>
      {/* Avatar */}
      <div className="message-avatar">
        {role === 'user' ? <User size={18} /> : <Bot size={18} />}
      </div>

      <div className="message-body">
        {/* Header Metadata */}
        <div className="message-header">
          <span className="sender-name">{role === 'user' ? 'You' : 'Maize Research AI'}</span>
          {role === 'assistant' && (
            <div className="metadata-pills">
              {provider && (
                <span className="meta-pill provider-pill">
                  <ShieldCheck size={12} /> {provider} ({model || 'default'})
                </span>
              )}
              {toolsUsed.length > 0 && (
                <span className="meta-pill tool-pill">
                  <Wrench size={12} /> {toolsUsed.join(', ')}
                </span>
              )}
            </div>
          )}
        </div>

        {/* Rendered Markdown Answer */}
        <div className="markdown-content">
          <ReactMarkdown
            remarkPlugins={[remarkGfm]}
            rehypePlugins={[rehypeHighlight]}
            components={{
              // Custom table rendering for horizontal scrolling
              table: ({ node, ...props }) => (
                <div className="table-responsive">
                  <table {...props} />
                </div>
              ),
              // Custom code block with language badge & copy button
              code: ({ node, className, children, ...props }) => {
                const match = /language-(\w+)/.exec(className || '');
                const codeText = String(children).replace(/\n$/, '');
                return match ? (
                  <div className="code-block-container">
                    <div className="code-block-header">
                      <span>{match[1].toUpperCase()}</span>
                      <button
                        className="copy-code-button"
                        onClick={() => navigator.clipboard.writeText(codeText)}
                      >
                        <Copy size={13} /> Copy
                      </button>
                    </div>
                    <code className={className} {...props}>
                      {children}
                    </code>
                  </div>
                ) : (
                  <code className="inline-code" {...props}>
                    {children}
                  </code>
                );
              },
            }}
          >
            {answer}
          </ReactMarkdown>
        </div>

        {/* Sources & Citations Section */}
        {role === 'assistant' && sources.length > 0 && (
          <div className="sources-container">
            <div className="sources-title">
              <Database size={14} /> Grounded Sources ({sources.length})
            </div>
            <div className="sources-grid">
              {sources.map((src, index) => (
                <div className="source-card" key={index} title={src}>
                  <span className="source-badge">[S{index + 1}]</span>
                  <FileText size={13} className="source-icon" />
                  <span className="source-path">{src}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Message Actions */}
        {role === 'assistant' && (
          <div className="message-footer">
            <button className="action-button" onClick={copyToClipboard}>
              {copied ? <Check size={14} /> : <Copy size={14} />}
              {copied ? 'Copied' : 'Copy Response'}
            </button>
          </div>
        )}
      </div>
    </div>
  );
};
```

---

### Complete Chat State & Conversation Management (React)

```tsx
import React, { useState, useEffect, useRef } from 'react';
import { ChatMessageItem } from './ChatMessage';
import { Send, Loader2 } from 'lucide-react';

interface Message {
  role: 'user' | 'assistant';
  answer: string;
  sources?: string[];
  toolsUsed?: string[];
  provider?: string;
  model?: string;
}

export const MaizeAIChat: React.FC = () => {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  // Auto-scroll to bottom on new message
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  const handleSend = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    const query = input.trim();
    if (!query || loading) return;

    // 1. Append user message to UI state
    const userMsg: Message = { role: 'user', answer: query };
    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    setLoading(true);
    setError(null);

    // 2. Prepare conversation history for the backend
    const historyPayload = messages.map((m) => ({
      role: m.role,
      content: m.answer,
    }));

    try {
      // 3. Call backend API
      const response = await fetch('http://127.0.0.1:9095/api/v1/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          question: query,
          history: historyPayload,
        }),
      });

      if (!response.ok) {
        const errJson = await response.json().catch(() => ({}));
        throw new Error(errJson.detail || `Server error (${response.status})`);
      }

      const data = await response.json();

      // 4. Append assistant response to UI state
      const assistantMsg: Message = {
        role: 'assistant',
        answer: data.answer || 'No response generated.',
        sources: data.sources || [],
        toolsUsed: data.tools_used || [],
        provider: data.provider,
        model: data.model,
      };

      setMessages((prev) => [...prev, assistantMsg]);
    } catch (err: any) {
      setError(err.message || 'Failed to communicate with AI Assistant.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="chat-container">
      {/* Messages Scroll Area */}
      <div className="chat-scroll">
        {messages.length === 0 && (
          <div className="chat-empty-state">
            <h3>Maize Research AI Assistant</h3>
            <p>Ask grounded questions about yield models, disease traits (TLB/SDM), field trials, or genotypes.</p>
          </div>
        )}

        {messages.map((m, idx) => (
          <ChatMessageItem
            key={idx}
            role={m.role}
            answer={m.answer}
            sources={m.sources}
            toolsUsed={m.toolsUsed}
            provider={m.provider}
            model={m.model}
          />
        ))}

        {loading && (
          <div className="chat-loading">
            <Loader2 className="spinner" size={18} />
            <span>Analyzing project knowledge & synthesizing answer...</span>
          </div>
        )}

        {error && <div className="chat-error-banner">{error}</div>}
        <div ref={bottomRef} />
      </div>

      {/* Input Bar */}
      <form onSubmit={handleSend} className="chat-input-bar">
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault();
              handleSend();
            }
          }}
          placeholder="Ask a question about maize models, genotypes, or datasets... (Enter to send)"
          rows={2}
        />
        <button type="submit" disabled={!input.trim() || loading} className="send-button">
          <Send size={16} /> Send
        </button>
      </form>
    </div>
  );
};
```

---

### Vanilla JavaScript / HTML Drop-in (marked.js)

For non-React projects (vanilla HTML/JS, Vue, or Angular), use `marked.js`:

```html
<!DOCTYPE html>
<html>
<head>
  <script src="https://cdn.jsdelivr.net/npm/marked/marked.min.js"></script>
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/styles/github-dark.min.css">
  <script src="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/highlight.min.js"></script>
</head>
<body>
  <div id="chat-output"></div>

  <script>
    marked.setOptions({
      highlight: function(code, lang) {
        const language = hljs.getLanguage(lang) ? lang : 'plaintext';
        return hljs.highlight(code, { language }).value;
      },
      gfm: true,
      breaks: true
    });

    async function askAI(question) {
      const res = await fetch("http://127.0.0.1:9095/api/v1/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: question })
      });
      const data = await res.json();

      // Parse markdown to HTML
      const htmlAnswer = marked.parse(data.answer);

      // Render answer and sources
      const container = document.getElementById("chat-output");
      container.innerHTML += `
        <div class="assistant-msg">
          <div class="content">${htmlAnswer}</div>
          <div class="sources">
            <strong>Sources:</strong>
            <ul>${data.sources.map(s => `<li>${s}</li>`).join('')}</ul>
          </div>
        </div>
      `;
    }
  </script>
</body>
</html>
```

---

## 5. CSS Styling Template (ChatGPT-Quality Formatting)

Apply this CSS to guarantee proper Markdown table borders, code block formatting, and spacing:

```css
/* Container & Message Layout */
.chat-container {
  display: flex;
  flex-direction: column;
  height: 100vh;
  max-width: 900px;
  margin: 0 auto;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  color: #1e293b;
}

.chat-scroll {
  flex: 1;
  overflow-y: auto;
  padding: 1.5rem;
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.chat-message {
  display: flex;
  gap: 1rem;
  padding: 1.25rem;
  border-radius: 12px;
  line-height: 1.6;
}

.chat-user {
  background-color: #f8fafc;
  border: 1px solid #e2e8f0;
}

.chat-assistant {
  background-color: #ffffff;
  border: 1px solid #e2e8f0;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
}

.message-avatar {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: #2b7950;
  color: #ffffff;
  flex-shrink: 0;
}

.chat-user .message-avatar {
  background-color: #64748b;
}

/* Metadata & Badges */
.message-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 0.5rem;
}

.sender-name {
  font-weight: 600;
  font-size: 0.9rem;
}

.metadata-pills {
  display: flex;
  gap: 0.5rem;
}

.meta-pill {
  font-size: 0.75rem;
  padding: 2px 8px;
  border-radius: 9999px;
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.provider-pill {
  background-color: #ecfdf5;
  color: #065f46;
  border: 1px solid #a7f3d0;
}

.tool-pill {
  background-color: #f1f5f9;
  color: #475569;
  border: 1px solid #cbd5e1;
}

/* Markdown Typography */
.markdown-content h2 {
  font-size: 1.3rem;
  margin-top: 1rem;
  margin-bottom: 0.5rem;
  border-bottom: 1px solid #e2e8f0;
  padding-bottom: 0.3rem;
  color: #0f172a;
}

.markdown-content h3 {
  font-size: 1.1rem;
  margin-top: 1rem;
  margin-bottom: 0.4rem;
  color: #1e293b;
}

.markdown-content p {
  margin-bottom: 0.8rem;
}

.markdown-content ul, .markdown-content ol {
  padding-left: 1.5rem;
  margin-bottom: 0.8rem;
}

.markdown-content li {
  margin-bottom: 0.25rem;
}

.inline-code {
  background-color: #f1f5f9;
  padding: 2px 6px;
  border-radius: 4px;
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 0.85em;
  color: #0f172a;
}

/* Markdown Tables (Crucial for Comparisons & Metrics) */
.table-responsive {
  width: 100%;
  overflow-x: auto;
  margin: 1rem 0;
  border-radius: 8px;
  border: 1px solid #cbd5e1;
}

table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.875rem;
  text-align: left;
}

th {
  background-color: #f8fafc;
  color: #334155;
  font-weight: 600;
  padding: 10px 14px;
  border-bottom: 2px solid #cbd5e1;
}

td {
  padding: 10px 14px;
  border-bottom: 1px solid #e2e8f0;
  color: #334155;
}

tr:nth-child(even) td {
  background-color: #f8fafc;
}

tr:hover td {
  background-color: #f1f5f9;
}

/* Code Blocks */
.code-block-container {
  margin: 1rem 0;
  border-radius: 8px;
  overflow: hidden;
  border: 1px solid #334155;
  background-color: #0d1117;
}

.code-block-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 6px 12px;
  background-color: #161b22;
  color: #8b949e;
  font-size: 0.75rem;
  font-family: monospace;
}

.copy-code-button {
  background: none;
  border: none;
  color: #8b949e;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 0.75rem;
}

.copy-code-button:hover {
  color: #c9d1d9;
}

.code-block-container pre {
  margin: 0;
  padding: 12px;
  overflow-x: auto;
}

/* Sources & Citations Box */
.sources-container {
  margin-top: 1rem;
  padding-top: 0.8rem;
  border-top: 1px dashed #cbd5e1;
}

.sources-title {
  font-size: 0.8rem;
  font-weight: 600;
  color: #475569;
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 0.5rem;
}

.sources-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.source-card {
  display: flex;
  align-items: center;
  gap: 6px;
  background-color: #f8fafc;
  border: 1px solid #e2e8f0;
  padding: 4px 8px;
  border-radius: 6px;
  font-size: 0.75rem;
  color: #334155;
  max-width: 100%;
}

.source-badge {
  font-weight: 700;
  color: #2b7950;
}

.source-path {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 320px;
}

/* Input Form Bar */
.chat-input-bar {
  display: flex;
  gap: 0.75rem;
  padding: 1rem 1.5rem;
  background-color: #ffffff;
  border-top: 1px solid #e2e8f0;
}

.chat-input-bar textarea {
  flex: 1;
  padding: 0.75rem 1rem;
  border-radius: 8px;
  border: 1px solid #cbd5e1;
  resize: none;
  font-family: inherit;
  font-size: 0.95rem;
}

.chat-input-bar textarea:focus {
  outline: none;
  border-color: #2b7950;
  box-shadow: 0 0 0 2px rgba(43, 121, 80, 0.2);
}

.send-button {
  background-color: #2b7950;
  color: #ffffff;
  border: none;
  padding: 0 1.25rem;
  border-radius: 8px;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 500;
}

.send-button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
```

---

## 6. Checking Assistant Status Before Rendering

Call `GET /api/v1/assistant/status` during app load to detect service health:

```typescript
async function checkAssistantReadiness() {
  const res = await fetch("http://127.0.0.1:9095/api/v1/assistant/status");
  const status = await res.json();
  
  console.log("Status:", status.status);              // "online" or "local_mode"
  console.log("Indexed Chunks:", status.indexed_chunks); // e.g. 55317
  console.log("LLM Ready:", status.llm_available);     // true/false
  console.log("Provider:", status.provider);          // "GroqProvider"
}
```

---

## 7. Summary Checklist for Frontend Engineers

1. **Endpoint Target:** Point your HTTP client to `http://127.0.0.1:9095/api/v1/chat` (`POST`).
2. **Display Format:** Treat `data.answer` as standard Markdown. Do not render as raw unescaped text or HTML without a parser.
3. **GFM Support:** Ensure your Markdown library has **GitHub-Flavored Markdown (GFM)** enabled to display tables and task lists.
4. **Table Responsive Wrapper:** Wrap `<table>` in an `overflow-x: auto` container so wide metrics tables do not break the page layout on smaller viewports.
5. **Citations:** Link `[S1]`, `[S2]` markers in the text to the corresponding items in `data.sources`.
6. **Error Resiliency:** If `data.status === "ok"` but `data.provider === "local_fallback"`, the backend safely handled an upstream rate-limit and delivered verified project facts without crashing.
