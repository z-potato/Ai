import json
from pathlib import Path
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from unittest.mock import patch

import jarvis as j


class AssistantTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.paths = patch.multiple(j, DATA=root / 'data', WORK=root / 'workspace')
        self.paths.start()
        j.init()
        self.chat = {'id': 'test', 'title': '测试', 'messages': [{'role': 'user', 'content': '测试'}], 'pending': None}

    def tearDown(self):
        self.paths.stop()
        self.temp.cleanup()

    def proposal(self, name, args):
        return {'role': 'assistant', 'content': '', 'tool_calls': [
            {'id': 'call1', 'type': 'function', 'function': {'name': name, 'arguments': json.dumps(args)}}]}

    def test_path_escape_and_invalid_tool(self):
        for path in ['../jarvis.py', r'C:\Windows\win.ini', '/etc/passwd', r'\\server\file', 'secret:stream', '.env']:
            with self.subTest(path=path), self.assertRaises(ValueError):
                j.safe_path(path)
        with self.assertRaises(ValueError):
            j.run_tool('launch_app', {'app': 'powershell'})

    def test_approval_rejection_and_restart(self):
        proposal = self.proposal('write_file', {'path': '笔记.txt', 'content': '你好'})
        with patch.object(j, 'model_reply', return_value=proposal):
            j.advance(self.chat)
        self.assertFalse((j.WORK / '笔记.txt').exists())
        resumed = j.get_chat('test')
        self.assertIsNotNone(resumed['pending'])
        j.execute_pending(resumed, False)
        self.assertFalse((j.WORK / '笔记.txt').exists())
        self.assertTrue(json.loads(resumed['messages'][-1]['content'])['cancelled'])

    def test_approved_write_and_stale_file(self):
        proposal = self.proposal('write_file', {'path': '笔记.txt', 'content': '你好'})
        with patch.object(j, 'model_reply', return_value=proposal):
            j.advance(self.chat)
        j.execute_pending(self.chat, True)
        self.assertEqual((j.WORK / '笔记.txt').read_text('utf-8'), '你好')
        self.chat['messages'] = [{'role': 'user', 'content': '改写'}]
        with patch.object(j, 'model_reply', return_value=proposal):
            j.advance(self.chat)
        (j.WORK / '笔记.txt').write_text('外部改动', encoding='utf-8')
        j.execute_pending(self.chat, True)
        self.assertEqual((j.WORK / '笔记.txt').read_text('utf-8'), '外部改动')
        self.assertIn('error', json.loads(self.chat['messages'][-1]['content']))

    def test_memory_persistence_and_forget(self):
        j.run_tool('remember', {'key': '语言', 'value': '中文'})
        self.assertEqual(j.run_tool('recall', {}), {'语言': '中文'})
        j.run_tool('forget', {'key': '语言'})
        self.assertEqual(j.run_tool('recall', {}), {})

    def test_context_keeps_complete_turns(self):
        msgs = [{'role': 'user', 'content': '旧消息'*100}, {'role': 'assistant', 'content': '旧回复'},
                {'role': 'user', 'content': '新消息'}, {'role': 'assistant', 'content': '', 'tool_calls': []},
                {'role': 'tool', 'content': '工具结果'}]
        self.assertEqual(j.recent_context(msgs, 250), msgs[2:])

    def test_http_auth_and_stream(self):
        server = j.ThreadingHTTPServer(('127.0.0.1', 0), j.Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f'http://127.0.0.1:{server.server_port}'
        def request(path, body=None, token=j.TOKEN, origin=None):
            headers = {'X-Jarvis-Token': token, 'Content-Type': 'application/json'}
            if origin:
                headers['Origin'] = origin
            req = urllib.request.Request(base+path, json.dumps(body).encode() if body is not None else None, headers)
            return urllib.request.urlopen(req)
        try:
            with self.assertRaises(urllib.error.HTTPError) as err:
                request('/api/state', token='bad')
            self.assertEqual(err.exception.code, 403)
            with self.assertRaises(urllib.error.HTTPError):
                request('/api/new', {}, origin='https://other.example')
            with request('/api/new', {}) as response:
                chat = json.load(response)
            def model(messages, on_delta):
                on_delta('你好')
                on_delta('，中文流式测试。')
                return {'role': 'assistant', 'content': '你好，中文流式测试。'}
            with patch.object(j, 'model_reply', side_effect=model):
                with request('/api/message', {'id': chat['id'], 'content': '你好', 'stream': True}) as response:
                    events = [json.loads(line) for line in response]
            self.assertEqual([e['type'] for e in events], ['delta', 'delta', 'done'])
            self.assertEqual(j.get_chat(chat['id'])['messages'][-1]['content'], '你好，中文流式测试。')
        finally:
            server.shutdown()
            server.server_close()
            thread.join()


if __name__ == '__main__':
    unittest.main()
