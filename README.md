# AIVOA Complaint Management System

An AI-powered Customer Complaint Management System for API/FDF pharmaceutical
manufacturing, built for the AIVOA Round 1 Full Stack Developer Assessment.

Two things happen here:

1. **Log Customer Complaint form** — a structured QMS intake form (Origin & Customer,
   Product & Batch ID, Complaint Details, Initial Assessment & Priority).
2. **AI Complaint Intake Assistant** — upload a complaint document (PDF/DOCX/TXT/EML) or
   paste raw text (an email, a call transcript, whatever), and a LangGraph pipeline
   running on Groq's `gemma2-9b-it` extracts structured fields and auto-fills the form.
   Once a complaint is saved, a second LangGraph pipeline runs five bonus AI checks
   (completeness, risk classification, root cause + CAPA suggestion, summary, duplicate
   detection) and a chat assistant lets you ask follow-up questions about that complaint.

---

## Tech stack (as mandated by the assessment)

| Layer | Choice |
|---|---|
| Frontend | React 18 + Redux Toolkit |
| Backend | Python 3.11 + FastAPI |
| AI orchestration | LangGraph |
| LLM | Groq — `gemma2-9b-it` for structured extraction/analysis, `llama-3.3-70b-versatile` for the free-form chat assistant |
| Database | PostgreSQL (SQLAlchemy ORM) |
| Font | Google Inter |

---

## Project structure

```
aivoa-complaint-system/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app, CORS, router wiring
│   │   ├── config.py            # env-driven settings
│   │   ├── database.py          # SQLAlchemy engine/session
│   │   ├── models.py            # Complaint + ChatMessage tables
│   │   ├── schemas.py           # Pydantic request/response models
│   │   ├── agents/
│   │   │   ├── groq_client.py   # thin Groq SDK wrapper (JSON + text calls)
│   │   │   ├── prompts.py       # every system prompt, in one place
│   │   │   ├── nodes.py         # one function per LangGraph node
│   │   │   └── graph.py         # the two StateGraphs (extraction, analysis)
│   │   └── routers/
│   │       ├── complaints.py    # CRUD for complaint records
│   │       └── ai.py            # extract-text, extract-file, analyze, chat
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── ComplaintForm.jsx    # left panel - the intake form
│   │   │   └── AIAssistant.jsx      # right panel - upload/paste/progress/chat
│   │   ├── store/
│   │   │   ├── store.js
│   │   │   └── complaintSlice.js    # all Redux state + async thunks
│   │   ├── api/client.js            # axios calls to the backend
│   │   └── index.css                # dark theme matching the reference UI
│   ├── index.html                   # loads Google Inter
│   └── package.json
└── sample_data/                     # two realistic pharma complaint texts for demo
```

---

## Setup

### 1. Database

Create a Postgres database:

```bash
createdb aivoa_complaints
```

(MySQL also works — the assignment allows either; just swap the SQLAlchemy driver
in `requirements.txt`, e.g. `pymysql`, and update `DATABASE_URL` accordingly.)

### 2. Backend

```bash
cd backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# edit .env:
#   GROQ_API_KEY=<create a free key at https://console.groq.com>
#   DATABASE_URL=postgresql+psycopg2://<user>:<pass>@localhost:5432/aivoa_complaints

uvicorn app.main:app --reload --port 8000
```

Tables are created automatically on first run (`Base.metadata.create_all`). API docs at
`http://localhost:8000/docs`.

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api/*` to `http://localhost:8000` (see
`vite.config.js`), so nothing else needs configuring.

### 4. Try it out

Use the two files in `sample_data/` (or your own):

- `sample_complaint_1.txt` — an API discoloration complaint (should extract as
  Major/Critical severity, high priority).
- `sample_complaint_2.txt` — a minor packaging complaint (should extract as
  Minor severity, low/medium priority) — a useful contrast for the demo video.

Paste the text into "Paste Complaint Text / Email", watch the form populate
(fields the AI filled are highlighted with a green border), review/correct anything,
hit **Save Complaint**, and the AI Insights panel + chat assistant activate.

---

## Architecture / data flow

```
 User uploads file OR pastes text
              │
              ▼
   POST /api/ai/extract-file  or  /api/ai/extract-text
              │
              ▼
   extraction_graph (LangGraph)
        └── extract_node ──> Groq (gemma2-9b-it, JSON mode) ──> structured fields
              │
              ▼
   Frontend form auto-fills (Redux) — user reviews/edits
              │
              ▼
   POST /api/complaints  (saves to Postgres)
              │
              ▼
   POST /api/ai/analyze
              │
              ▼
   analysis_graph (LangGraph) — fans out into 5 independent nodes, fans back in:

        ┌─> completeness_node          (rule-based required-field check + LLM explanation)
        │
        ├─> risk_classification_node   (Groq: Low/Medium/High/Critical + reasoning)
        │
        ├─> root_cause_capa_node       (Groq: root cause hypothesis + CAPA recommendation)
        │
        ├─> summary_node               (Groq: QA-review-ready paragraph)
        │
        └─> duplicate_detection_node   (string-similarity shortlist against existing
                                         complaints, then Groq confirms which are truly related)
              │
              ▼
   aggregate_node ──> saved onto complaint.ai_insights (JSON column) ──> returned to frontend
```

The chat assistant (`POST /api/ai/chat`) is a separate, simpler flow: it's not a graph,
just a direct Groq call (`llama-3.3-70b-versatile`) scoped to the single complaint record,
with conversation history persisted in the `chat_messages` table.

### Why two separate LangGraph graphs instead of one big one

Extraction and analysis are triggered at different points in the user's workflow (before
save vs. after save) and have different inputs (raw text vs. a saved record + the rest of
the complaint database for duplicate checking). Keeping them as separate graphs keeps each
one simple and independently testable, while still giving each step (especially the 5
bonus AI features) the "one node, one job" structure LangGraph is meant for.

### Why JSON-mode Groq calls instead of a general chat completion for extraction/analysis

Every node that needs structured data calls Groq with `response_format={"type":
"json_object"}` and a schema described in the system prompt (see `prompts.py`), rather
than parsing free text. This is far more reliable for populating specific form fields, and
keeps every node's contract simple: read some state, return a dict.

### Design decisions worth calling out in the interview

- **Confidence via highlighting, not hard gating**: AI-filled fields are visually flagged
  (green border) but remain fully editable — matches the "Awaiting AI extraction..." /
  review-before-save spirit of the reference UI, since this is QA data going into a
  regulated system and a human should always be able to correct the model.
- **Duplicate detection is a two-stage filter**, not a raw LLM call over every complaint:
  cheap string similarity shortlists candidates first, and only those go to Groq for
  confirmation. Keeps the (optional, non-production-grade per the brief) feature fast even
  as the complaint table grows.
- **`ai_insights` is a single JSON column** on the complaint row rather than five new
  tables — this is a bonus/exploratory feature set, so avoiding a migration per new
  insight type kept iteration fast; would revisit if this went to production.
- **Rule-based completeness + LLM explanation** (not fully LLM-driven): whether a required
  field is empty is a deterministic check; the LLM's job is just to explain *why* it
  matters for this specific complaint, which is where it actually adds value.

---

## Known limitations (by design, per the assessment brief)

- Document parsing uses `pypdf`/`python-docx`/plain decode — no OCR for scanned/image-based
  PDFs, per "production-grade OCR ... is not required."
- No auth/RBAC — out of scope for this assessment.
- `Base.metadata.create_all()` is used instead of Alembic migrations, for simplicity.
- Duplicate detection uses string similarity + LLM confirmation rather than a vector DB —
  reasonable for an assessment-scale complaint table, would swap to embeddings at scale.
