"""Serve a built site the way GitHub Pages does for these measurements: under /ignition-wayfarer/, Cache-Control max-age=600,
gzip for compressible types when the browser accepts it, HTTP/1.1 keep-alive. Local only; bind to 127.0.0.1."""
import argparse
import gzip
import http.server
import mimetypes
from functools import lru_cache
from io import BytesIO
from pathlib import Path

PAGES_MAX_AGE_S = 600
UNCOMPRESSED_TYPES = ("image/png", "image/jpeg", "image/webp", "video/", "font/woff2")
mimetypes.add_type("application/wasm", ".wasm")
mimetypes.add_type("application/octet-stream", ".pck")
mimetypes.add_type("model/gltf-binary", ".glb")


@lru_cache(maxsize=64)
def gzipped(path: Path, mtime_ns: int) -> bytes:
    return gzip.compress(path.read_bytes(), compresslevel=6, mtime=0)


def handler(site: Path, prefix: str, use_gzip: bool):
    class PagesLike(http.server.SimpleHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(site), **kwargs)

        def translate_path(self, path):
            path = path.split("?", 1)[0].split("#", 1)[0]
            return super().translate_path(path[len(prefix) - 1:] if path.startswith(prefix) else "/__outside_prefix__")

        def end_headers(self):
            self.send_header("Cache-Control", f"max-age={PAGES_MAX_AGE_S}")
            super().end_headers()

        def send_head(self):
            local = Path(self.translate_path(self.path))
            if local.is_dir():
                if not self.path.split("?", 1)[0].endswith("/"):
                    return super().send_head()
                local = local / "index.html"
            ctype = mimetypes.guess_type(local.name)[0] or "application/octet-stream"
            wants_gzip = use_gzip and "gzip" in self.headers.get("Accept-Encoding", "") and not ctype.startswith(UNCOMPRESSED_TYPES)
            if not wants_gzip or not local.is_file():
                return super().send_head()
            body = gzipped(local, local.stat().st_mtime_ns)
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Encoding", "gzip")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Last-Modified", self.date_time_string(int(local.stat().st_mtime)))
            self.end_headers()
            return BytesIO(body)

        def log_message(self, *args):
            pass

    return PagesLike


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, required=True)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--prefix", default="/ignition-wayfarer/")
    parser.add_argument("--no-gzip", action="store_true")
    args = parser.parse_args()
    server = http.server.ThreadingHTTPServer(("127.0.0.1", args.port), handler(args.site.resolve(), args.prefix, not args.no_gzip))
    print(f"serving {args.site} at http://127.0.0.1:{args.port}{args.prefix}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
