from __future__ import annotations

import httpx

from .config import settings
from .persona_loader import load_persona_prompt, load_profile
from .retrieval import retrieve_hybrid


def build_system_prompt():
    persona = load_persona_prompt()
    profile = load_profile()
    profile_bits = "\n".join([f"- {k}: {v}" for k, v in profile.items()])
    return (
        f"{persona}\n\n"
        "Stay in character while remaining safe and honest.\n"
        "Use retrieved knowledge when relevant and cite source filenames.\n"
        f"Profile:\n{profile_bits}"
    )


def _ollama_chat(messages):
    payload = {
        "model": settings.OLLAMA_CHAT_MODEL,
        "messages": messages,
        "stream": False,
        "options": {
            "temperature": settings.OLLAMA_CHAT_TEMPERATURE,
        },
    }
    with httpx.Client(timeout=180) as client:
        r = client.post(f"{settings.OLLAMA_BASE_URL}/api/chat", json=payload)
        r.raise_for_status()
        data = r.json()
        return (data.get("message") or {}).get("content", "")


def chat(message, history, retrieval_mode=None):
    retrieved = retrieve_hybrid(message, mode=retrieval_mode)
    context_blocks = []
    citations = []
    for doc, src in retrieved:
        context_blocks.append(f"[Source: {src}]\n{doc}")
        citations.append(src)

    user_with_context = message
    if context_blocks:
        user_with_context += "\n\nKnowledge Context:\n" + "\n\n".join(context_blocks)

    messages = [{"role": "system", "content": build_system_prompt()}]
    messages += history[-12:]
    messages.append({"role": "user", "content": user_with_context})

    text = _ollama_chat(messages)
    return text, sorted(list(set(citations)))
