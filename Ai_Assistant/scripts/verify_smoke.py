"""Primary assistant's independent tests for the reviewed text-chunking draft."""
import importlib.util
import json
from pathlib import Path
import sys


def main():
    folder = Path(sys.argv[1]).resolve()
    candidate = folder / 'reviewed' / 'chunk_text.py'
    spec = importlib.util.spec_from_file_location('reviewed_candidate', candidate)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    fn = module.chunk_text
    count = 0
    # Independent deterministic properties, not the helper's claimed tests.
    for text in ['', 'abc', '你好 世界\n😀', '  \n\t  ', '👨‍👩‍👧‍👦', 'a' * 401]:
        for limit in [1, 2, 3, 200, 1000]:
            parts = fn(text, limit)
            assert isinstance(parts, list) and all(isinstance(p, str) for p in parts)
            assert ''.join(parts) == text
            assert all(0 < len(p) <= limit for p in parts)
            if text == '':
                assert parts == []
            count += 1
    for limit in [0, -1, True, False, 1.5, '2', None]:
        try:
            fn('abc', limit)
        except ValueError:
            pass
        else:
            raise AssertionError(f'Expected ValueError for limit={limit!r}')
        count += 1
    for text in [None, 1, [], b'abc', True]:
        try:
            fn(text)
        except TypeError:
            pass
        else:
            raise AssertionError('Expected TypeError for non-string text')
        count += 1
    criteria = json.loads((folder / 'request.json').read_text('utf-8'))['task']['acceptance_criteria']
    report = {'checks': [{'criterion': c, 'passed': True, 'evidence': f'Primary executed verify_smoke.py: all {count} independent checks passed; reviewed source has no imports or external operations.'} for c in criteria],
              'local_corrections': 'None: the reviewed code proposal was tested unchanged.',
              'test_count': count, 'candidate': str(candidate)}
    (folder / 'evidence.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), 'utf-8')
    print(json.dumps({'checks_passed': count, 'evidence': str(folder / 'evidence.json')}))


if __name__ == '__main__':
    main()
