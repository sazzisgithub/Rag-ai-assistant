# AI Knowledge Assistant (Enterprise RAG)

Upload PDF, DOCX or TXT documents and ask questions about them. The app
reads your files, breaks them into chunks, stores them as embeddings in a
vector database, and uses a **free** LLM (Groq) to answer your questions
using only the content of your documents — with sources cited.

This README explains everything a beginner needs: what each part does,
exactly which files you must edit, how to run it, and how to deploy it.
Read it top to bottom before you run anything.

---

## 1. How the project is put together

```
rag-ai-assistant/
│
├── app/
│   ├── main.py            # FastAPI app entrypoint — wires everything together
│   ├── config.py          # Reads settings from .env
│   ├── database.py        # PostgreSQL connection (SQLAlchemy)
│   │
│   ├── api/                # ONLY receives HTTP requests, no business logic here
│   │   ├── auth.py         # register / login / who-am-i
│   │   ├── upload.py       # POST /api/documents/upload
│   │   ├── chat.py         # POST /api/chat
│   │   ├── documents.py    # GET/DELETE documents
│   │   └── history.py      # GET chat history
│   │
│   ├── models/              # Database tables (SQLAlchemy models)
│   │   ├── user.py
│   │   ├── document.py
│   │   └── chat.py
│   │
│   ├── schemas/             # Request/response shapes (Pydantic)
│   │
│   ├── services/            # ALL the actual AI/RAG logic lives here
│   │   ├── document_loader.py    # PDF/DOCX/TXT -> raw text
│   │   ├── chunking.py           # raw text -> overlapping chunks
│   │   ├── embedding_service.py  # chunks -> vectors (local, free)
│   │   ├── vector_store.py       # talks to ChromaDB
│   │   ├── retriever.py          # finds relevant chunks for a question
│   │   ├── prompt_builder.py     # builds the prompt sent to the LLM
│   │   ├── llm_service.py        # calls Groq's API
│   │   ├── chat_service.py       # orchestrates a full chat turn
│   │   └── ingestion_service.py  # orchestrates a full upload
│   │
│   ├── repositories/        # Only place that talks to the database directly
│   └── utils/                # logger, JWT helpers, auth dependency
│
├── frontend/                 # Plain HTML/CSS/JS. No React, no build step.
│   ├── index.html             # login / register page
│   ├── dashboard.html         # upload + chat page
│   ├── css/style.css
│   └── js/ (api.js, auth.js, dashboard.js)
│
├── chroma_db/                # ChromaDB's local vector database files (auto-created)
├── tests/                    # a couple of example tests
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example               # copy this to .env and fill it in
└── README.md                  # you are here
```

**Why this structure?** The `api/` folder only receives requests and calls a
service — it never contains AI logic itself. All the real work (reading
files, chunking, embeddings, calling the LLM) lives in `services/`. This is
the standard way real companies structure backend projects: it makes the
code easy to test and easy to swap pieces out later (e.g. switching from
ChromaDB to Pinecone only touches `vector_store.py`).

### How a file upload flows through the code
```
Browser → POST /api/documents/upload (app/api/upload.py)
        → app/services/ingestion_service.py
        → document_loader.py   (extract text)
        → chunking.py          (split into chunks)
        → embedding_service.py (turn chunks into vectors, runs locally)
        → vector_store.py      (save vectors into ChromaDB)
```

### How a chat message flows through the code
```
Browser → POST /api/chat (app/api/chat.py)
        → app/services/chat_service.py
        → retriever.py       (find relevant chunks in ChromaDB)
        → prompt_builder.py  (build the prompt)
        → llm_service.py     (ask Groq for an answer)
        → saved to PostgreSQL, returned to the browser with sources
```

---

## 2. What each technology does (in plain English)

| Piece | What it's for |
|---|---|
| **FastAPI** | The backend web framework — handles HTTP requests |
| **PostgreSQL** | Stores users, document metadata, and chat history |
| **ChromaDB** | Stores the "embeddings" (number representations of your text) so we can search by meaning, not just keywords |
| **sentence-transformers** | Turns text into embeddings — runs **locally on your computer, completely free, no API key** |
| **Groq** | The LLM that actually writes the answer — **free tier, no credit card needed** |
| **JWT** | How the app remembers you're logged in, without storing your password in the browser |

---

## 3. The ONLY manual changes you need to make

You need to do exactly **two things** before running the project:

### Step 1 — Create your `.env` file

Copy the example file:

```bash
cp .env.example .env
```

Then open `.env` in any text editor and fill in these two things:

**A) Get a free Groq API key (this is your free LLM):**
1. Go to **https://console.groq.com/keys**
2. Sign up (free, no credit card)
3. Click "Create API Key", copy it
4. In `.env`, paste it here:
   ```
   GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxxxxxx
   ```

**B) Set a secret key for login security:**
Generate a random string:
```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```
Paste the output here in `.env`:
```
SECRET_KEY=paste-the-random-string-here
```

That's it — every other value in `.env` already has a sensible default and
does **not** need to change for local/Docker use.

### Step 2 — (Only if NOT using Docker) point the database at your own Postgres

If you use `docker-compose` (recommended, see below), skip this — it's
already configured for you.

If you're running PostgreSQL yourself (not via Docker), edit this line in
`.env`:
```
DATABASE_URL=postgresql://YOUR_DB_USER:YOUR_DB_PASSWORD@localhost:5432/YOUR_DB_NAME
```

That's genuinely all the manual configuration there is. Nothing else in the
code needs to be touched to get it running.

---

## 4. Running the project (recommended: Docker)

This starts PostgreSQL **and** the backend (which also serves the
frontend) together, with one command.

**Requirements:** Docker Desktop installed and running.

```bash
# 1. Make sure you did Step 1 above (.env file with your GROQ_API_KEY)

# 2. Build and start everything
docker-compose up --build

# 3. Open your browser to:
http://localhost:8000
```

That's the whole app — register an account, upload a document, and start
asking questions.

To stop it: `Ctrl+C`, then `docker-compose down`
To wipe the database and start fresh: `docker-compose down -v`

---

## 5. Running the project without Docker (fully manual)

Useful if Docker isn't available to you, or you want to see each piece run.

### 5.1 Install PostgreSQL locally
Install Postgres, then create the database and user:
```sql
CREATE USER rag_user WITH PASSWORD 'rag_password';
CREATE DATABASE rag_db OWNER rag_user;
```

### 5.2 Set up a Python virtual environment
```bash
cd rag-ai-assistant
python3 -m venv venv
source venv/bin/activate      # on Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 5.3 Edit `.env`
Make sure `DATABASE_URL` points at `localhost` instead of `postgres`:
```
DATABASE_URL=postgresql://rag_user:rag_password@localhost:5432/rag_db
```

### 5.4 Run the server
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 5.5 Open the app
Go to **http://localhost:8000** in your browser. The frontend, backend and
API all run from this one URL — no separate frontend server needed.

---

## 6. Using the app

1. **Create an account** on the first screen (Create account tab).
2. You'll land on the dashboard. **Drag a PDF/DOCX/TXT file** onto the
   upload box on the left, or click "Browse files".
3. The document shows **"Processing…"** while it's being read, chunked and
   embedded. This takes a few seconds to a minute depending on file size
   (the first upload ever is slower — it downloads the embedding model
   once, then it's cached).
4. Once it says **"Ready"**, type a question in the chat box at the
   bottom and hit **Ask**.
5. The answer will cite which document(s) it used — hover over the small
   source tags under the answer to preview the exact passage.
6. Use the dropdown at the top-right of the chat to restrict a question to
   just one document, or leave it on "All documents".
7. Click the **✕** on any document in the sidebar to delete it (this also
   removes its data from the vector database).

---

## 7. Troubleshooting — "chat / upload isn't working"

Since you mentioned this was a problem before, here's exactly how to debug it:

**"Processing" never turns into "Ready" / turns into "Failed"**
- Click the document — if it says "Failed", the red text under it tells
  you exactly why (e.g. unreadable/scanned PDF, or embedding model
  couldn't download).
- Check the terminal running `uvicorn` (or `docker-compose logs backend`)
  — every step of processing is logged there.
- Most common cause: no internet access the very first time (the
  embedding model needs to download once from the internet, then it's
  cached locally forever).

**Chat says "Failed to get a response from the LLM"**
- This means `GROQ_API_KEY` is missing or wrong in `.env`.
- Double check there are no extra spaces or quotes around the key in `.env`.
- Restart the server after editing `.env` (env files are only read on startup).

**Chat answers "I couldn't find that in the uploaded documents"**
- This is correct behavior if your question isn't actually covered by the
  document, or if the document hasn't finished processing yet (still
  "Processing…"). Wait for "Ready" before asking.

**401 / keeps logging me out**
- Your `SECRET_KEY` changed between restarts (e.g. you regenerated it) —
  old tokens become invalid. Just log in again.

**"relation does not exist" / database errors**
- Usually means PostgreSQL isn't reachable at the `DATABASE_URL` you set.
  Check the host/port/username/password match what you set up.

---

## 8. Switching the LLM later (optional)

Everything LLM-related is isolated in **one file**:
`app/services/llm_service.py`. If you ever want to switch from Groq to
another provider, that's the only file you need to change — the rest of
the app (chunking, embeddings, retrieval, chat history) stays exactly the
same. You can also change the Groq model itself just by editing
`GROQ_MODEL` in `.env` (see https://console.groq.com/docs/models for the
current list of free models).

---

## 9. Deploying it for real (so it's not just on your laptop)

A simple, free-tier-friendly option is **Render**:

1. Push this project to a GitHub repository.
2. On [render.com](https://render.com), create a **PostgreSQL** instance
   (free tier) — copy its "Internal Database URL".
3. Create a **Web Service**, pointing at your GitHub repo, with:
   - Build command: `pip install -r requirements.txt`
   - Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
4. In the Web Service's **Environment** settings, add all the variables
   from your `.env` file — using the Render Postgres URL for
   `DATABASE_URL`, and your real `GROQ_API_KEY` and `SECRET_KEY`.
5. Deploy. Render gives you a public URL — that's your whole app, frontend
   included, live on the internet.

(Railway and Fly.io work the same way — create a Postgres add-on, deploy
the repo, set the same environment variables.)

**Important for production:** `ChromaDB` and uploaded files are stored on
disk (`chroma_db/` and `app/uploads/`). On most free hosting platforms this
disk is **not permanent** — it resets on redeploy. For a serious production
deployment, use a persistent disk (Render offers this) or swap ChromaDB for
a hosted vector database like Pinecone or Qdrant Cloud (only
`app/services/vector_store.py` would need to change).

---

## 10. Quick concept recap (for beginners)

- **RAG** stands for **Retrieval Augmented Generation**: instead of the AI
  answering purely from what it was trained on, we first *retrieve* the
  most relevant pieces of your own documents, then *generate* an answer
  using those pieces as context. This is why the AI can answer questions
  about a document it has never seen before, and why it can cite sources.
- **Embedding**: a way of turning text into a list of numbers such that
  texts with similar meaning end up with similar numbers. This is what
  lets us search "by meaning" instead of exact keyword matching.
- **Chunking**: documents are usually too long to hand to the AI all at
  once, so we split them into smaller overlapping pieces first, and only
  retrieve the few pieces that are actually relevant to a given question.
- **JWT (JSON Web Token)**: a signed piece of text your browser stores
  after login and sends with every request, so the server knows who you
  are without you having to log in again on every page.

Good luck — and if something in this project ever confuses you, the code
is deliberately kept simple and commented so you can open the relevant
file in `app/services/` and read exactly what it does.
