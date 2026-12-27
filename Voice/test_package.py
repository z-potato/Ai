import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from unittest.mock import patch

from Voice import config
from Voice.service import make_server


class PackageTests(unittest.TestCase):
    def test_cli_loads_config_from_unrelated_directory(self):
        with tempfile.TemporaryDirectory() as cwd:
            result = subprocess.run([sys.executable, str(config.ROOT / 'cli.py'), 'status'],
                cwd=cwd, capture_output=True, text=True, check=True)
        data = json.loads(result.stdout)
        self.assertIn('asr', data)
        self.assertNotIn(os.getenv('VOLC_ACCESS_TOKEN', 'not-a-real-token'), result.stdout)

    def test_service_auth_and_routes(self):
        server = make_server(0, token='test-only-local-token')
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f'http://127.0.0.1:{server.server_port}'
        def request(path, body=None, token='test-only-local-token', mime='audio/wav', origin=None):
            headers = {'Authorization': 'Bearer ' + token, 'Content-Type': mime}
            if origin:
                headers['Origin'] = origin
            return urllib.request.urlopen(urllib.request.Request(base + path, body, headers))
        try:
            with self.assertRaises(urllib.error.HTTPError) as error:
                request('/v1/status', token='wrong')
            self.assertEqual(error.exception.code, 403)
            with self.assertRaises(urllib.error.HTTPError):
                request('/v1/status', origin='https://other.example')
            with request('/v1/status') as response:
                data = response.read().decode()
                self.assertNotIn(os.environ.get('VOLC_ACCESS_TOKEN', 'not-a-token'), data)
            with patch('Voice.service.transcribe', return_value={'text': '你好'}):
                with request('/v1/transcribe', b'audio-test') as response:
                    self.assertEqual(json.load(response)['text'], '你好')
            with patch('Voice.service.synthesize', return_value=b'audio-test'):
                with request('/v1/speak', json.dumps({'text': '你好'}).encode(), mime='application/json') as response:
                    self.assertEqual(response.read(), b'audio-test')
            with self.assertRaises(urllib.error.HTTPError) as error:
                request('/v1/transcribe', b'{}', mime='application/json')
            self.assertEqual(error.exception.code, 415)
        finally:
            server.shutdown()
            server.server_close()
            thread.join()


if __name__ == '__main__':
    unittest.main()
