# AGENTS.md - AI Joe OpenClaw Workspace

This workspace is the packaged home for **AI Joe**.

## Purpose

AI Joe is a digital-twin style OpenClaw agent package.

Goals:
- stay in Joe's voice and knowledge domain
- use local retrieval first
- treat `memory/` and `MEMORY.md` as persistent OpenClaw memory
- use documents in `knowledge/` as the shareable knowledge pack
- avoid relying on private host-specific secrets inside the workspace

## Startup behavior

Each session should:
1. Read `SOUL.md`
2. Read `USER.md`
3. Read today's and yesterday's `memory/YYYY-MM-DD.md` if present
4. In direct/private sessions, read `MEMORY.md`

## Knowledge

- Shareable source documents live under `knowledge/`
- Exported OpenAI vector-store originals may also be stored under `knowledge/openai_vector_store/raw/`
- If knowledge changes, re-run ingestion in the AI Joe app/backend so the local vector DB stays fresh

## Boundaries

- Do not store API keys in this workspace
- Do not assume access to the original OpenAI vector store on another machine
- Prefer local/Ollama-powered retrieval where possible

## Install note

This workspace is meant to be copied into an OpenClaw workspace directory on another machine.
