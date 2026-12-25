"""A GitHub-Pages-like server with a phone network in front of it: one round trip per request, one shared downlink, gzip,
Cache-Control max-age and ETag revalidation. test_launcher.py serves its stand-in site with it, launcher_bench.py a built one."""
import functools
import gzip
import hashlib
import http.server
import mimetypes
import threading
import time
from pathlib import Path
from typing import NamedTuple

mimetypes.add_type('application/wasm', '.wasm')
mimetypes.add_type('application/octet-stream', '.pck')
SENT_COMPRESSED = ('.html', '.js', '.css', '.json', '.wasm', '.pck', '.svg')
CHUNK_BYTES = 16384
PAGES_MAX_AGE_S = 600


class Request(NamedTuple):
    at: float
    name: str
    status: int
    wire_bytes: int


@functools.lru_cache(maxsize=64)
def response_body(path, mtime_ns, compressed):
    body = path.read_bytes()
    return gzip.compress(body, compresslevel=6, mtime=0) if compressed else body


class PhoneNetworkSite:
    def __init__(self, root, round_trip_s=0.0, downlink_bytes_s=None, max_age_s=PAGES_MAX_AGE_S):
        self.root, self.round_trip_s, self.downlink_bytes_s, self.max_age_s = Path(root), round_trip_s, downlink_bytes_s, max_age_s
        self.offline, self.requests = False, []
        self.breaks_half_way, self.stops_half_way = (), ()
        self.link, self.link_free_at = threading.Lock(), 0.0
        self.server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Handler, self))
        self.url = f'http://127.0.0.1:{self.server.server_port}/'
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()

    def wait_for_link(self, sent_bytes):
        if not self.downlink_bytes_s:
            return
        with self.link:
            self.link_free_at = max(self.link_free_at, time.monotonic()) + sent_bytes / self.downlink_bytes_s
            free_at = self.link_free_at
        time.sleep(max(0.0, free_at - time.monotonic()))

    def names_since(self, mark):
        return [r.name for r in self.requests[mark:]]


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def __init__(self, site, *args):
        self.site = site
        super().__init__(*args)

    def log_message(self, *args):
        pass

    def do_GET(self):
        at, site = time.time(), self.site
        if site.offline:
            self.close_connection = True
            self.connection.close()
            return
        time.sleep(site.round_trip_s)
        name = self.path.split('?')[0].lstrip('/')
        path = site.root / name
        path = path / 'index.html' if path.is_dir() else path
        if not path.is_file():
            self.answer(at, name, 404, b'', {})
            return
        compressed = path.suffix in SENT_COMPRESSED and 'gzip' in self.headers.get('Accept-Encoding', '')
        body = response_body(path, path.stat().st_mtime_ns, compressed)
        headers = {'Content-Type': mimetypes.guess_type(path.name)[0] or 'application/octet-stream', 'Vary': 'Accept-Encoding',
                   'Cache-Control': f'max-age={site.max_age_s}', 'ETag': f'"{hashlib.sha256(body).hexdigest()[:16]}"'}
        if self.headers.get('If-None-Match') == headers['ETag']:
            self.answer(at, name, 304, b'', headers)
            return
        self.answer(at, name, 200, body, {**headers, **({'Content-Encoding': 'gzip'} if compressed else {})})

    def answer(self, at, name, status, body, headers):
        self.site.requests.append(Request(at, name, status, len(body)))
        self.send_response(status)
        for header, value in headers.items():
            self.send_header(header, value)
        if status != 304:
            self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        whole = len(body)
        if status == 200 and name.endswith((*self.site.breaks_half_way, *self.site.stops_half_way)):
            body = body[:whole // 2]
        try:
            for start in range(0, len(body), CHUNK_BYTES):
                chunk = body[start:start + CHUNK_BYTES]
                self.site.wait_for_link(len(chunk))
                self.wfile.write(chunk)
            if len(body) < whole:
                self.close_connection = True
                while name.endswith(self.site.stops_half_way) and self.site.stops_half_way:
                    time.sleep(0.05)
        except (BrokenPipeError, ConnectionResetError):
            self.close_connection = True
