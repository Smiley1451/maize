### AI Assistant Frontend Implementation Guide

To correctly integrate the AI Research Assistant into your frontend, follow these guidelines.

#### 1. Backend Architecture
The system uses an integrated backend architecture:
- **FastAPI Backend**: Running on port `9095`. The AI Assistant is now a built-in module of this backend. No separate service is required.

#### 2. Required Endpoints
Your frontend should communicate with the **Primary API (Port 9095)**. The following endpoints are available:

| Endpoint | Method | Purpose |
| :--- | :--- | :--- |
| `/api/v1/chat` | `POST` | Send a question to the integrated AI bot. |
| `/api/v1/assistant/status` | `GET` | Check if the integrated AI service is ready and see index stats. |
| `/api/v1/chat/status` | `GET` | (Alias) Same as above. |

#### 3. Request/Response Formats

**Chat Request:**
```json
POST http://127.0.0.1:9095/api/v1/chat
Content-Type: application/json
X-API-Key: <your_api_key_if_configured>

{
  "question": "What are the key findings for Rabi Yield 2022-23?"
}
```

**Chat Response:**
```json
{
  "answer": "The key findings indicate...",
  "sources": [
    "01_DIGITIZATION\\Rabi_Yield_2022_23\\summary.pdf",
    ...
  ],
  "provider": "groq"
}
```

#### 4. Troubleshooting
If the AI service is offline or "degraded", ensure your `GROQ_API_KEY` is set in the `.env` file at the project root.
The backend logs (in the terminal tab opened by the runner) will show any errors during LLM synthesis.

#### 6. Implementation Example (JavaScript/Fetch)
```javascript
async function askAI(question) {
  const response = await fetch('http://127.0.0.1:9095/api/v1/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question })
  });
  
  if (response.status === 503) {
    console.error("AI Service is offline. Please start Phase 21.");
    return;
  }
  
  const data = await response.json();
  console.log("AI Answer:", data.answer);
}
```
