"""Small API client for DP / Jarvis / other applications. No model credentials required."""
from pathlib import Path
import argparse
import json
import os
from urllib.request import Request, urlopen


class KnowledgeClient:
    def __init__(self, url='http://127.0.0.1:8770', token=None):
        self.url = url.rstrip('/')
        self.token = token or os.environ.get('KNOWLEDGE_API_TOKEN') or (
            Path(__file__).parent / 'data' / 'api_token.txt').read_text(encoding='utf-8').strip()

    def call(self, endpoint, data=None):
        request = Request(self.url + '/api/' + endpoint,
                          data=json.dumps(data, ensure_ascii=False).encode() if data is not None else None,
                          headers={'Authorization': 'Bearer ' + self.token, 'Content-Type': 'application/json'})
        with urlopen(request, timeout=3600 if endpoint == 'scan' else 30) as response:
            return json.load(response)

    def search(self, query, source_id=None, limit=8):
        return self.call('search', {'query': query, 'source_id': source_id, 'limit': limit})

    def context(self, query, source_id=None, limit=8):
        return self.call('context', {'query': query, 'source_id': source_id, 'limit': limit})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='知识服务调用工具')
    parser.add_argument('action', choices=['search', 'context', 'status', 'scan'])
    parser.add_argument('query', nargs='?', default='')
    parser.add_argument('--source')
    parser.add_argument('--url', default='http://127.0.0.1:8770')
    args = parser.parse_args()
    client = KnowledgeClient(args.url)
    result = (getattr(client, args.action)(args.query, args.source)
              if args.action in ('search', 'context') else client.call(args.action, {} if args.action == 'scan' else None))
    print(json.dumps(result, ensure_ascii=False, indent=2))
