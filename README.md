# AI Joe - OpenClaw-ready Digital Twin Package

AI Joe is a shareable digital-twin package built around:
- a local **Ollama-powered** embedding/retrieval stack
- an export pipeline for **OpenAI vector store source documents**
- a local **FastAPI + React** app for chat, ingest, and avatar UI
- a starter **OpenClaw workspace** you can copy onto another machine

---

## What this package now does

1. **Exports original files from an OpenAI vector store**
   - Lists all files in a vector store
   - Downloads the original uploaded files
   - Saves them locally with a `manifest.json`

2. **Builds a local knowledge base**
   - Reads `.txt`, `.md`, `.json`, `.jsonl`, `.csv`, `.tsv`, `.html`, `.xml`, `.pdf`, and `.docx`
   - Chunks them
   - Stores them in local Chroma
   - Uses **Ollama** for embeddings (default: `nomic-embed-text`)

3. **Runs locally and is shareable**
   - clear install scripts
   - `.env.example` with all needed settings
   - `openclaw-workspace/` folder for OpenClaw setup on another machine

---

# Folder layout

```text
AI joe/
├─ backend/
│  ├─ app/
│  ├─ data/
│  │  ├─ chroma/
│  │  ├─ knowledge/
│  │  └─ persona/
│  └─ requirements.txt
├─ frontend/
├─ openclaw-workspace/
├─ scripts/
│  ├─ install_windows.ps1
│  ├─ run_windows.ps1
│  ├─ export_openai_vector_store.py
│  └─ export_vector_store_windows.ps1
├─ .env.example
└─ README.md
```

---

# VERY CLEAR INSTALL INSTRUCTIONS (Windows)

For the single clean handoff doc, see:
- `NEW MACHINE SETUP.md`

## Prerequisites

Install these first:

1. **Python 3.11+**
   - https://www.python.org/downloads/

2. **Node.js 20+**
   - https://nodejs.org/

3. **Ollama**
   - https://ollama.com/download

4. **OpenClaw** (if you want the OpenClaw agent side)
   - https://docs.openclaw.ai
   - typical install:
     ```powershell
     npm install -g openclaw
     ```

---

## One-click-ish install

Open PowerShell in the `AI joe` folder and run:

```powershell
.\scripts\install_windows.ps1
```

That script will:
- create the backend virtualenv
- install Python dependencies
- install frontend dependencies
- pull the Ollama embedding model `nomic-embed-text`
- create `.env` from `.env.example` if needed

---

## Configure environment

Edit `.env` and fill in what you need:

### Minimum recommended values for a fully local AI Joe

```env
RETRIEVAL_MODE=local
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_EMBED_MODEL=nomic-embed-text
OLLAMA_CHAT_MODEL=llama3:latest
OLLAMA_CHAT_TEMPERATURE=0.7
```

### Only needed for OpenAI vector-store listing/export

```env
OPENAI_API_KEY=your_openai_key_here
OPENAI_VECTOR_STORE_ID=vs_your_vector_store_id_here
```

Notes:
- `RETRIEVAL_MODE=local` is best for a shareable package
- AI Joe chat now runs through **Ollama**
- `OPENAI_API_KEY` is only needed if you want to **export** or inspect the OpenAI vector store
- Do **not** ship your real `.env` to other people

---

# Export the OpenAI vector store

## Recommended secure way

Set the API key only in your current shell:

```powershell
$env:OPENAI_API_KEY='YOUR_OPENAI_KEY'
```

Then run:

```powershell
.\scripts\export_vector_store_windows.ps1 -VectorStoreId vs_your_vector_store_id
```

What it does:
1. Lists files in the OpenAI vector store
2. Downloads the original source files
3. Saves them under:
   - `backend/data/knowledge/openai_vector_store/raw/`
4. Writes:
   - `backend/data/knowledge/openai_vector_store/manifest.json`
5. Immediately ingests those downloaded files into the local Chroma store

---

## Direct Python version

```powershell
$env:OPENAI_API_KEY='YOUR_OPENAI_KEY'
.\backend\.venv\Scripts\python.exe .\scripts\export_openai_vector_store.py --vector-store-id vs_your_vector_store_id
```

---

# Run AI Joe

```powershell
.\scripts\run_windows.ps1
```

Then open:
- Frontend: http://127.0.0.1:5173
- Backend: http://127.0.0.1:8000

Useful backend endpoints:
- `GET /api/health`
- `GET /api/config-sanity`
- `POST /api/knowledge/ingest`
- `POST /api/vector-store/export`

---

# OpenClaw setup for the shareable agent

This package includes:

```text
openclaw-workspace/
```

That folder is meant to become the user's OpenClaw workspace or be copied into one.

## Basic OpenClaw setup

1. Install OpenClaw
2. Run onboarding:

```powershell
openclaw onboard
```

3. Choose a workspace location
4. Copy the contents of `openclaw-workspace/` into that workspace
5. If you want Ollama with OpenClaw too, set it up during onboarding or later per docs

OpenClaw workspace docs:
- local docs: `docs/concepts/agent-workspace.md`
- online docs: https://docs.openclaw.ai/concepts/agent-workspace

Ollama provider docs:
- https://docs.openclaw.ai/providers/ollama

---

# Share with a friend

When packaging for someone else, share:
- the project folder
- the exported knowledge files (if you want them included)
- the `openclaw-workspace/` folder
- this README

Do **not** share:
- your real `.env`
- your real OpenAI API key
- your OpenClaw `~/.openclaw/` credentials/config

---

# Important limitation

This exports the **original uploaded files** from OpenAI vector store.

It does **not** export:
- OpenAI's internal embeddings
- OpenAI's ANN index
- chunk ranking internals
- hidden vector-store implementation details

So the portability path is:

```text
OpenAI vector store
-> export original files
-> download originals
-> ingest locally
-> embed with Ollama
-> search from local Chroma
```

That is the correct migration path for a shareable package.

---

# Current architecture

- **Chat model**: Ollama local chat
- **Local retrieval**: Chroma
- **Local embeddings**: Ollama (`nomic-embed-text`)
- **Remote retrieval**: optional OpenAI vector-store search
- **Frontend**: React + Vite
- **Backend**: FastAPI

This means the shareable AI Joe package can now run fully local for conversation + retrieval, while still optionally using OpenAI only for vector-store inventory/export attempts.
