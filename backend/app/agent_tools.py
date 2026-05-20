from pathlib import Path
from datetime import datetime
import httpx

SAFE_NOTES_DIR = Path('./data/notes')
SAFE_NOTES_DIR.mkdir(parents=True, exist_ok=True)


def _safe_note_path(name: str) -> Path:
    safe = ''.join(c for c in name if c.isalnum() or c in ('-', '_', '.')).strip('.')
    if not safe:
        safe = 'note.txt'
    return SAFE_NOTES_DIR / safe


def run_action(action: str, payload: dict):
    action = (action or '').strip().lower()

    if action == 'time_now':
        return {'ok': True, 'result': datetime.now().isoformat()}

    if action == 'fetch_url':
        url = (payload or {}).get('url', '')
        if not (url.startswith('http://') or url.startswith('https://')):
            return {'ok': False, 'error': 'url must start with http:// or https://'}
        r = httpx.get(url, timeout=20)
        text = r.text[:6000]
        return {'ok': True, 'result': {'status': r.status_code, 'snippet': text}}

    if action == 'write_note':
        name = (payload or {}).get('name', 'note.txt')
        content = (payload or {}).get('content', '')
        p = _safe_note_path(name)
        p.write_text(content, encoding='utf-8')
        return {'ok': True, 'result': f'Wrote {p.name}'}

    if action == 'read_note':
        name = (payload or {}).get('name', 'note.txt')
        p = _safe_note_path(name)
        if not p.exists():
            return {'ok': False, 'error': f'{p.name} not found'}
        return {'ok': True, 'result': p.read_text(encoding='utf-8')[:10000]}

    return {
        'ok': False,
        'error': 'Unknown action. Allowed: time_now, fetch_url, write_note, read_note'
    }
