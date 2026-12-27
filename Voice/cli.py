"""CLI usable from any directory: python D:\\Ai\\Voice\\cli.py --help."""
import argparse
import json
from pathlib import Path
import sys

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from Voice import status, synthesize, transcribe


def main():
    parser = argparse.ArgumentParser(description='可复用的语音识别与合成')
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('status')
    recognize = commands.add_parser('transcribe')
    recognize.add_argument('audio', type=Path)
    speak = commands.add_parser('speak')
    source = speak.add_mutually_exclusive_group(required=True)
    source.add_argument('--text')
    source.add_argument('--text-file', type=Path)
    speak.add_argument('--out', type=Path, required=True)
    speak.add_argument('--rate', type=int)
    speak.add_argument('--pitch', type=int)
    service = commands.add_parser('serve')
    service.add_argument('--port', type=int, default=8766)
    args = parser.parse_args()
    try:
        if args.command == 'serve':
            from Voice.service import serve
            return serve(args.port)
        if args.command == 'status':
            result = status()
        elif args.command == 'transcribe':
            from Voice.asr import MAX_BYTES
            if args.audio.stat().st_size > MAX_BYTES:
                raise ValueError('音频不能超过8MB。')
            result = transcribe(args.audio.read_bytes())
        else:
            text = args.text if args.text is not None else args.text_file.read_text('utf-8-sig')
            audio = synthesize(text, rate=args.rate, pitch=args.pitch)
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_bytes(audio)
            result = {'file': str(args.out.resolve()), 'bytes': len(audio)}
        print(json.dumps(result, ensure_ascii=True))
    except Exception as exc:
        # Avoid unfiltered dependency tracebacks that could contain request headers.
        print(json.dumps({'error': str(exc) if isinstance(exc, ValueError) else type(exc).__name__}, ensure_ascii=True), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
