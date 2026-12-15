"""#116: serve a built site under /ignition-wayfarer/ the way GitHub Pages caches it (Cache-Control max-age=600, Last-Modified
revalidation), uncompressed, on loopback. Lab code.

    python3 lab/studies/progressive-delivery/serve.py <site dir> [--port 8766]
"""
import argparse
import functools
import http.server

PREFIX = '/ignition-wayfarer'


class PagesLike(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, '.wasm': 'application/wasm',
                      '.pck': 'application/octet-stream', '.js': 'text/javascript', '.glb': 'model/gltf-binary'}

    def translate_path(self, path):
        if path.startswith(PREFIX):
            path = path[len(PREFIX):] or '/'
        return super().translate_path(path)

    def end_headers(self):
        self.send_header('Cache-Control', 'max-age=600')
        super().end_headers()

    def log_message(self, *args):
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('site')
    ap.add_argument('--port', type=int, default=8766)
    a = ap.parse_args()
    handler = functools.partial(PagesLike, directory=a.site)
    http.server.ThreadingHTTPServer(('127.0.0.1', a.port), handler).serve_forever()


if __name__ == '__main__':
    main()
