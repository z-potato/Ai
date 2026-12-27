import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
import urllib.error
from email.message import Message
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('delegate', Path(__file__).with_name('delegate.py'))
d = importlib.util.module_from_spec(spec)
spec.loader.exec_module(d)


class DelegationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.task = self.root / 'task.json'
        self.value = {'title': 'test', 'objective': 'bounded task', 'acceptance_criteria': ['A', 'B'], 'context_files': []}
        self.write_task()

    def tearDown(self):
        self.temp.cleanup()

    def write_task(self):
        self.task.write_text(json.dumps(self.value), 'utf-8')

    def test_context_rejects_secret_and_escape(self):
        (self.root / '.env').write_text('private', 'utf-8')
        self.value['context_files'] = ['.env']
        self.write_task()
        with self.assertRaises(ValueError):
            d.read_task(self.task, self.root)
        self.value['context_files'] = []
        self.value['objective'] = 'sk-' + 'x' * 32
        self.write_task()
        with self.assertRaises(ValueError):
            d.read_task(self.task, self.root)
        self.value['objective'] = 'test'
        self.value['context_files'] = [str(self.root / 'task.json')]
        self.write_task()
        with self.assertRaises(ValueError):
            d.read_task(self.task, self.root)

    def test_artifacts_cannot_target_parent(self):
        result = {'summary': '', 'artifacts': [{'path': '../out.py', 'content': 'test'}], 'findings': [], 'suggested_checks': [], 'limitations': []}
        with self.assertRaises(ValueError):
            d.validate_response(result)

    def test_discipline_single_request_and_independent_acceptance(self):
        settings = {'model': 'deepseek-flash', 'endpoint': 'https://api.deepseek.com/chat/completions', 'max_tokens': 2048, 'timeout_seconds': 10}
        (self.root / 'assistant.json').write_text(json.dumps(settings), 'utf-8')
        (self.root / '助手纪律.md').write_text('DISCIPLINE_SENTINEL', 'utf-8')
        reply = {'summary': 'draft', 'artifacts': [], 'findings': [], 'suggested_checks': [], 'limitations': []}
        response = {'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps(reply)}}], 'usage': {'total_tokens': 1}}
        self.value['max_tokens'] = 100
        self.write_task()
        with patch.object(d, 'ROOT', self.root), patch.object(d, 'RUNS', self.root / 'runs'), patch.dict('os.environ', {'DEEPSEEK_API_KEY': 'test-only-key'}):
            with patch.object(d.urllib.request, 'urlopen', return_value=io.StringIO('\n\n' + json.dumps(response))) as api:
                result = d.assign(self.task, self.root)
            self.assertEqual(api.call_count, 1)
            sent = json.loads(api.call_args.args[0].data)
            self.assertIn('DISCIPLINE_SENTINEL', sent['messages'][0]['content'])
            self.assertEqual(sent['max_tokens'], 100)
            self.assertEqual(sent['thinking'], {'type': 'disabled'})
            self.assertEqual(sent['user_id'], 'codex-project-assistant')
            self.assertEqual(result['status'], 'awaiting_review')
            evidence = self.root / 'evidence.json'
            evidence.write_text(json.dumps({'checks': [{'criterion': 'A', 'passed': True, 'evidence': 'actual check'}]}), 'utf-8')
            with self.assertRaises(ValueError):
                d.review(result['task_id'], 'accepted', evidence)
            evidence.write_text(json.dumps({'checks': [{'criterion': c, 'passed': True, 'evidence': 'actual check'} for c in ['A', 'B']]}), 'utf-8')
            self.assertEqual(d.review(result['task_id'], 'accepted', evidence)['status'], 'accepted')

    def test_missing_discipline_never_calls_api(self):
        with patch.object(d, 'ROOT', self.root), patch.object(d, 'load_config', return_value={'max_tokens': 100}), patch.dict('os.environ', {'DEEPSEEK_API_KEY': 'test-only-key'}), patch.object(d.urllib.request, 'urlopen') as api:
            with self.assertRaises(FileNotFoundError):
                d.assign(self.task, self.root)
            api.assert_not_called()

    def test_full_input_budget_and_output_reservation(self):
        messages = [{'role': 'system', 'content': '中' * 100}, {'role': 'user', 'content': '任务'}]
        result = d.preflight(messages, 100, {'max_input_token_estimate': 32768})
        self.assertEqual(result['input_token_estimate'], 1024 + 306)
        with self.assertRaises(ValueError):
            d.preflight(messages, 100, {'max_input_token_estimate': 1024})
        with patch.object(d, 'SAFE_CONTEXT_TOKENS', 3000), self.assertRaises(ValueError):
            d.preflight(messages, 2048, {'max_input_token_estimate': 32768})
        with self.assertRaises(ValueError):
            d.preflight(messages, 393217, {'max_input_token_estimate': 32768})

    def test_local_slot_never_removes_an_existing_lock(self):
        runs = self.root / 'runs'
        runs.mkdir()
        with patch.object(d, 'RUNS', runs):
            with d.request_slot():
                with self.assertRaises(d.DeliveryError):
                    with d.request_slot():
                        pass
                self.assertTrue((runs / '.request.lock').exists())
            self.assertFalse((runs / '.request.lock').exists())
            with self.assertRaises(RuntimeError):
                with d.request_slot():
                    raise RuntimeError('failed request')
            self.assertFalse((runs / '.request.lock').exists())

    def test_blank_truncated_and_rate_limited_requests_do_not_retry(self):
        settings = {'model': 'deepseek-flash', 'endpoint': 'https://api.deepseek.com/chat/completions', 'max_tokens': 2048, 'timeout_seconds': 10}
        (self.root / 'assistant.json').write_text(json.dumps(settings), 'utf-8')
        (self.root / '助手纪律.md').write_text('DISCIPLINE', 'utf-8')
        headers = Message()
        headers['Retry-After'] = '30'
        cases = [('   \n ', 'stop', 'blank_json_output'), ('{', 'length', 'truncated_output'), (None, None, 'HTTP 429')]
        with patch.object(d, 'ROOT', self.root), patch.object(d, 'RUNS', self.root / 'runs'), patch.dict('os.environ', {'DEEPSEEK_API_KEY': 'test-only-key'}):
            for content, finish, reason in cases:
                with self.subTest(reason=reason):
                    if content is None:
                        api_patch = patch.object(d.urllib.request, 'urlopen', side_effect=urllib.error.HTTPError('https://api.deepseek.com/chat/completions', 429, 'busy', headers, None))
                    else:
                        body = {'choices': [{'finish_reason': finish, 'message': {'content': content}}], 'usage': {'total_tokens': 2}}
                        api_patch = patch.object(d.urllib.request, 'urlopen', return_value=io.StringIO(json.dumps(body)))
                    before = set((self.root / 'runs').iterdir()) if (self.root / 'runs').exists() else set()
                    with api_patch as api, self.assertRaises(ValueError):
                        d.assign(self.task, self.root)
                    self.assertEqual(api.call_count, 1)
                    new = set((self.root / 'runs').iterdir()) - before
                    self.assertEqual(len(new), 1)
                    folder = new.pop()
                    state = json.loads((folder / 'state.json').read_text('utf-8'))
                    self.assertEqual(state['error'], reason)
                    self.assertEqual(state['status'], 'failed')
                    self.assertFalse((folder / 'response.json').exists())
                    if reason == 'HTTP 429':
                        self.assertEqual(state['retry_after'], '30')


if __name__ == '__main__':
    unittest.main()
