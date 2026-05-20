import json
from .config import settings

def load_persona_prompt() -> str:
    p = settings.persona_prompt_path
    if not p.exists():
        return "You are AI Joe, a respectful digital twin assistant."
    return p.read_text(encoding="utf-8")

def load_profile() -> dict:
    p = settings.persona_profile_path
    if not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))
