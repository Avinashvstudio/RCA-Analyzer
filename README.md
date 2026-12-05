# RCA Analyzer — Demo MVP

AI-powered **root cause analysis** for distributed system incidents. Correlate logs, alarms, and past postmortems with RAG + an LLM to reduce MTTR. Strong fit for automated threat/incident diagnosis and system-reliability labs.

## Architecture

```
Logs + Alarms + Postmortems
        ↓
   semantic chunking (log_chunker)
        ↓
   MiniLM + FAISS vector store
        ↓
   RAG chatbot (Gemini / Ollama / OpenAI / mock)
        ↓
   Evidence-backed RCA answers
```

Backend: FastAPI (`backend/`). Frontend: React (`frontend/`).

## Demo Scenario

**INC-2026-0847** — Payment Service Degradation (P1)
- Checkout failure rate spikes to 42%
- 4 microservices: payment-api, order-service, postgres-primary, redis-cache
- 4 firing alarms with correlated timeline
- Similar past incident: INC-2025-1203 (Black Friday pool exhaustion)

## Quick Start

### Backend

```bash
cd backend
pip install -r requirements.txt
python main.py
```

API runs at `http://localhost:8001` (port 8000 is often used by other tools)

> **Note:** If you get 404 errors, make sure this FastAPI backend is running — not another app on the same port.

### Frontend

```bash
cd frontend
npm install
npm start
```

UI runs at `http://localhost:3000`

### GitHub Codespaces / remote dev

If the browser shows `ERR_CONNECTION_REFUSED` on `localhost:8001`, the frontend is calling your **local laptop** instead of the Codespace server.

**Fix (already in latest code):** API calls use relative paths (`/api/...`) and the React dev proxy forwards to the backend inside the Codespace.

**Run both services in the Codespace:**

```bash
# Terminal 1 — backend
cd backend
pip install -r requirements.txt
PORT=8001 python main.py

# Terminal 2 — frontend
cd frontend
npm install
npm start
```

Open the **port 3000** URL from the Codespaces Ports tab (not `localhost:8001` in the browser).

> Do **not** set `REACT_APP_API_URL=http://localhost:8001` in Codespaces — that breaks remote access.

### Demo Flow

1. Open the app → click **Load Demo Incident**
2. Wait for evidence indexing (~30s first run while embedding model downloads)
3. Try suggested questions:
   - "What is the root cause of this incident?"
   - "Walk me through the incident timeline"
   - "Have we seen a similar incident before?"
   - "What are the recommended remediation steps?"

## LLM Configuration

### Google Gemini (recommended)

1. Get an API key from [Google AI Studio](https://aistudio.google.com/apikey)
2. Create `backend/.env`:

```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-2.0-flash
PORT=8001
```

3. Restart the backend — you should see `[OK] Connected to Gemini`

### Other providers

Works out of the box with a **smart mock** if no API key is configured.

```env
LLM_PROVIDER=ollama    # or anthropic, openai, mock
ANTHROPIC_API_KEY=...
OPENAI_API_KEY=...
```

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| `POST /api/demo-incident` | Load synthetic P1 incident |
| `POST /api/chat` | Ask RCA questions |
| `GET /api/suggested-questions?mode=incident` | Get starter prompts |
| `POST /api/clear` | Reset session |
| `POST /api/load-repo` | Legacy: analyze GitHub repo |

## Architecture

```
Logs + Alarms + Postmortems
        ↓
   log_chunker.py (semantic chunks)
        ↓
   vector_store.py (MiniLM + FAISS)
        ↓
   chatbot.py (RAG + LLM)
        ↓
   Evidence-backed RCA response
```

## Harris IoT Ideathon 2026
