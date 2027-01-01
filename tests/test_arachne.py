import json
import random
import re
import struct
import threading
import urllib.request
import zlib
from functools import partial
from html.parser import HTMLParser
from http.server import ThreadingHTTPServer
from pathlib import PurePosixPath
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree

import pytest

from arachne import __main__ as cli
from arachne import build, content, demo, images, look
from arachne.content import SiteError

SMALL = {"url": "https://a.example/shop", "business": {"name": "A & <B>"}, "page": [{"title": "Hello", "about": "x"}]}
VOID = {"meta", "link", "img", "br", "input", "rect", "hr"}


class Page(HTMLParser):
    """Collects the tags and checks that every one is closed where it should be."""

    def __init__(self, text):
        super().__init__()
        self.tags, self.stack, self.data = [], [], []
        self.feed(text)
        assert not self.stack

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))
        if tag not in VOID:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def handle_endtag(self, tag):
        assert self.stack.pop() == tag

    def handle_data(self, data):
        self.data.append(data)

    def all(self, tag):
        return [a for t, a in self.tags if t == tag]


@pytest.fixture(scope="module")
def shop(tmp_path_factory):
    d = tmp_path_factory.mktemp("shop")
    return build.weave(content.load(demo.make(d / "d")))


def site(**change):
    return content.parse(SMALL | change, demo_dir)


demo_dir = None


@pytest.fixture(autouse=True)
def here(tmp_path):
    global demo_dir
    demo_dir = tmp_path


def problems(**change):
    with pytest.raises(SiteError) as e:
        site(**change)
    return "\n".join(e.value.problems)


# ---------- the whole site ----------
def test_every_address_leads_somewhere(shop):
    html = {k: Page(v.decode()) for k, v in shop.items() if k.endswith(".html")}
    assert len(html) == 7
    for where, page in html.items():
        ids = {a["id"] for _, a in page.tags if "id" in a}
        for a in [*page.all("a"), *page.all("link"), *page.all("img")]:
            url = a.get("href") or a.get("src")
            full = urljoin("https://zil-bisiklet.example/" + where.removesuffix("index.html"), url)
            if urlsplit(full).netloc != "zil-bisiklet.example" or not full.startswith("http"):
                continue
            path = urlsplit(full).path[1:]
            assert (path + "index.html" if path.endswith("/") or not path else path) in shop, (where, url)
            assert not urlsplit(url).fragment or urlsplit(url).fragment in ids


def test_what_every_page_needs(shop):
    seen = set()
    for where, text in shop.items():
        if not where.endswith("index.html"):
            continue
        p = Page(text.decode())
        lang = "en" if where.startswith("en/") else "tr"
        assert p.all("html") == [{"lang": lang}] and len(p.all("h1")) == 1 and len(p.all("title")) == 1 and len(p.all("main")) == 1
        assert not [a for t, a in p.tags if "style" in a or any(k.startswith("on") for k in a)] and all(a.get("type") == "application/ld+json" for a in p.all("script"))
        assert all(a["alt"] and a["width"] and a["height"] for a in p.all("img"))
        meta = {a.get("name") or a.get("property"): a["content"] for a in p.all("meta") if "content" in a}
        assert meta["description"] not in seen and len(meta["description"]) < 160
        seen.add(meta["description"])
        assert {a["hreflang"] for a in p.all("link") if a["rel"] == "alternate"} == {"tr", "en", "x-default"}
    policy = Page(shop["en/write-to-us/index.html"].decode()).all("meta")[1]["content"]
    assert "form-action https://forms.example;" in policy and "form-action 'none'" in Page(shop["index.html"].decode()).all("meta")[1]["content"]


def test_facts_for_search_engines(shop):
    raw = re.search(r'ld\+json">(.*?)</script>', shop["index.html"].decode())[1]
    d = json.loads(raw)
    assert d["@type"] == "BikeStore" and d["address"]["addressLocality"] == "İzmir" and len(d["openingHoursSpecification"]) == 6
    assert d["openingHoursSpecification"][0] == {"@type": "OpeningHoursSpecification", "dayOfWeek": "Tuesday", "opens": "09:00", "closes": "18:30"}
    urls = [u.text for u in ElementTree.fromstring(shop["sitemap.xml"]).iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
    assert len(urls) == 6 and "https://zil-bisiklet.example/en/prices/" in urls


def test_texts_cannot_become_code():
    evil = '</script><img src=x onerror=alert(1)>"\''
    s = site(business={"name": evil}, page=[{"title": evil, "about": evil, "lead": evil, "section": [
        {"body": f"{evil} [x](javascript:alert(1)) [y](https://a.example/\"onclick=x) **b**\n\n- {evil}"}, {"kind": "questions", "title": evil, "items": [{"name": evil, "about": evil}]}]}])
    for k, v in build.weave(s).items():
        if k.endswith(".html"):
            p = Page(v.decode())
            assert not p.all("img") and not any("onerror" in a or "onclick" in a for _, a in p.tags) and not [a for a in p.all("a") if "javascript" in a["href"]]
        elif k.endswith((".svg", ".xml")):
            ElementTree.fromstring(v)


def test_text_marks():
    s = site(page=[{"title": "T", "about": "x", "section": [{"body": "one\ntwo **bold** 2*3*4\n\n- a\n- [mail](mailto:a@b.example)\n\n[site](https://b.example/x?a=1&b=2)"}]}])
    text = build.weave(s)["index.html"].decode()
    for part in ("<p>one two <strong>bold</strong> 2*3*4</p>", '<ul><li>a</li><li><a href="mailto:a@b.example">mail</a></li></ul>', 'href="https://b.example/x?a=1&amp;b=2"'):
        assert part in text


def test_one_language_one_page():
    files = build.weave(site())
    assert {k for k in files if k.endswith(".html")} == {"index.html", "404.html"} and b"hreflang" not in files["index.html"] and b"<nav" not in files["index.html"]
    assert b'href="https://a.example/shop/files/site-' in files["404.html"]


# ---------- hours ----------
def test_hours():
    s = site(hours={"mon": "09:00-24:00", "fri": ["10:00-12:00", "20:00-02:00"], "sat": "00:00-24:00"})
    assert s.hours["mon"] == [(540, 1440)] and s.hours["fri"] == [(600, 720), (1200, 1560)] and s.hours["sun"] == []
    text = build.weave(s)["index.html"].decode()
    assert "20:00–02:00" in text and '"closes": "02:00"' in text and '"closes": "23:59"' in text and 'x="0.00" width="92.31"' in text


@pytest.mark.parametrize("bad", ["9-18", "09:00", "25:00-26:00", "09:00-09:00", ["14:00-18:00", "09:00-12:00"], "24:30-25:00", "09:00-24:30", 5, ["09:00-13:00", "12:00-18:00"]])
def test_bad_hours(bad):
    assert "[hours]: mon" in problems(hours={"mon": bad})


# ---------- mistakes ----------
def test_all_mistakes_at_once():
    p = problems(url="ftp://x", languages=["tr", "en"], colour="red", business={"name": "", "phone": "1", "whatsapp": "0555", "email": "x", "kind": "hair salon", "x": 1},
                 page=[{"title": {"tr": "a"}, "about": "b", "section": [{"kind": "nope"}, {"body": "[x](page:none)"}, {"kind": "form", "title": "x"}]}, {"title": "!!!", "about": "b"}])
    for part in ("url:", "colour", "name: a text", "phone: not", "whatsapp: with the country", "email: not", "kind: a type", "'x' is not known", "title: missing in en", "kind: one of", "no page 'none'",
                 "a site of files cannot receive", "slug: small letters", "section: at least one"):
        assert part in p, part


@pytest.mark.parametrize("change", [{"languages": []}, {"languages": ["en", "en"]}, {"languages": "en"}, {"languages": ["../x"]}, {"page": []}, {"page": 5}, {"business": 5}, {"hours": 5}, {"words": {"en": 5}},
                                    {"languages": ["de"]}, {"words": {"en": {"nope": "x"}}}, {"page": [{"title": "A", "about": "b"}, {"title": "A", "about": "b", "slug": "files", "section": [{"body": "x"}]}]}])
def test_bad_files_are_explained(change):
    assert problems(**change)


def test_a_third_language():
    de = dict.fromkeys(content.WORDS["en"], "Wort")
    assert "<html lang=\"de\">" in build.weave(site(languages=["de"], words={"de": de}))["index.html"].decode()


def test_slugs():
    assert content.slugify("Çalışma Saatleri & İLETİŞİM ığü") == "calisma-saatleri-iletisim-igu" and content.slugify("../..") == ""


# ---------- colours ----------
def test_every_colour_can_be_read():
    r = random.Random(1)
    for c in ["#000000", "#ffffff", "#ffff00", "#777777", "#ff0000", "#00ff00", *(f"#{r.randrange(1 << 24):06x}" for _ in range(1500))]:
        for v in look.shades(c).values():
            for text, grounds in (("ink", ("paper", "soft")), ("quiet", ("paper", "soft")), ("link", ("paper", "soft")), ("on", ("field",))):
                for g in grounds:
                    assert look.contrast(v[text], v[g]) >= 4.5, (c, text, g)
    assert look.contrast("#000000", "#ffffff") == pytest.approx(21) and look.shades("#12564a")["day"]["field"] == "#12564a"


# ---------- pictures ----------
def jpeg(turn=1, order=">"):
    tiff = {">": b"MM\0*", "<": b"II*\0"}[order] + struct.pack(order + "IHHHIHHI", 8, 1, 0x0112, 3, 1, turn, 0, 0) + b"GPS 38.4 27.1"
    parts = [(0xE0, b"JFIF\0" + bytes(9)), (0xE1, b"Exif\0\0" + tiff), (0xE1, b"http://ns.adobe.com/xap/1.0/\0place"), (0xFE, b"secret"), (0xC0, struct.pack(">BHHB", 8, 30, 40, 1) + b"\1\x11\0"), (0xDA, b"\1\1\0\0\x3f\0")]
    return b"\xff\xd8" + b"".join(b"\xff" + bytes([m]) + struct.pack(">H", len(b) + 2) + b for m, b in parts) + b"pixels\xff\xd9" + b"after the end"


@pytest.mark.parametrize("order", "<>")
def test_photos_do_not_tell_where_they_were_taken(order):
    out, w, h = images.prepare(jpeg(1, order), ".jpg")
    assert (w, h) == (40, 30) and not any(x in out for x in (b"GPS", b"place", b"secret", b"Exif", b"after")) and out.endswith(b"pixels\xff\xd9")
    out, w, h = images.prepare(jpeg(6, order), ".jpg")
    assert (w, h) == (30, 40) and b"GPS" not in out and images.prepare(out, ".jpg") == (out, 30, 40)


def png_of(*parts):
    parts = [(b"IHDR", struct.pack(">IIBBBBB", 7, 9, 8, 0, 0, 0, 0)), *parts, (b"IDAT", zlib.compress(bytes(8 * 9))), (b"IEND", b"")]
    return b"\x89PNG\r\n\x1a\n" + b"".join(struct.pack(">I", len(b)) + k + b + struct.pack(">I", zlib.crc32(k + b)) for k, b in parts)


def webp_of(*parts, flags=0):
    body = b"WEBP" + b"".join(k + struct.pack("<I", len(b)) + b + b"\0" * (len(b) % 2)
                              for k, b in [(b"VP8X", bytes([flags, 0, 0, 0, 6, 0, 0, 8, 0, 0])), (b"ALPH", b"abc"), (b"VP8 ", b"pixels"), *parts])
    return b"RIFF" + struct.pack("<I", len(body)) + body


def test_png_and_webp_do_not_tell_either():
    exif = images._only_turn(1) + b"GPS"
    out = images.prepare(png_of((b"eXIf", exif), (b"tEXt", b"Comment\0place"), (b"iTXt", b"XML:com.adobe.xmp\0place"), (b"tIME", bytes(7))) + b"after", ".png")
    assert out == (png_of(), 7, 9)
    turned = images.prepare(png_of((b"eXIf", images._only_turn(6) + b"GPS")), ".png")
    assert turned == (png_of((b"eXIf", images._only_turn(6))), 9, 7) and images.prepare(turned[0], ".png") == turned
    assert images.prepare(webp_of((b"EXIF", exif), (b"XMP ", b"place"), flags=0x1C) + b"after", ".webp") == (webp_of(flags=0x10), 7, 9)
    r = random.Random(3)
    for suffix, good in ((".png", png_of((b"eXIf", exif))), (".webp", webp_of((b"EXIF", exif)))):
        for n in range(len(good)):
            with pytest.raises(images.ImageError):
                images.prepare(good[:n], suffix)
        for _ in range(3000):
            b = bytearray(good)
            b[r.randrange(len(b))] = r.randrange(256)
            try:
                images.prepare(bytes(b), suffix)
            except images.ImageError:
                pass


def test_sizes_and_broken_pictures():
    png = png_of()
    assert images.prepare(png, ".png")[1:] == (7, 9) and images.prepare(b"GIF89a\7\0\x09\0", ".gif")[1:] == (7, 9)
    assert images.prepare(b'<svg viewBox="0 0 8.4 6">', ".svg")[1:] == (8, 6) and images.prepare(b"<svg width='5px' height='4'>", ".svg")[1:] == (5, 4)
    r, good = random.Random(2), jpeg(6)
    for bad in [b"", b"\xff\xd8", png[:20], b"<svg>", b"\xff\xd8" + b"\xff" * 50, *(good[:n] for n in range(0, 150, 3))]:
        for suffix in images.TYPES:
            try:
                images.prepare(bad, suffix)
            except images.ImageError:
                pass
    for _ in range(3000):
        b = bytearray(good)
        b[r.randrange(len(b))] = r.randrange(256)
        try:
            images.prepare(bytes(b), ".jpg")
        except images.ImageError:
            pass


def test_a_picture_from_elsewhere_is_refused(tmp_path):
    (tmp_path.parent / "secret.svg").write_text("<svg width='1' height='1'>")
    for name in ("../secret.svg", "/etc/passwd", "none.png", "x.toml"):
        assert name in problems(share=name)


# ---------- writing ----------
def test_a_second_build_removes_only_its_own(tmp_path):
    out = tmp_path / "out"
    two = [{"title": "A", "about": "b"}, {"title": "Two", "about": "b", "section": [{"body": "x"}]}]
    n = len(build.weave(site(page=two)))
    assert build.write(build.weave(site(page=two)), out) == (n, 0) and build.write(build.weave(site(page=two)), out) == (0, 0)
    (out / "CNAME").write_text("a.example")
    wrote, gone = build.write(build.weave(site()), out)
    assert gone == 1 and not (out / "two").exists() and (out / "CNAME").exists() and wrote


def test_a_folder_with_other_things_is_not_touched(tmp_path):
    (tmp_path / "mine.txt").write_text("x")
    with pytest.raises(build.BuildError, match="not empty"):
        build.write({"index.html": b"x"}, tmp_path)
    (tmp_path / "mine.txt").unlink()
    (tmp_path.parent / "victim").write_text("x")
    (tmp_path / build.MARK).write_text('["../victim", "/etc/x", 5]')
    build.write({"index.html": b"x"}, tmp_path)
    assert (tmp_path.parent / "victim").exists()
    (tmp_path / build.MARK).write_text("{")
    with pytest.raises(build.BuildError, match="damaged"):
        build.write({"index.html": b"x"}, tmp_path)


def test_names_change_with_the_content(shop):
    assert [k for k in shop if re.fullmatch(r"files/bike-[0-9a-f]{8}\.svg", k)] and all(not PurePosixPath(k).is_absolute() for k in shop)


# ---------- command line ----------
def test_command_line(tmp_path, capsys):
    d = tmp_path / "d"
    assert cli.main(["demo", str(d)]) == 0 and cli.main(["check", str(d / "site.toml")]) == 0 and cli.main(["build", str(d / "site.toml"), "-o", str(d / "public")]) == 0
    assert "3 pages in tr, en" in capsys.readouterr().out
    assert cli.main(["demo", str(d)]) == 1 and cli.main(["show", str(tmp_path / "none")]) == 1 and cli.main(["check", str(tmp_path / "none")]) == 1
    bad = tmp_path / "bad.toml"
    bad.write_text("languages = [")
    assert cli.main(["build", str(bad), "-o", str(tmp_path / "o")]) == 1 and not (tmp_path / "o").exists()
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(cli.Show, directory=str(d / "public"))) as s:
        threading.Thread(target=s.serve_forever, args=(0.05,), daemon=True).start()
        with urllib.request.urlopen(f"http://127.0.0.1:{s.server_address[1]}/en/prices/", timeout=5) as r:
            assert b"Full service" in r.read()
        s.shutdown()


@pytest.mark.parametrize("shop", demo.SHOPS)
def test_every_shop_can_be_built(tmp_path, shop):
    site = content.load(demo.make(tmp_path / shop, shop))
    files = build.weave(site)
    first = files["index.html"].decode()
    assert not site.warnings and first.count("<h1>") == 1
    if shop != "bikes":
        assert "uydurma" in first and ".example" in site.url and "555 000 00 00" in site.phone           # nobody takes it for a real one


def test_a_picture_at_the_top(tmp_path):
    demo.make(tmp_path / "d")
    page = {"title": "Hello", "about": "x", "image": "bell.svg", "alt": 'A "bell"'}
    site = content.parse(SMALL | {"page": [page], "hours": {"mon": "09:00-18:00"}}, tmp_path / "d")
    files = build.weave(site)
    html = files["index.html"].decode()
    top, foot = html.split("<footer")
    assert 'class="field pic"' in top and 'alt="A &quot;bell&quot;"' in top and "lazy" not in top
    assert html.count('class="week"') == 1 and 'class="week"' in foot                                      # the hours make room for it
    assert next(x for x in files if x.startswith("files/bell-")) in html
    with pytest.raises(content.SiteError, match="alt"):
        content.parse(SMALL | {"page": [{k: v for k, v in page.items() if k != "alt"}]}, tmp_path / "d")


def test_letters():
    assert "serif;font-weight:600" in look.css("#12564a", "book") and "LETTERS" not in look.css("#12564a")
    with pytest.raises(content.SiteError, match="letters"):
        content.parse(SMALL | {"letters": "comic"}, demo_dir)
