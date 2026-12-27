"""Volcengine ASR 2.0 and TTS 2.0 adapters. No credentials in responses or logs."""
import asyncio
import base64
import gzip
import json
import os
import struct
import urllib.error
import urllib.request
import uuid


def configured():
    return bool(os.getenv('VOLC_APP_ID') and os.getenv('VOLC_ACCESS_TOKEN'))


def headers(resource, tts=False):
    if not configured():
        raise ValueError('尚未配置火山语音 App ID 和 Access Token。')
    return {'X-Api-App-Id' if tts else 'X-Api-App-Key': os.environ['VOLC_APP_ID'],
            'X-Api-Access-Key': os.environ['VOLC_ACCESS_TOKEN'], 'X-Api-Resource-Id': resource,
            'X-Api-Request-Id': str(uuid.uuid4()), 'X-Api-Connect-Id': str(uuid.uuid4())}


def packet(data, audio=False, last=False):
    payload = gzip.compress(data)
    return bytes([0x11, (0x20 if audio else 0x10) | (2 if last else 0), 0x01 if audio else 0x11, 0]) + struct.pack('>I', len(payload)) + payload


def parse_packet(data):
    if not isinstance(data, bytes) or len(data) < 8:
        raise ValueError('火山语音返回了无效数据。')
    pos = (data[0] & 15) * 4
    kind, flags = data[1] >> 4, data[1] & 15
    if kind == 15:
        code = struct.unpack_from('>I', data, pos)[0]
        raise ValueError(f'火山语音识别失败，服务代码 {code}。请检查服务授权和资源配置。')
    sequence = None
    if flags & 1:
        sequence = struct.unpack_from('>i', data, pos)[0]
        pos += 4
    if len(data) < pos + 4:
        raise ValueError('火山语音返回的数据不完整。')
    size = struct.unpack_from('>I', data, pos)[0]
    payload = data[pos + 4:pos + 4 + size]
    if len(payload) != size:
        raise ValueError('火山语音返回的数据不完整。')
    if data[2] & 15 == 1:
        payload = gzip.decompress(payload)
    result = json.loads(payload) if payload else {}
    return result, bool(flags & 2) or (sequence is not None and sequence < 0)


async def _recognize(pcm):
    import websockets
    request = {'user': {'uid': 'jarvis-local'},
               'audio': {'format': 'pcm', 'codec': 'raw', 'rate': 16000, 'bits': 16, 'channel': 1, 'language': 'zh-CN'},
               'request': {'model_name': 'bigmodel', 'enable_itn': True, 'enable_punc': True, 'show_utterances': True}}
    resource = os.getenv('VOLC_ASR_RESOURCE_ID', 'volc.seedasr.sauc.duration')
    try:
        async with asyncio.timeout(50):
            async with websockets.connect('wss://openspeech.bytedance.com/api/v3/sauc/bigmodel_nostream',
                                          additional_headers=headers(resource), open_timeout=15, close_timeout=3,
                                          max_size=4 * 1024 * 1024) as ws:
                await ws.send(packet(json.dumps(request).encode()))
                async def receive():
                    text = ''
                    async for raw in ws:
                        result, final = parse_packet(raw)
                        body = result.get('result', {})
                        if isinstance(body, list):
                            body = body[0] if body else {}
                        if body.get('text') is not None:
                            text = body['text']
                        if final:
                            return text
                    raise ValueError('火山语音连接提前结束，未收到最终结果。')
                receiver = asyncio.create_task(receive())
                try:
                    for start in range(0, len(pcm), 6400):
                        last = start + 6400 >= len(pcm)
                        await ws.send(packet(pcm[start:start + 6400], audio=True, last=last))
                        if receiver.done():
                            break
                        await asyncio.sleep(0.01)
                    return await receiver
                finally:
                    if not receiver.done():
                        receiver.cancel()
                        await asyncio.gather(receiver, return_exceptions=True)
    except ValueError:
        raise
    except Exception as exc:
        response = getattr(exc, 'response', None)
        code = getattr(response, 'status_code', None)
        if code:
            raise ValueError(f'火山语音识别连接返回 HTTP {code}，请检查 App ID、Token 和服务授权。') from None
        raise ValueError('火山语音识别连接失败或超时，请检查网络。') from None


def transcribe(pcm):
    return asyncio.run(_recognize(pcm))


def synthesize(text, rate=None, pitch=None):
    if not isinstance(text, str) or not text.strip() or len(text) > 1500:
        raise ValueError('每次朗读须为1到1500字符。')
    rate = int(os.getenv('VOLC_TTS_RATE', '20')) if rate is None else rate
    pitch = int(os.getenv('VOLC_TTS_PITCH', '2')) if pitch is None else pitch
    if type(rate) is not int or not -50 <= rate <= 100 or type(pitch) is not int or not -12 <= pitch <= 12:
        raise ValueError('语速或音调超出范围。')
    resource = os.getenv('VOLC_TTS_RESOURCE_ID', 'seed-tts-2.0')
    payload = {'user': {'uid': 'jarvis-local'}, 'req_params': {
        'text': text, 'speaker': os.getenv('VOLC_TTS_SPEAKER', 'zh_female_xiaohe_uranus_bigtts'),
        'audio_params': {'format': 'mp3', 'sample_rate': 24000, 'speech_rate': rate},
        'additions': json.dumps({'post_process': {'pitch': pitch}})}}
    request_headers = headers(resource, tts=True)
    request_headers['Content-Type'] = 'application/json'
    req = urllib.request.Request('https://openspeech.bytedance.com/api/v3/tts/unidirectional',
                                 json.dumps(payload).encode(), request_headers)
    audio = bytearray()
    finished = False
    try:
        with urllib.request.urlopen(req, timeout=45) as response:
            for line in response:
                if not line.strip():
                    continue
                item = json.loads(line)
                code = item.get('code', 0)
                if code == 20000000:
                    finished = True
                    break
                if code != 0:
                    raise ValueError(f'火山语音合成失败，服务代码 {code}。请检查音色、Token 和服务授权。')
                if item.get('data'):
                    audio.extend(base64.b64decode(item['data'], validate=True))
                    if len(audio) > 12 * 1024 * 1024:
                        raise ValueError('合成音频超过大小限制。')
            # Some API versions finish at EOF without an explicit finish packet.
            finished = finished or bool(audio)
    except urllib.error.HTTPError as exc:
        raise ValueError(f'火山语音合成返回 HTTP {exc.code}，请检查 App ID、Token 和服务授权。') from None
    except (urllib.error.URLError, TimeoutError):
        raise ValueError('火山语音合成连接失败或超时。') from None
    if not finished or not audio:
        raise ValueError('火山语音合成没有返回音频。')
    return bytes(audio)
