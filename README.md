# Members:

1. Huzaifa Farooq  70149954
2. Wahad Ahmed  70146990
3. Al-Abad Adil  70148954

# Callwave — AI Call Quality Analyzer

Callwave is an AI-powered call quality analyzer for customer support teams. It automates what QA staff currently do manually — listening to calls and filling out evaluation forms — by transcribing calls, detecting sentiment, and auto-scoring them against a QA rubric.

Built as a full end-to-end learning project spanning core backend/frontend engineering, machine learning, and Gen AI engineering (RAG, agents, evaluation) — structured to also be sellable as a SaaS product later.

## Features

- **Upload & transcribe** — upload a call recording, get an automatic transcript with speaker diarization
- **Sentiment detection** — per-utterance sentiment analysis across the call
- **Auto-scored QA evaluation** — greeting, politeness, issue resolution, closing, and overall score, generated via structured LLM output
- **Guardrails** — deterministic sanity checks before trusting LLM scores (e.g. flags "resolved" calls with no resolution keywords for human review)
- **Dashboard** — call list with sentiment sparklines and score badges, plus summary stats (avg score, resolution rate, sentiment mix)
- **Call detail view** — full transcript, sentiment waveform, scorecard, PDF/CSV export
- **RAG over call history** — ask natural-language questions across past calls (e.g. "which agents struggled with billing complaints this month?")
- **Custom ML scoring model** — a lightweight, explainable model trained on engineered call features, benchmarked against the LLM's scores
- **Escalation risk prediction** — classifier that flags calls likely to turn into complaints
- **Issue clustering** — unsupervised clustering of transcripts to surface recurring customer issues

## Tech Stack

| Layer | Choice |
|---|---|
| Frontend | React (Vite) + Tailwind CSS |
| Backend | FastAPI (Python) |
| Speech-to-text | AssemblyAI (transcription + sentiment + diarization) |
| LLM scoring | Groq (llama-3.3-70b, structured/tool-based output) |
| Database | Supabase Postgres |
| Auth | Supabase Auth |
| File storage | Supabase Storage |
| ML | scikit-learn, pandas, librosa |
| Gen AI | ChromaDB, sentence-transformers, RAGAS |
| Frontend hosting | Vercel |
| Backend hosting | Render / Railway |
| Billing (future) | Stripe |

## Project Structure

```
CallWare/
├── backend/          # FastAPI app
│   ├── main.py       # App entrypoint, /upload and /calls endpoints
│   ├── stt.py         # AssemblyAI wrapper
│   ├── scoring.py     # Groq structured scoring logic
│   ├── db.py          # Supabase client
│   └── .env           # API keys (not committed)
├── frontend/          # React + Vite + Tailwind dashboard
├── genai/             # RAG + agentic scoring + evaluation
│   ├── ingest.py       # Embeds Supabase call transcripts into ChromaDB
│   ├── rag.py           # RAG query over transcripts via Groq
│   ├── scoring.py        # Structured/tool-based LLM scoring
│   ├── evaluate.py        # Compares LLM scores to human-labeled scores
│   └── PROMPT_HISTORY.md   # Changelog of scoring prompt iterations
└── mL/                # ML learning track — custom scoring model, escalation prediction, clustering
```

## Prerequisites

- Python 3.10+
- Node.js 18+
- A [Supabase](https://supabase.com) project (Postgres, Auth, Storage)
- An [AssemblyAI](https://www.assemblyai.com) API key
- A [Groq](https://groq.com) API key

## Database Setup

Run this in the Supabase SQL editor:

```sql
create table calls (
  id uuid primary key default gen_random_uuid(),
  agent_name text,
  customer_label text,
  audio_url text,
  duration_seconds int,
  transcript jsonb,
  sentiment_arc jsonb,
  scores jsonb,
  overall_score numeric,
  created_at timestamp default now()
);
```

## Environment Variables

Create a `.env` file inside `backend/` (and `genai/` if run separately) with:

```
SUPABASE_URL=
SUPABASE_KEY=
ASSEMBLYAI_API_KEY=
GROQ_API_KEY=
```

Never commit `.env` — it's already covered by `.gitignore`.

## Getting Started

### 1. Clone the repo

```bash
git clone https://github.com/dev-huzaifaa/CallWare.git
cd CallWare
```

### 2. Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux
pip install -r requirements.txt
uvicorn main:app --reload
```

### 3. Gen AI scripts (RAG / scoring / evaluation)

```bash
cd genai
python ingest.py     # embed transcripts into ChromaDB
python rag.py         # run a RAG query
python evaluate.py    # compare LLM scores to human-labeled scores
```

### 4. Frontend

```bash
cd frontend
npm install
npm run dev
```

## How It Works

1. A call recording is uploaded via `POST /upload`; it's stored in Supabase Storage and a `processing` row is created in `calls`.
2. The audio is sent to AssemblyAI for transcription with sentiment analysis and speaker labels enabled.
3. The transcript is sent to Groq using tool/function-calling for guaranteed schema-valid JSON scoring output.
4. A deterministic guardrail check flags inconsistent scores (e.g. "resolved" with no resolution keywords) for human review instead of trusting the LLM blindly.
5. Results are written back to the `calls` row and rendered on the dashboard.

## Roadmap

- [ ] Phase 0–1: Core upload → transcript → score pipeline
- [ ] Phase 2: Dashboard (call list, call detail, stats, export)
- [ ] Phase 3: ML track (custom scoring model, escalation prediction, issue clustering)
- [ ] Phase 4: Gen AI track (RAG, agentic scoring workflow, evaluation harness, prompt versioning)
- [ ] Phase 5: Deployment (Vercel + Render/Railway)
- [ ] Phase 6: Monetization readiness (multi-tenancy, configurable rubrics, Stripe billing, usage analytics)

## Deployment

- **Frontend** → Vercel (connect GitHub repo, auto-deploys on push)
- **Backend** → Render or Railway (set env vars for AssemblyAI, Groq, and Supabase keys)
- Point the frontend's API base URL at the deployed backend URL

## License

Not yet specified.
