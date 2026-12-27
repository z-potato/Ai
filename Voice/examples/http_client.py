"""Standard-library HTTP client; other apps do not need provider credentials."""
import json
import os
import urllib.request

BASE = os.getenv('VOICE_SERVICE_URL', 'http://127.0.0.1:8766')


def request(path, body=None, mime='application/json'):
    # This token authenticates the local service, not the Volcengine account.
    token = os.environ['VOICE_API_TOKEN']
    req = urllib.request.Request(BASE + path, data=body,
        headers={'Authorization': 'Bearer ' + token, 'Content-Type': mime})
    with urllib.request.urlopen(req, timeout=90) as response:
        data = response.read()
        return json.loads(data) if response.headers.get_content_type() == 'application/json' else data


def transcribe(audio_bytes, mime='audio/wav'):
    return request('/v1/transcribe', audio_bytes, mime)


def speak(text, rate=20, pitch=2):
    return request('/v1/speak', json.dumps({'text': text, 'rate': rate, 'pitch': pitch}).encode())
