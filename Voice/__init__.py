"""Reusable speech API: transcribe(audio_bytes), synthesize(text), status()."""
from . import config
from .asr import transcribe
from .volc import synthesize


def status():
    import os
    from . import asr, volc
    return {'asr': asr.status(), 'tts': {'provider': os.getenv('JARVIS_TTS_PROVIDER', 'browser'),
            'ready': volc.configured(), 'speaker': os.getenv('VOLC_TTS_SPEAKER', ''),
            'rate': int(os.getenv('VOLC_TTS_RATE', '20')), 'pitch': int(os.getenv('VOLC_TTS_PITCH', '2'))}}


__all__ = ['transcribe', 'synthesize', 'status']
