"""Authenticated loopback-only speech service for other applications."""
import json
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import asr, config, status, synthesize, transcribe


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def send(self, code, body, mime='application/json; charset=utf-8'):
        raw = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(raw)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        self.wfile.write(raw)

    def authorized(self):
        hosts = {f'127.0.0.1:{self.server.server_port}', f'localhost:{self.server.server_port}'}
        if self.headers.get('Host') not in hosts:
            return False
        origin = self.headers.get('Origin')
        if origin and origin not in {f'http://{host}' for host in hosts}:
            return False
        return secrets.compare_digest(self.headers.get('Authorization', ''), 'Bearer ' + self.server.voice_token)

    def do_GET(self):
        if not self.authorized():
            return self.send(403, {'error': '本机语音服务鉴权失败。'})
        return self.send(200, status()) if self.path == '/v1/status' else self.send(404, {'error': '接口不存在。'})

    def do_POST(self):
        if not self.authorized():
            return self.send(403, {'error': '本机语音服务鉴权失败。'})
        if not self.server.voice_lock.acquire(blocking=False):
            return self.send(409, {'error': '语音服务正在处理请求，请稍后。'})
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if self.path == '/v1/transcribe':
                if not 0 < size <= asr.MAX_BYTES:
                    return self.send(413, {'error': '音频须为1字节到8MB，时长不超过60秒。'})
                if not self.headers.get('Content-Type', '').startswith(('audio/', 'video/webm', 'application/octet-stream')):
                    return self.send(415, {'error': '请使用音频 Content-Type。'})
                return self.send(200, transcribe(self.rfile.read(size)))
            if self.path == '/v1/speak':
                if not 0 < size <= 100_000:
                    return self.send(413, {'error': '请求大小超出范围。'})
                body = json.loads(self.rfile.read(size))
                if not isinstance(body, dict):
                    raise ValueError('请求必须是JSON对象。')
                return self.send(200, synthesize(body.get('text'), body.get('rate'), body.get('pitch')), 'audio/mpeg')
            self.send(404, {'error': '接口不存在。'})
        except (ValueError, TypeError):
            self.send(400, {'error': '语音请求失败，请检查输入、服务授权和网络。'})
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:
            self.send(500, {'error': '语音处理失败，请检查服务配置和网络。'})
        finally:
            self.server.voice_lock.release()


def make_server(port=8766, token=None):
    server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    server.voice_token = token or config.api_token()
    server.voice_lock = threading.Lock()
    return server


def serve(port=8766):
    server = make_server(port)
    print(f'Voice service: http://127.0.0.1:{server.server_port} (Bearer authentication required)', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
