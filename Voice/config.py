"""Load only this package's configuration, independent of the caller's directory."""
import os
from pathlib import Path
import secrets

ROOT = Path(__file__).resolve().parent


def load():
    path = ROOT / '.env'
    if path.is_file():
        for line in path.read_text('utf-8-sig').splitlines():
            if not line.strip() or line.lstrip().startswith('#') or '=' not in line:
                continue
            name, value = line.split('=', 1)
            name = name.strip()
            if name.startswith(('VOLC_', 'VOICE_', 'JARVIS_ASR_', 'JARVIS_TTS_')):
                os.environ.setdefault(name, value.strip().strip('"').strip("'"))


def api_token():
    value = os.getenv('VOICE_API_TOKEN', '')
    if value:
        return value
    path = ROOT / 'data' / 'api.token'
    path.parent.mkdir(exist_ok=True)
    try:
        with path.open('x', encoding='utf-8') as stream:
            stream.write(secrets.token_urlsafe(32))
    except FileExistsError:
        pass
    return path.read_text('utf-8').strip()


load()
