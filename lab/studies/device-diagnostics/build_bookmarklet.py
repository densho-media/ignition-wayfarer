"""Bundle probe.js and harness.js into one script and the javascript: bookmarklet that runs it on any page of the site."""
import argparse
import json
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
BUNDLE = HERE / "harness.bundle.js"
BOOKMARKLET = HERE / "bookmarklet.txt"


URL_SAFE_PUNCTUATION = "!$&'()*+,;=:@/?~-._"


def without_indentation(source: str) -> str:
    return "\n".join(line.strip() for line in source.splitlines() if line.strip())


def bundle_source() -> str:
    probe = without_indentation((HERE.parents[2] / "web/status/benchmark/probe.js").read_text())
    harness = without_indentation((HERE / "harness.js").read_text())
    return f"(function () {{\nconst PROBE_SRC = {json.dumps(probe)};\n{harness}\n}})();\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if the committed bundle or bookmarklet is stale")
    args = parser.parse_args()
    bundle = bundle_source()
    bookmarklet = "javascript:" + quote(bundle, safe=URL_SAFE_PUNCTUATION)
    if args.check:
        stale = [p.name for p, text in ((BUNDLE, bundle), (BOOKMARKLET, bookmarklet)) if not p.exists() or p.read_text() != text]
        raise SystemExit(f"stale: {', '.join(stale)}; run build_bookmarklet.py" if stale else 0)
    BUNDLE.write_text(bundle)
    BOOKMARKLET.write_text(bookmarklet)
    print(json.dumps({"bundle_bytes": len(bundle.encode()), "bookmarklet_chars": len(bookmarklet)}))


if __name__ == "__main__":
    main()
