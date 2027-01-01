"""Writes the site into a folder, and removes only what an earlier build wrote there."""
from __future__ import annotations

import hashlib
import json
import os
from html import escape
from pathlib import Path, PurePosixPath

from . import look
from .content import Site, slugify
from .pages import Weaver, folder

MARK = ".arachne.json"


class BuildError(Exception):
    pass


def weave(site: Site) -> dict[str, bytes]:
    """Every file of the site, by its path."""
    out: dict[str, bytes] = {}
    names: dict[int, str] = {}

    def keep(stem: str, suffix: str, data: bytes) -> str:
        path = f"files/{stem}-{hashlib.sha256(data).hexdigest()[:8]}{suffix}"       # a new name for a new content, so browsers may keep it for long
        out[path] = data
        return path
    for p in [site.share, *(p.picture for p in site.pages), *(x for page in site.pages for s in page.sections for x in s.pictures)]:
        if p:
            names[id(p)] = keep(slugify(Path(p.path).stem) or "picture", Path(p.path).suffix.lower(), p.data)
    w = Weaver(site, names, keep("site", ".css", look.css(site.colour, site.letters).encode()))
    for page in site.pages:
        for lang in site.languages:
            out[folder(site, page, lang) + "index.html"] = w.page(page, lang).encode()
    out["404.html"] = w.lost().encode()
    out["files/icon.svg"] = icon(site).encode()
    out["robots.txt"] = f"User-agent: *\nAllow: /\nSitemap: {site.url}/sitemap.xml\n".encode()
    out["sitemap.xml"] = sitemap(site).encode()
    return out


def icon(site: Site) -> str:
    s = look.shades(site.colour)["day"]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="10" fill="{s["field"]}"/><text x="32" y="46" text-anchor="middle" '
            f'font-family="Arial Narrow,Roboto Condensed,sans-serif" font-weight="700" font-size="42" fill="{s["on"]}">{escape(site.name[:1])}</text></svg>\n')


def sitemap(site: Site) -> str:
    rows = []
    for page in site.pages:
        where = {x: escape(f"{site.url}/{folder(site, page, x)}") for x in site.languages}
        links = "".join(f'<xhtml:link rel="alternate" hreflang="{x}" href="{u}"/>' for x, u in where.items()) if len(where) > 1 else ""
        rows += [f"<url><loc>{u}</loc>{links}</url>" for u in where.values()]
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(rows) + "\n</urlset>\n")


def write(files: dict[str, bytes], target: Path) -> tuple[int, int]:
    """How many files were written and removed. Files that are the same are not touched."""
    mark = target / MARK
    if target.exists() and not target.is_dir():
        raise BuildError(f"{target} is not a folder")
    before: set[str] = set()
    if mark.is_file():
        try:
            listed = json.loads(mark.read_text(encoding="utf-8"))
            before = {x for x in listed if isinstance(x, str) and not PurePosixPath(x).is_absolute() and ".." not in PurePosixPath(x).parts}
        except (ValueError, TypeError) as e:
            raise BuildError(f"{mark} is damaged; build into a new folder") from e
    elif target.exists() and any(target.iterdir()):
        raise BuildError(f"{target} is not empty and was not made by arachne; choose a new folder")
    target.mkdir(parents=True, exist_ok=True)
    mark.write_text(json.dumps(sorted(before | set(files)), indent=0), encoding="utf-8")
    wrote = 0
    for path, data in sorted(files.items(), key=lambda x: x[0].endswith(".html")):          # pages last, so that what they need is there
        p = target / path
        if p.is_file() and p.read_bytes() == data:
            continue
        p.parent.mkdir(parents=True, exist_ok=True)
        t = p.with_name(p.name + ".new")
        t.write_bytes(data)
        os.replace(t, p)
        wrote += 1
    gone = 0
    for path in before - set(files):
        p = target / path
        if p.is_file():
            p.unlink()
            gone += 1
        for d in p.relative_to(target).parents:
            if str(d) != "." and (target / d).is_dir() and not any((target / d).iterdir()):
                (target / d).rmdir()
    mark.write_text(json.dumps(sorted(files), indent=0), encoding="utf-8")
    return wrote, gone
