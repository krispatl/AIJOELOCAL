# NEW MACHINE SETUP

This is the fastest clean setup path for **AI Joe** on a new Windows machine.

## What this package is

AI Joe now runs **fully local for chat + retrieval**:
- **Chat**: Ollama
- **Embeddings**: Ollama
- **Vector DB**: local Chroma
- **UI**: local React app
- **Optional only**: OpenAI for vector-store inventory/export attempts

That means the new machine does **not** need OpenAI to talk to AI Joe.

---

## 1) Install prerequisites

Install these first:

### Required
1. **Python 3.11+**
   - https://www.python.org/downloads/
2. **Node.js 20+**
   - https://nodejs.org/
3. **Ollama**
   - https://ollama.com/download

### Optional
4. **OpenClaw**
   - only needed if you want the OpenClaw agent workspace part
   - install with:
   ```powershell
   npm install -g openclaw
   ```

---

## 2) Unzip the folder

Put the `AI joe` folder anywhere you want, for example:

```text
C:\Users\YOURNAME\Desktop\AI joe
```

---

## 3) Run the installer

Open PowerShell in the `AI joe` folder and run:

```powershell
.\scripts\install_windows.ps1
```

That will:
- create the backend Python virtualenv
- install backend dependencies
- install frontend dependencies
- pull the Ollama embedding model
- create `.env` from `.env.example` if needed

---

## 4) Put Joe's source documents in the drop folder

Put the real Joe documents here:

```text
backend\data\knowledge\dropbox\
```

You can copy in files like:
- `.txt`
- `.md`
- `.json`
- `.jsonl`
- `.csv`
- `.tsv`
- `.html`
- `.xml`
- `.pdf`
- `.docx`

Tip: you can create subfolders inside `dropbox` and AI Joe will scan them too.

---

## 5) Ingest the documents

Run this:

```powershell
.\scripts\ingest_dropbox_windows.ps1
```

That will:
- verify the drop folder exists
- ingest the docs into local Chroma
- use Ollama embeddings

---

## 6) Start AI Joe

Run:

```powershell
.\scripts\run_windows.ps1
```

Then open:
- http://127.0.0.1:5173

---

## 7) Optional: OpenClaw workspace setup

If you want AI Joe as an OpenClaw agent package too:

1. run:
```powershell
openclaw onboard
```
2. choose your workspace
3. copy the files from:
```text
openclaw-workspace\
```
into that workspace

---

## Optional OpenAI usage

Only needed if you want to attempt OpenAI vector-store inventory/export.

If needed, edit `.env` and fill:

```env
OPENAI_API_KEY=
OPENAI_VECTOR_STORE_ID=
```

For normal local AI Joe use, you can leave those blank.

---

## If something breaks

### Ollama not running
Start Ollama and make sure this works:

```powershell
ollama list
```

### Backend dependencies missing
Run again:

```powershell
.\scripts\install_windows.ps1
```

### Docs were added but AI Joe doesn't know them yet
Run again:

```powershell
.\scripts\ingest_dropbox_windows.ps1
```

---

## Minimal happy path

If you want the short version:

```powershell
.\scripts\install_windows.ps1
# copy docs into backend\data\knowledge\dropbox\
.\scripts\ingest_dropbox_windows.ps1
.\scripts\run_windows.ps1
```
