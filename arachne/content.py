"""The site file (TOML). All mistakes and missing translations are collected and told at once."""
from __future__ import annotations

import re
import tomllib
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit

from . import images, look

DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
WORDS = {
    "tr": {"mon": "Pazartesi", "tue": "Salı", "wed": "Çarşamba", "thu": "Perşembe", "fri": "Cuma", "sat": "Cumartesi", "sun": "Pazar", "closed": "Kapalı", "hours": "Çalışma saatleri",
           "contact": "İletişim", "call": "Ara", "whatsapp": "WhatsApp'tan yaz", "map": "Haritada aç", "menu": "Sayfalar", "skip": "İçeriğe geç", "name": "Adınız", "reply": "Telefon ya da e-posta",
           "message": "Mesajınız", "send": "Mesajı gönder", "lost": "Bu sayfa yok", "lost_text": "Adres değişmiş ya da yanlış yazılmış olabilir.", "home": "Ana sayfaya git", "language": "Dil"},
    "en": {"mon": "Monday", "tue": "Tuesday", "wed": "Wednesday", "thu": "Thursday", "fri": "Friday", "sat": "Saturday", "sun": "Sunday", "closed": "Closed", "hours": "Opening hours",
           "contact": "Contact", "call": "Call", "whatsapp": "Write on WhatsApp", "map": "Open the map", "menu": "Pages", "skip": "Skip to content", "name": "Your name", "reply": "Phone or email",
           "message": "Your message", "send": "Send message", "lost": "There is no such page", "lost_text": "The address may have changed or been mistyped.", "home": "Go to the first page", "language": "Language"}}
KINDS = {"text": {"body", "image", "alt"}, "prices": {"items", "note"}, "steps": {"items"}, "questions": {"items"}, "pictures": {"items"}, "form": {"action", "note"}}
ITEMS = {"prices": ({"name", "price"}, {"about"}), "steps": ({"name", "about"}, set()), "questions": ({"name", "about"}, set()), "pictures": ({"image", "alt"}, set())}
SECRET = {"image"}          # not a text of the page

Text = dict[str, str]


class SiteError(Exception):
    def __init__(self, problems: list[str]):
        super().__init__("\n".join(problems))
        self.problems = problems


@dataclass
class Picture:
    path: str
    data: bytes
    width: int
    height: int


@dataclass
class Section:
    kind: str
    title: Text | None
    text: dict[str, Text]
    items: list[dict[str, Text]]
    pictures: list[Picture]
    action: str = ""


@dataclass
class Page:
    id: str
    slug: Text
    title: Text
    about: Text
    lead: Text | None
    sections: list[Section]
    picture: Picture | None = None
    alt: Text | None = None


@dataclass
class Site:
    url: str
    languages: list[str]
    words: dict[str, dict[str, str]]
    name: str
    kind: str
    phone: str
    whatsapp: str
    email: str
    street: str
    city: str
    country: str
    map: str
    hours: dict[str, list[tuple[int, int]]]
    colour: str
    share: Picture | None
    pages: list[Page]
    letters: str = "plain"
    warnings: list[str] = field(default_factory=list)


class Reader:
    """Reads values and remembers every problem instead of stopping at the first."""

    def __init__(self, base: Path, languages: list[str]):
        self.base, self.languages, self.problems, self.warnings = base, languages, [], []

    def known(self, d: dict, keys: set[str], where: str) -> None:
        for k in sorted(set(d) - keys):
            self.problems.append(f"{where}: {k!r} is not known; there are {', '.join(sorted(keys))}")

    def plain(self, d: dict, key: str, where: str, needed: bool = False) -> str:
        v = d.get(key, "")
        if not isinstance(v, str) or (needed and not v.strip()):
            self.problems.append(f"{where}: {key}: a text is needed")
            return ""
        return v.strip()

    def text(self, d: dict, key: str, where: str, needed: bool = False) -> Text | None:
        """One text for all languages, or a table with one for each."""
        v = d.get(key)
        if v is None and not needed:
            return None
        if isinstance(v, str) and v.strip():
            return dict.fromkeys(self.languages, v.strip())
        if isinstance(v, dict):
            self.known(v, set(self.languages), f"{where}: {key}")
            bad = [x for x in self.languages if not isinstance(v.get(x), str) or not v[x].strip()]
            if bad:
                self.problems.append(f"{where}: {key}: missing in {', '.join(bad)}")
            return {x: "" if x in bad else v[x].strip() for x in self.languages}
        self.problems.append(f"{where}: {key}: a text is needed")
        return dict.fromkeys(self.languages, "")

    def tables(self, d: dict, key: str, where: str) -> list[dict]:
        v = d.get(key)
        if not isinstance(v, list) or not v or not all(isinstance(x, dict) for x in v):
            self.problems.append(f"{where}: {key}: at least one is needed")
            return []
        return v

    def link(self, d: dict, key: str, where: str, schemes: tuple[str, ...] = ("https",)) -> str:
        v = self.plain(d, key, where)
        if v and not good_link(v, schemes):
            self.problems.append(f"{where}: {key}: an address that starts with {schemes[0]}://")
            return ""
        return v

    def picture(self, d: dict, key: str, where: str) -> Picture | None:
        name = self.plain(d, key, where)
        if not name:
            return None
        path = self.base / name
        try:
            if not path.resolve().is_relative_to(self.base.resolve()):
                raise images.ImageError("is outside the folder of the site file")
            if path.suffix.lower() not in images.TYPES:
                raise images.ImageError(f"is not one of {', '.join(sorted(images.TYPES))}")
            data, w, h = images.prepare(path.read_bytes(), path.suffix.lower())
        except (OSError, images.ImageError) as e:
            self.problems.append(f"{where}: {name}: {e.strerror if isinstance(e, OSError) else e}")
            return None
        if len(data) > 500_000:
            self.warnings.append(f"{name} is {len(data) / 1e6:.1f} MB; under 0.5 MB it opens faster on a phone")
        return Picture(name, data, w, h)


def good_link(v: str, schemes: tuple[str, ...]) -> bool:
    try:
        u = urlsplit(v)
        return u.scheme in schemes and bool(u.hostname) and u.username is None and not re.search(r"[\s\"'<>;,\\\x00-\x1f]", v)
    except ValueError:
        return False


def slugify(text: str) -> str:
    text = text.translate(str.maketrans("ıİşŞğĞ", "iIsSgG"))
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")[:60]


def load(path: Path) -> Site:
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except OSError as e:
        raise SiteError([f"cannot read {path}: {e.strerror}"]) from e
    except (UnicodeDecodeError, tomllib.TOMLDecodeError) as e:
        raise SiteError([f"{path} is not valid TOML: {e}"]) from e
    return parse(data, path.resolve().parent)


def parse(data: dict, base: Path) -> Site:
    languages = data.get("languages", ["en"])
    if not isinstance(languages, list) or not languages or not all(isinstance(x, str) and re.fullmatch(r"[a-z]{2,3}", x) for x in languages) or len(set(languages)) != len(languages):
        raise SiteError(["languages: a list of codes such as [\"tr\", \"en\"]"])
    r = Reader(base, languages)
    r.known(data, {"url", "languages", "colour", "business", "hours", "words", "page", "share", "letters"}, "the file")
    url = r.link(data, "url", "the file", ("https", "http"))
    if not url:
        r.problems.append("url: the address the site will have is needed")
    b = data.get("business")
    if not isinstance(b, dict):
        r.problems.append("[business] is needed")
        b = {}
    where = "[business]"
    r.known(b, {"name", "kind", "phone", "whatsapp", "email", "street", "city", "country", "map"}, where)
    phone, whatsapp, email = (r.plain(b, k, where) for k in ("phone", "whatsapp", "email"))
    if phone and not 5 <= len(re.sub(r"\D", "", phone)) <= 15:
        r.problems.append(f"{where}: phone: not a phone number")
    if whatsapp and not re.fullmatch(r"\+[\d ()-]{8,24}", whatsapp):
        r.problems.append(f"{where}: whatsapp: with the country, such as +90 555 000 00 00")
    if email and not re.fullmatch(r"[\w.+-]+@[\w-]+(\.[\w-]+)+", email):
        r.problems.append(f"{where}: email: not an address")
    kind = r.plain(b, "kind", where) or "LocalBusiness"
    if not re.fullmatch(r"[A-Z][A-Za-z]{2,40}", kind):
        r.problems.append(f"{where}: kind: a type of schema.org such as HairSalon")
    colour = r.plain(data, "colour", "the file") or "#1f3a5f"
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", colour):
        r.problems.append("colour: such as \"#1f3a5f\"")
        colour = "#1f3a5f"
    letters = r.plain(data, "letters", "the file") or "plain"
    if letters not in look.LETTERS:
        r.problems.append(f"letters: one of {', '.join(look.LETTERS)}")
    site = Site(url.rstrip("/"), languages, _words(r, data.get("words", {})), r.plain(b, "name", where, True), kind, phone, whatsapp, email, r.plain(b, "street", where),
                r.plain(b, "city", where), r.plain(b, "country", where), r.link(b, "map", where), _hours(r, data.get("hours", {})), colour, r.picture(data, "share", "the file"),
                _pages(r, r.tables(data, "page", "the file")), letters)
    if len(site.pages) > 7:
        r.warnings.append(f"{len(site.pages)} pages in one menu are many")
    if look.moved(colour):
        r.warnings.append(f"text in {colour} would be hard to read on white, so texts use a darker shade of it")
    if r.problems:
        raise SiteError(r.problems)
    site.warnings = r.warnings
    return site


def _words(r: Reader, own: object) -> dict[str, dict[str, str]]:
    own = own if isinstance(own, dict) else {}
    r.known(own, set(r.languages), "[words]")
    out = {}
    for x in r.languages:
        mine = own.get(x, {})
        if not isinstance(mine, dict) or not all(isinstance(v, str) for v in mine.values()):
            r.problems.append(f"[words.{x}]: a table of texts")
            mine = {}
        r.known(mine, set(WORDS["en"]), f"[words.{x}]")
        out[x] = WORDS.get(x, {}) | mine
        if gap := [k for k in WORDS["en"] if k not in out[x]]:
            r.problems.append(f"[words.{x}] is needed, because only tr and en are built in; missing: {', '.join(gap)}")
    return out


def _hours(r: Reader, raw: object) -> dict[str, list[tuple[int, int]]]:
    if not isinstance(raw, dict):
        r.problems.append("[hours]: a table such as mon = \"09:00-18:00\"")
        return {}
    r.known(raw, set(DAYS), "[hours]")
    out: dict[str, list[tuple[int, int]]] = {}
    for day in DAYS if raw else ():
        spans, v = [], raw.get(day, "closed")
        for part in [] if v == "closed" else v if isinstance(v, list) else [v]:
            m = re.fullmatch(r"([01]\d|2[0-3]):([0-5]\d) ?[-–] ?([01]\d|2[0-4]):([0-5]\d)", str(part))
            a, b = (int(m[1]) * 60 + int(m[2]), int(m[3]) * 60 + int(m[4])) if m else (0, 0)
            b += 1440 if b < a else 0                   # past midnight
            if a == b or b > a + 1440 or (m and m[3] == "24" and m[4] != "00") or (spans and a < spans[-1][1]):
                r.problems.append(f"[hours]: {day}: \"09:00-18:00\", a list of such spans in order, or \"closed\"")
                break
            spans.append((a, b))
        out[day] = spans
    return out


def _pages(r: Reader, raw: list[dict]) -> list[Page]:
    pages, used = [], set()
    for n, p in enumerate(raw):
        where = f"page {n + 1}"
        r.known(p, {"id", "slug", "title", "about", "lead", "section", "image", "alt"}, where)
        title = r.text(p, "title", where, True)
        slug = r.text(p, "slug", where) or {x: slugify(title[x]) for x in r.languages}
        for x in r.languages:
            if n and not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", slug[x]):
                r.problems.append(f"{where}: slug: small letters, digits and '-' are needed for {x}")
            if n and ((x, slug[x]) in used or (slug[x] in r.languages) or slug[x] == "files"):
                r.problems.append(f"{where}: slug: {slug[x]!r} is already used")
            used.add((x, slug[x]))
        sections = [_section(r, s, f"{where}, section {i}") for i, s in enumerate(r.tables(p, "section", where) if "section" in p or n else [], 1)]
        pid = r.plain(p, "id", where) or slugify(title[r.languages[0]])
        if pid in {q.id for q in pages}:
            r.problems.append(f"{where}: id: {pid!r} is already used")
        pages.append(Page(pid, dict.fromkeys(r.languages, "") if n == 0 else slug, title, r.text(p, "about", where, True), r.text(p, "lead", where), sections,
                          r.picture(p, "image", where), r.text(p, "alt", where, bool(p.get("image")))))
    ids = {p.id for p in pages}
    for p in pages:
        for s in p.sections:
            for t in [*s.text.values(), *(v for i in s.items for v in i.values())]:
                for target in {m for v in t.values() for m in re.findall(r"\]\(page:([^)]*)\)", v)} - ids:
                    r.problems.append(f"page {p.id!r}: there is no page {target!r} to link to; there are {', '.join(sorted(ids))}")
    return pages


def _section(r: Reader, s: dict, where: str) -> Section:
    kind = s.get("kind", "text")
    if kind not in KINDS:
        r.problems.append(f"{where}: kind: one of {', '.join(KINDS)}")
        return Section("text", None, {}, [], [])
    r.known(s, {"kind", "title"} | KINDS[kind], where)
    out = Section(kind, r.text(s, "title", where, kind != "text"), {}, [], [])
    if kind == "text":
        out.text["body"] = r.text(s, "body", where, True)
        if s.get("image"):
            out.text["alt"] = r.text(s, "alt", where, True)
            out.pictures = [p for p in [r.picture(s, "image", where)] if p]
    elif kind == "form":
        out.action = r.link(s, "action", where)
        if not out.action:
            r.problems.append(f"{where}: action: the https address of your form service is needed; a site of files cannot receive messages itself")
    if s.get("note") is not None:
        out.text["note"] = r.text(s, "note", where)
    if kind in ITEMS:
        must, may = ITEMS[kind]
        for i, item in enumerate(r.tables(s, "items", where), 1):
            at = f"{where}, item {i}"
            r.known(item, must | may, at)
            out.items.append({k: t for k in sorted((must | may) - SECRET) if (t := r.text(item, k, at, k in must)) is not None})
            if "image" in must:
                pic = r.picture(item, "image", at)
                if pic:
                    out.pictures.append(pic)
                elif not item.get("image"):
                    r.problems.append(f"{at}: image: a file name is needed")
    return out
