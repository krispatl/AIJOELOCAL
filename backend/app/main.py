import logging
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse

from .agent import chat
from .agent_tools import run_action
from .avatar_experimental import job_store, router as avatar_experimental_router
from .config import settings
from .models import (
    ActionRequest,
    ActionResponse,
    ChatRequest,
    ChatResponse,
    IngestResponse,
    TTSRequest,
    VectorStoreExportRequest,
    VectorStoreExportResponse,
)
from .openai_vector_export import export_vector_store_files
from .tools import ingest_knowledge_folder

logger = logging.getLogger("ai_joe.backend")
logging.basicConfig(level=logging.INFO)


def build_sanity_status() -> dict:
    return {
        "openai": {
            "api_key_configured": bool(settings.OPENAI_API_KEY),
            "model": settings.OPENAI_MODEL,
            "base_url": settings.OPENAI_BASE_URL,
        },
        "chat": {
            "provider": "ollama",
            "model": settings.OLLAMA_CHAT_MODEL,
            "ollama_base_url": settings.OLLAMA_BASE_URL,
        },
        "tts": {
            "elevenlabs_api_key_configured": bool(settings.ELEVENLABS_API_KEY),
            "voice_id_configured": bool(settings.ELEVENLABS_VOICE_ID),
        },
        "retrieval": {
            "mode_default": settings.RETRIEVAL_MODE,
            "remote_vector_store_configured": bool(settings.OPENAI_VECTOR_STORE_ID),
            "local_top_k": settings.LOCAL_TOP_K,
            "remote_top_k": settings.REMOTE_TOP_K,
            "ollama_base_url": settings.OLLAMA_BASE_URL,
            "ollama_embed_model": settings.OLLAMA_EMBED_MODEL,
        },
        "features": {
            "experimental_portrait_mvp_enabled": settings.EXPERIMENTAL_PORTRAIT_MVP_ENABLED,
        },
        "paths": {
            "vector_db": str(settings.vector_db_path),
            "persona_prompt_exists": settings.persona_prompt_path.exists(),
            "persona_profile_exists": settings.persona_profile_path.exists(),
            "knowledge_exists": settings.knowledge_path.exists(),
        },
    }


@asynccontextmanager
async def lifespan(_: FastAPI):
    sanity = build_sanity_status()
    if not sanity["openai"]["api_key_configured"]:
        logger.warning("OPENAI_API_KEY is not configured. OpenAI export/remote retrieval may fail.")
    if not sanity["paths"]["persona_prompt_exists"]:
        logger.warning("Persona prompt file not found at %s", settings.persona_prompt_path)
    if not sanity["paths"]["persona_profile_exists"]:
        logger.warning("Persona profile file not found at %s", settings.persona_profile_path)

    settings.vector_db_path.mkdir(parents=True, exist_ok=True)
    settings.knowledge_path.mkdir(parents=True, exist_ok=True)
    if settings.EXPERIMENTAL_PORTRAIT_MVP_ENABLED:
        job_store.start_worker()
        logger.info("Experimental portrait avatar worker started")
    logger.info("Backend startup checks completed")
    yield
    job_store.stop_worker()


app = FastAPI(title="AI Joe Backend", version="0.3.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_: Request, exc: RequestValidationError):
    return JSONResponse(status_code=422, content={"error": "Invalid request", "details": exc.errors()})


@app.exception_handler(Exception)
async def generic_exception_handler(_: Request, exc: Exception):
    logger.exception("Unhandled server error")
    return JSONResponse(status_code=500, content={"error": str(exc) or "Internal server error"})


app.include_router(avatar_experimental_router)


@app.get("/api/health")
def health():
    return {"ok": True}


@app.get("/api/config-sanity")
def config_sanity():
    sanity = build_sanity_status()
    healthy = sanity["paths"]["persona_prompt_exists"]
    return {"ok": healthy, **sanity}


@app.post("/api/chat", response_model=ChatResponse)
def api_chat(req: ChatRequest):
    try:
        history = [m.model_dump() for m in req.history]
        reply, citations = chat(req.message, history, retrieval_mode=req.retrieval_mode)
        return ChatResponse(reply=reply, citations=citations)
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Chat failed")
        raise HTTPException(status_code=502, detail=f"Chat request failed: {exc}")


@app.post("/api/knowledge/ingest", response_model=IngestResponse)
def api_ingest():
    try:
        files, chunks = ingest_knowledge_folder(str(settings.knowledge_path))
        return IngestResponse(ingested_files=files, chunks=chunks)
    except Exception as exc:
        logger.exception("Knowledge ingest failed")
        raise HTTPException(status_code=500, detail=f"Ingest failed: {exc}")


@app.post("/api/vector-store/export", response_model=VectorStoreExportResponse)
def api_vector_store_export(req: VectorStoreExportRequest):
    if not settings.OPENAI_API_KEY:
        raise HTTPException(status_code=503, detail="OPENAI_API_KEY not configured")
    try:
        result = export_vector_store_files(
            vector_store_id=req.vector_store_id,
            output_dir=req.output_dir,
        )
        return VectorStoreExportResponse(**result)
    except Exception as exc:
        logger.exception("Vector store export failed")
        raise HTTPException(status_code=500, detail=f"Vector store export failed: {exc}")


@app.post("/api/agent/action", response_model=ActionResponse)
def api_agent_action(req: ActionRequest):
    try:
        out = run_action(req.action, req.payload)
        return ActionResponse(**out)
    except Exception as exc:
        logger.exception("Agent action failed")
        raise HTTPException(status_code=500, detail=f"Action failed: {exc}")


@app.post("/api/tts")
async def api_tts(req: TTSRequest):
    if not settings.ELEVENLABS_API_KEY:
        raise HTTPException(status_code=400, detail="ELEVENLABS_API_KEY not configured")
    voice_id = req.voice_id or settings.ELEVENLABS_VOICE_ID
    if not voice_id:
        raise HTTPException(status_code=400, detail="Voice ID missing")

    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}/stream"
    headers = {"xi-api-key": settings.ELEVENLABS_API_KEY, "Content-Type": "application/json"}
    payload = {"text": req.text, "model_id": "eleven_multilingual_v2"}

    try:
        async with httpx.AsyncClient(timeout=90) as client:
            r = await client.post(url, headers=headers, json=payload)
            if r.status_code >= 400:
                return JSONResponse(status_code=r.status_code, content={"error": r.text})
            return StreamingResponse(iter([r.content]), media_type="audio/mpeg")
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="TTS provider timed out")
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"TTS provider error: {exc}")
