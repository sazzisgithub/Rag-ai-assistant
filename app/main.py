"""
Entry point of the backend. This is what uvicorn runs.

It:
1. Creates the database tables if they don't exist yet.
2. Registers all API routes (auth, upload, documents, chat, history).
3. Serves the plain HTML/CSS/JS frontend from the /frontend folder.
"""

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.database import Base, engine
from app.api import auth, upload, documents, chat, history
from app.utils.logger import logger

# Create all tables (users, documents, chat_messages) if they don't exist
Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI Knowledge Assistant (Enterprise RAG)")

# Allow the frontend (served from anywhere) to call the API.
# For a real production app you'd restrict this to your actual domain.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---- API routes ----
app.include_router(auth.router)
app.include_router(upload.router)
app.include_router(documents.router)
app.include_router(chat.router)
app.include_router(history.router)


@app.get("/api/health")
def health_check():
    return {"status": "ok"}


# ---- Serve the frontend (plain HTML/CSS/JS, no framework) ----
# Mounted at "/" (not "/static") because index.html/dashboard.html use
# relative paths like "css/style.css" and "js/api.js". Because this is
# added AFTER the API routes above, requests to /api/... are still
# matched by those routes first - this mount only catches everything
# else (index.html, dashboard.html, css/, js/).
FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")

if os.path.isdir(FRONTEND_DIR):
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")


@app.on_event("startup")
def on_startup():
    logger.info("AI Knowledge Assistant backend started.")
