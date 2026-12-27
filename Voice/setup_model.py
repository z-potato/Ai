"""Download a pinned faster-whisper model from its official Hugging Face repository."""
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parent
REPO = 'Systran/faster-whisper-small'
REVISION = '536b0662742c02347bc0e980a01041f333bce120'
TARGET = ROOT / 'models' / 'asr-small'


def main():
    TARGET.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(f'https://huggingface.co/api/models/{REPO}/revision/{REVISION}?blobs=true', timeout=30) as response:
        metadata = json.load(response)
    files = [x for x in metadata['siblings'] if x['rfilename'] in {'config.json', 'model.bin', 'tokenizer.json', 'preprocessor_config.json'} or x['rfilename'].startswith('vocabulary.')]
    for entry in files:
        name = entry['rfilename']
        target = TARGET / name
        if target.exists() and target.stat().st_size == entry['size']:
            content = target.read_bytes()
            digest = hashlib.sha256(content).hexdigest() if entry.get('lfs') else hashlib.sha1(f'blob {len(content)}\0'.encode() + content).hexdigest()
            expected = entry['lfs']['sha256'] if entry.get('lfs') else entry['blobId']
            if digest == expected:
                print(f'Verified {name}', flush=True)
                continue
        print(f'Downloading {name} ({entry["size"] / 1024 / 1024:.1f} MiB)', flush=True)
        partial = target.with_suffix(target.suffix + '.partial')
        digest = hashlib.sha256() if entry.get('lfs') else hashlib.sha1()
        if not entry.get('lfs'):
            digest.update(f'blob {entry["size"]}\0'.encode())
        with urllib.request.urlopen(f'https://huggingface.co/{REPO}/resolve/{REVISION}/{name}', timeout=45) as source, partial.open('wb') as output:
            while chunk := source.read(1024 * 1024):
                output.write(chunk)
                digest.update(chunk)
        expected = entry['lfs']['sha256'] if entry.get('lfs') else entry['blobId']
        if partial.stat().st_size != entry['size'] or digest.hexdigest() != expected:
            partial.unlink(missing_ok=True)
            raise RuntimeError(f'Download verification failed: {name}')
        partial.replace(target)
    (TARGET / 'source.json').write_text(json.dumps({'repository': REPO, 'revision': REVISION, 'files': files}, indent=2), 'utf-8')
    print('ASR_MODEL_READY', flush=True)


if __name__ == '__main__':
    main()
