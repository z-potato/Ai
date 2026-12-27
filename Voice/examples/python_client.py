"""Direct package use, without importing or starting Jarvis."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from Voice import synthesize, transcribe


if __name__ == '__main__':
    print('Example functions are ready. Import this file or call Voice directly.')
    # result = transcribe(Path('input.wav').read_bytes())
    # Path('reply.mp3').write_bytes(synthesize('你好', rate=20, pitch=2))
