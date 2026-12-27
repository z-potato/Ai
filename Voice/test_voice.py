import gzip
import io
import json
import struct
import threading
import unittest
import urllib.error
import urllib.request
import wave
from unittest.mock import patch

import jarvis
from Voice import asr as voice_asr
from Voice import volc as voice_volc


def wav(seconds=1):
    output = io.BytesIO()
    with wave.open(output, 'wb') as stream:
        stream.setnchannels(1)
        stream.setsampwidth(2)
        stream.setframerate(16000)
        stream.writeframes(b'\0\0' * int(16000 * seconds))
    return output.getvalue()


class VoiceTests(unittest.TestCase):
    def test_decoder_and_duration_limit(self):
        self.assertEqual(len(voice_asr.decode_audio(wav())), 16000)
        for content in [b'', b'not audio', wav(61)]:
            with self.subTest(length=len(content)), self.assertRaises(ValueError):
                voice_asr.decode_audio(content)

    def test_binary_protocol_final_sequence(self):
        body = gzip.compress(json.dumps({'result': {'text': '你好'}}).encode())
        packet = bytes([0x11, 0x93, 0x11, 0]) + struct.pack('>iI', -2, len(body)) + body
        result, final = voice_volc.parse_packet(packet)
        self.assertTrue(final)
        self.assertEqual(result['result']['text'], '你好')
        outgoing = voice_volc.packet(b'test', audio=True, last=True)
        self.assertEqual(outgoing[1], 0x22)
        self.assertEqual(gzip.decompress(outgoing[8:]), b'test')

    def test_cloud_route_does_not_load_local_model(self):
        with patch.dict('os.environ', {'JARVIS_ASR_PROVIDER': 'volc'}), patch.object(voice_volc, 'transcribe', return_value='你好') as recognize:
            result = voice_asr.transcribe(wav())
        self.assertFalse(result['local'])
        self.assertEqual(result['text'], '你好')
        self.assertEqual(len(recognize.call_args.args[0]), 32000)

    def test_synthesis_validation(self):
        for args in [('', None, None), ('text', 101, 0), ('text', 0, 13), ('text', True, 0)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                voice_volc.synthesize(*args)

    def test_authenticated_audio_endpoint(self):
        server = jarvis.ThreadingHTTPServer(('127.0.0.1', 0), jarvis.Handler)
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        base = f'http://127.0.0.1:{server.server_port}'
        def request(path, payload, token=jarvis.TOKEN, mime='audio/wav'):
            return urllib.request.urlopen(urllib.request.Request(base + path, payload,
                {'Content-Type': mime, 'X-Jarvis-Token': token}))
        try:
            with self.assertRaises(urllib.error.HTTPError) as rejected:
                request('/api/transcribe', wav(), token='wrong')
            self.assertEqual(rejected.exception.code, 403)
            with self.assertRaises(urllib.error.HTTPError) as rejected:
                request('/api/transcribe', b'{}', mime='application/json')
            self.assertEqual(rejected.exception.code, 415)
            with patch.object(voice_asr, 'transcribe', return_value={'text': '你好', 'local': False}):
                with request('/api/transcribe', wav()) as response:
                    self.assertEqual(json.load(response)['text'], '你好')
            with patch.object(voice_volc, 'synthesize', return_value=b'mp3-bytes'):
                with request('/api/speak', json.dumps({'text': '你好'}).encode(), mime='application/json') as response:
                    self.assertEqual(response.headers['Content-Type'], 'audio/mpeg')
                    self.assertEqual(response.read(), b'mp3-bytes')
        finally:
            server.shutdown()
            server.server_close()
            worker.join()


if __name__ == '__main__':
    unittest.main()
