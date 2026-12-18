"""Local, single-user video studio."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import math
import mimetypes
import subprocess
import sys
from pathlib import Path
import secrets
import shutil
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from urllib.parse import unquote

import make_videos as video

HOME = Path(__file__).resolve().parent
DESKTOP = __name__ == '__main__' and '--desktop' in sys.argv
OUTPUT = Path.home()/'Movies'/'Frame' if DESKTOP else HOME/'output'


def edit_job(job, edit):
    def number(key, low, high):
        value = edit[key]
        if type(value) not in (int, float) or not low <= value <= high:
            raise ValueError(f'{key} ngoài phạm vi {low}–{high}')
        return value

    start = round(number('start', 0, job['duration']) * video.RATE)
    stop = round(number('stop', 0, job['duration']) * video.RATE)
    if stop <= start:
        raise ValueError('Điểm kết thúc phải sau điểm bắt đầu')
    delay = round(number('intro', 0, 60) * 1000)
    gap = round(number('gap', 0, 60) * 1000)
    frames = math.ceil(((delay + gap) * (video.RATE // 1000) + stop - start) / video.FRAME_SAMPLES)
    volume = number('volume', 0, 100) / 100
    return dict(job, offset=number('offset', 0, 3600), zoom=number('zoom', 10, 250), x=number('x', -50, 50),
                y=number('y', -50, 50), delay=delay, main_frames=frames,
                total=frames / video.FPS + video.ENDING_SECONDS,
                trim=f'atrim=start_sample={start}:end_sample={stop},asetpts=PTS-STARTPTS,volume={volume},')


class Studio(BaseHTTPRequestHandler):
    def reply(self, data, mime='application/json', status=200):
        if not isinstance(data, bytes):
            data = json.dumps(data).encode()
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.headers.get('Host') != HOST:
            return self.send_error(403)
        if self.path == '/':
            return self.reply((HOME/'studio.html').read_bytes(), 'text/html; charset=utf-8')
        target = self.server.files.get(self.path) or self.server.media.get(self.path)
        if not target or not target.is_file():
            return self.send_error(404)
        with target.open('rb') as src:
            self.send_response(200)
            self.send_header('Content-Type', mimetypes.guess_type(target.name)[0] or 'application/octet-stream')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Content-Length', str(target.stat().st_size))
            self.end_headers()
            shutil.copyfileobj(src, self.wfile)

    def do_POST(self):
        if (self.headers.get('Host') != HOST or self.headers.get('X-Studio') != '1'
                or self.headers.get('Origin') != 'http://' + HOST):
            return self.send_error(403)
        try:
            result = self.process()
        except Exception as exc:
            return self.reply({'error': str(exc)}, status=400)
        self.reply(result)

    def process(self):
        s = self.server
        length = int(self.headers.get('Content-Length', 0))
        if DESKTOP and self.path == '/quit':
            s.stopping = True
            return True
        if self.path == '/new':
            s.pending = TemporaryDirectory()
            s.token = secrets.token_hex(12)
            return s.token
        _, batch, action, *parts = self.path.split('/')
        if batch != (s.batch if action == 'render' else s.token):
            raise ValueError('Phiên đã thay đổi. Hãy kiểm tra lại.')
        root = Path((s.temp if action == 'render' else s.pending).name)
        if action == 'upload':
            kind, encoded = parts
            name = unquote(encoded)
            if not name or Path(name).name != name or any(c in name for c in '/\\:'):
                raise ValueError('Tên tệp không hợp lệ')
            ext = Path(name).suffix.lower()
            if not ((kind == 'images' and ext in video.IMAGE_EXTS)
                    or (kind == 'audios' and ext in video.AUDIO_EXTS)
                    or (kind == 'special' and name in video.SPECIAL_IMAGES)
                    or (kind == 'assets' and name == 'outro.mp3')):
                raise ValueError(f'Tệp không được hỗ trợ: {name}')
            folder = root/kind
            folder.mkdir(exist_ok=True)
            with (folder/name).open('xb') as out:
                while length:
                    chunk = self.rfile.read(min(length, 1024*1024))
                    if not chunk:
                        raise ValueError('Tải tệp bị gián đoạn')
                    out.write(chunk)
                    length -= len(chunk)
            return True
        if action == 'plan':
            opts = json.loads(self.rfile.read(length))
            for k, maximum, minimum in [('intro',60,0), ('gap',60,0), ('crf',51,0),
                                        ('ig_width',1080,1), ('ig_height',1080,1)]:
                if type(opts[k]) != int or not minimum <= opts[k] <= maximum:
                    raise ValueError(f'{k} phải từ {minimum} đến {maximum}')
            if opts['preset'] not in ['ultrafast','veryfast','fast','medium','slow']:
                raise ValueError('Tốc độ không hợp lệ')
            images = root/'images'
            images.mkdir(exist_ok=True)
            for path in (HOME/'images').glob('*'):
                if path.is_file() and path.stem.isdigit() and path.suffix.lower() in video.IMAGE_EXTS and not opts['custom']:
                    shutil.copyfile(path, images/path.name)
            for name in video.SPECIAL_IMAGES:
                src = root/'special'/name
                if not src.exists():
                    src = HOME/'images'/name
                if src.is_file():
                    shutil.copyfile(src, images/name)
            def folder(key):
                return root/key if (root/key).exists() else HOME/key
            args = SimpleNamespace(images=images, audios=folder('audios'), assets=folder('assets'),
                                     output=OUTPUT/batch, overwrite=False, **opts)
            s.jobs = video.plan(args)
            s.args, s.temp, s.batch = args, s.pending, batch
            s.media = {}
            listing = []
            for index, job in enumerate(s.jobs):
                urls = {}
                for key in ('image', 'audio', 'end', 'bg', 'outro'):
                    url = f'/{batch}/media/{index}/{key}'
                    s.media[url] = job[key]
                    urls[key] = url
                listing.append(dict(urls=urls, duration=job['duration'], platform=job['platform'],
                                    image=job['image'].name, audio=job['audio'].name))
            return listing
        if action == 'render':
            job = s.jobs[int(parts[0])]
            if length:
                job = edit_job(job, json.loads(self.rfile.read(length)))
                if job['target'].exists():
                    target = job['target']
                    job['target'] = target.with_name(f'{target.stem}_{secrets.token_hex(4)}.mp4')
            video.render(job, s.args)
            path = '/' + batch + '/' + job['target'].name
            s.files[path] = job['target']
            return path
        raise ValueError('Yêu cầu không hợp lệ')


if __name__ == '__main__':
    with HTTPServer(('127.0.0.1', 0 if DESKTOP else 8765), Studio) as server:
        HOST = '127.0.0.1:' + str(server.server_port)
        server.files = {}
        server.media = {}
        server.batch = None
        server.stopping = False
        url = 'http://' + HOST
        if DESKTOP:
            OUTPUT.mkdir(parents=True, exist_ok=True)
            print('Mở ' + url + '/#desktop', flush=True)
            subprocess.run(['/usr/bin/open', url + '/#desktop'], check=True)
        else:
            print('Mở ' + url, flush=True)
        while not server.stopping:
            server.handle_request()
