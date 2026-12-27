"""Chinese speech recognition with explicit Volcengine or local provider selection."""
import importlib.util
import io
import os
from pathlib import Path
import threading
import time

MAX_BYTES = 8 * 1024 * 1024
MAX_SECONDS = 60
MODEL_DIR = Path(os.getenv('JARVIS_ASR_MODEL_DIR', str(Path(__file__).resolve().parent / 'models' / 'asr-small')))
_model = None
_lock = threading.Lock()


def status():
    if os.getenv('JARVIS_ASR_PROVIDER', 'local') == 'volc':
        from . import volc as voice_volc
        return {'engine': 'volc', 'model': '豆包语音识别2.0', 'local': False,
                'ready': voice_volc.configured(), 'max_seconds': MAX_SECONDS}
    installed = importlib.util.find_spec('faster_whisper') is not None
    files = all((MODEL_DIR / name).is_file() for name in ('model.bin', 'config.json', 'tokenizer.json'))
    return {'engine': 'faster-whisper', 'model': 'small', 'local': True, 'installed': installed,
            'ready': installed and files, 'loaded': _model is not None, 'max_seconds': MAX_SECONDS}


def decode_audio(data):
    if not data or len(data) > MAX_BYTES:
        raise ValueError('音频不能为空，大小不能超过8MB。')
    import av
    import numpy as np
    chunks = []
    elapsed = 0.0
    try:
        # Do not let a supplied playlist reference network URLs or local files.
        with av.open(io.BytesIO(data), options={'protocol_whitelist': 'pipe,cache'}) as container:
            if not container.streams.audio:
                raise ValueError('文件中没有音轨。')
            resampler = av.AudioResampler(format='s16', layout='mono', rate=16000)
            for frame in container.decode(audio=0):
                elapsed += frame.samples / frame.sample_rate
                if elapsed > MAX_SECONDS + 0.05:
                    raise ValueError('每段语音最长60秒，请分段说话。')
                for converted in resampler.resample(frame):
                    chunks.append(converted.to_ndarray().reshape(-1))
            for converted in resampler.resample(None):
                chunks.append(converted.to_ndarray().reshape(-1))
    except ValueError:
        raise
    except Exception:
        raise ValueError('无法读取音频，请使用 WAV、WebM、MP3、M4A 或 OGG 音频。') from None
    if not chunks:
        raise ValueError('没有读取到音频内容。')
    audio = np.concatenate(chunks).astype(np.float32) / 32768.0
    if len(audio) > 16000 * MAX_SECONDS + 800:
        raise ValueError('每段语音最长60秒，请分段说话。')
    return audio


def transcribe(data):
    global _model
    started = time.monotonic()
    if os.getenv('JARVIS_ASR_PROVIDER', 'local') == 'volc':
        from . import volc as voice_volc
        audio = decode_audio(data)
        pcm = (audio * 32768.0).astype('<i2').tobytes()
        text = voice_volc.transcribe(pcm)
        return {'text': text, 'language': 'zh', 'local': False, 'provider': 'volc',
                'seconds': round(len(audio) / 16000, 2), 'elapsed_seconds': round(time.monotonic() - started, 2)}
    if not status()['ready']:
        raise ValueError('本地语音模型尚未准备好，请先运行 python -m Voice.setup_model；缺少组件时安装 Voice/requirements.txt。')
    with _lock:
        audio = decode_audio(data)
        if _model is None:
            from faster_whisper import WhisperModel
            _model = WhisperModel(str(MODEL_DIR), device='cpu', compute_type='int8', local_files_only=True,
                                  cpu_threads=min(8, os.cpu_count() or 4))
        segments, _ = _model.transcribe(audio, language='zh', beam_size=3, vad_filter=True,
                                       condition_on_previous_text=False)
        text = ''.join(segment.text for segment in segments).strip()
    return {'text': text, 'language': 'zh', 'local': True, 'seconds': round(len(audio) / 16000, 2),
            'elapsed_seconds': round(time.monotonic() - started, 2)}
