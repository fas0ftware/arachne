"""python3 -m arachne build | check | show | demo"""
from __future__ import annotations

import argparse
import functools
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import __version__, demo
from .build import BuildError, weave, write
from .content import SiteError, load


class Show(SimpleHTTPRequestHandler):
    def log_message(self, *args: object) -> None:
        pass

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="arachne", description="Weave a small, fast website from a text file.")
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="write the site into a folder")
    b.add_argument("site", type=Path)
    b.add_argument("-o", "--out", type=Path, default=Path("public"))
    sub.add_parser("check", help="look for mistakes and missing translations").add_argument("site", type=Path)
    s = sub.add_parser("show", help="look at a built site on this computer")
    s.add_argument("folder", type=Path, nargs="?", default=Path("public"))
    s.add_argument("--port", type=int, default=8760)
    d = sub.add_parser("demo", help="make the site file of a made-up shop")
    d.add_argument("folder", type=Path)
    d.add_argument("--shop", choices=demo.SHOPS, default="bikes", help="which one; all but bikes are in Turkish only")
    a = ap.parse_args(argv)
    try:
        return run(a)
    except SiteError as e:
        for p in e.problems:
            print(f"! {p}", file=sys.stderr)
        print(f"{len(e.problems)} to fix; nothing was written", file=sys.stderr)
    except (BuildError, OSError, OverflowError) as e:
        print(f"arachne: {e}", file=sys.stderr)
    return 1


def run(a: argparse.Namespace) -> int:
    if a.cmd == "demo":
        site = demo.make(a.folder, a.shop)
        print(f"made. Now:\n    python3 -m arachne build {site} -o {a.folder / 'public'}\n    python3 -m arachne show {a.folder / 'public'}")
        return 0
    if a.cmd == "show":
        if not a.folder.is_dir():
            raise BuildError(f"{a.folder} is not a folder; build first")
        with ThreadingHTTPServer(("127.0.0.1", a.port), functools.partial(Show, directory=str(a.folder))) as server:
            print(f"http://127.0.0.1:{server.server_address[1]}/  (Ctrl+C stops it)", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                print()
        return 0
    site = load(a.site)
    for w in site.warnings:
        print(f"note: {w}")
    print(f"{len(site.pages)} pages in {', '.join(site.languages)}")
    if a.cmd == "build":
        files = weave(site)
        wrote, gone = write(files, a.out)
        print(f"{len(files)} files, {sum(map(len, files.values())) / 1000:.0f} KB: {wrote} written, {gone} removed -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
