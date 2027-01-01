"""The HTML of every page."""
from __future__ import annotations

import json
import re
from html import escape as e
from urllib.parse import urlsplit

from .content import DAYS, Page, Picture, Section, Site, good_link

Files = dict[int, str]              # id of a picture -> where it is published


def folder(site: Site, page: Page, lang: str) -> str:
    """Where a page is: '' or 'en/' or 'en/prices/'."""
    return ("" if lang == site.languages[0] else lang + "/") + (page.slug[lang] + "/" if page.slug[lang] else "")


class Weaver:
    def __init__(self, site: Site, files: Files, style: str):
        self.site, self.files, self.style = site, files, style

    # ---------- addresses ----------
    def to(self, lang: str, here: str, target: str) -> str:
        return ("../" * here.count("/") + target) or "./"

    def rich(self, text: str, lang: str, here: str) -> str:
        """Paragraphs, lists with '- ', **bold** and [links](https://... or page:id)."""
        out = []
        for block in re.split(r"\n\s*\n", text):
            lines = [x.strip() for x in block.strip().splitlines()]
            if all(x.startswith("- ") for x in lines):
                out.append("<ul>" + "".join(f"<li>{self.inline(x[2:], lang, here)}</li>" for x in lines) + "</ul>")
            else:
                out.append(f"<p>{self.inline(' '.join(lines), lang, here)}</p>")
        return "\n".join(out)

    def inline(self, text: str, lang: str, here: str) -> str:
        out, at = [], 0
        for m in re.finditer(r"\[([^\]\[]+)\]\(([^()\s]+)\)", text):
            out.append(self.bold(text[at:m.start()]))
            href = self.href(m[2], lang, here)
            out.append(f'<a href="{e(href)}">{self.bold(m[1])}</a>' if href else self.bold(m[0]))
            at = m.end()
        return "".join(out) + self.bold(text[at:])

    def bold(self, text: str) -> str:
        return re.sub(r"\*\*(\S(?:[^*]*\S)?)\*\*", r"<strong>\1</strong>", e(text))

    def href(self, raw: str, lang: str, here: str) -> str:
        if raw.startswith("page:"):
            page = next((p for p in self.site.pages if p.id == raw[5:]), None)
            return self.to(lang, here, folder(self.site, page, lang)) if page else ""
        if good_link(raw, ("https", "http")) or re.fullmatch(r"mailto:[\w.+-]+@[\w.-]+|tel:\+?\d+", raw):
            return raw
        return ""

    # ---------- parts ----------
    def image(self, p: Picture, alt: str, here: str, lazy: bool = True) -> str:
        return f'<img src="{e("../" * here.count("/") + self.files[id(p)])}" alt="{e(alt)}" width="{p.width}" height="{p.height}"' + (' loading="lazy" decoding="async">' if lazy else ">")

    def week(self, lang: str) -> str:
        s, w = self.site, self.site.words[lang]
        spans = [x for v in s.hours.values() for x in v]
        if not spans:
            return ""
        first, last = min(a for a, _ in spans) // 60 * 60, -(-max(b for _, b in spans) // 60) * 60
        rows = []
        for d in DAYS:
            bars = "".join(f'<rect class="open" x="{(a - first) / (last - first) * 100:.2f}" width="{(b - a) / (last - first) * 100:.2f}" height="10"/>' for a, b in s.hours[d])
            said = "<br>".join(f"{clock(a)}–{clock(b)}" for a, b in s.hours[d]) or e(w["closed"])
            rows.append(f'<tr><th scope="row">{e(w[d])}</th><td><svg viewBox="0 0 100 10" preserveAspectRatio="none" aria-hidden="true"><rect class="all" y="4" width="100" height="2"/>{bars}</svg></td><td>{said}</td></tr>')
        return f'<table class="week"><caption>{e(w["hours"])}</caption>{"".join(rows)}</table>'

    def acts(self, lang: str) -> str:
        s, w, out = self.site, self.site.words[lang], []
        if s.phone:
            out.append(f'<a class="act" href="tel:{digits(s.phone)}">{e(w["call"])}: {e(s.phone)}</a>')
        if s.whatsapp:
            out.append(f'<a class="act" href="https://wa.me/{digits(s.whatsapp).lstrip("+")}">{e(w["whatsapp"])}</a>')
        return f'<div class="acts">{"".join(out)}</div>' if out else ""

    def section(self, s: Section, lang: str, here: str) -> str:
        head = f"<h2>{e(s.title[lang])}</h2>" if s.title else ""
        note = f'<p class="note">{self.inline(s.text["note"][lang], lang, here)}</p>' if s.text.get("note") else ""

        def t(item: dict, key: str) -> str:
            return self.inline(item[key][lang], lang, here) if key in item else ""
        if s.kind == "text":
            body = head + self.rich(s.text["body"][lang], lang, here)
            if s.pictures:
                body = f'<div class="pair"><div>{body}</div>{self.image(s.pictures[0], s.text["alt"][lang], here)}</div>'
        elif s.kind == "prices":
            body = head + '<ul class="board">' + "".join(
                f'<li><h3>{t(i, "name")}</h3><span class="price">{t(i, "price")}</span>' + (f'<p>{t(i, "about")}</p>' if "about" in i else "") + "</li>" for i in s.items) + "</ul>" + note
        elif s.kind == "steps":
            body = head + '<ol class="steps">' + "".join(f'<li><h3>{t(i, "name")}</h3><p>{t(i, "about")}</p></li>' for i in s.items) + "</ol>"
        elif s.kind == "questions":
            body = head + "".join(f'<details><summary>{t(i, "name")}</summary>{self.rich(i["about"][lang], lang, here)}</details>' for i in s.items)
        elif s.kind == "pictures":
            body = head + '<div class="pictures">' + "".join(self.image(p, i["alt"][lang], here) for i, p in zip(s.items, s.pictures, strict=True)) + "</div>"
        else:
            w = self.site.words[lang]
            body = head + (f'<form action="{e(s.action)}" method="post"><label>{e(w["name"])}<input name="name" autocomplete="name" required maxlength="100"></label>'
                           f'<label>{e(w["reply"])}<input name="contact" required maxlength="200"></label><label>{e(w["message"])}<textarea name="message" rows="5" required maxlength="4000"></textarea></label>'
                           f'<button class="act">{e(w["send"])}</button></form>') + note
        return f'<section><div class="wide">{body}</div></section>'

    # ---------- a whole page ----------
    def head(self, page: Page, lang: str, here: str) -> str:
        s, first = self.site, page is self.site.pages[0]
        title = f"{s.name}: {page.title[lang]}" if first else f"{page.title[lang]} | {s.name}"
        forms = sorted({"https://" + urlsplit(x.action).netloc for x in page.sections if x.action})
        policy = f"default-src 'none'; img-src 'self'; style-src 'self'; form-action {' '.join(forms) or chr(39) + 'none' + chr(39)}; base-uri 'none'"
        out = ['<meta charset="utf-8">', f'<meta http-equiv="Content-Security-Policy" content="{e(policy, quote=False)}">', '<meta name="viewport" content="width=device-width,initial-scale=1">',
               '<meta name="referrer" content="strict-origin-when-cross-origin">', f"<title>{e(title)}</title>", f'<meta name="description" content="{e(page.about[lang])}">',
               f'<link rel="canonical" href="{e(s.url + "/" + here)}">']
        if len(s.languages) > 1:
            out += [f'<link rel="alternate" hreflang="{x}" href="{e(s.url + "/" + folder(s, page, x))}">' for x in s.languages]
            out.append(f'<link rel="alternate" hreflang="x-default" href="{e(s.url + "/" + folder(s, page, s.languages[0]))}">')
        out += [f'<meta property="og:{k}" content="{e(v)}">' for k, v in (("title", title), ("description", page.about[lang]), ("type", "website"), ("url", s.url + "/" + here), ("locale", lang))]
        if s.share:
            out += [f'<meta property="og:image" content="{e(s.url + "/" + self.files[id(s.share)])}">', '<meta name="twitter:card" content="summary_large_image">']
        up = "../" * here.count("/")
        out += [f'<link rel="icon" href="{up}files/icon.svg" type="image/svg+xml">', f'<link rel="stylesheet" href="{up}{self.style}">']
        if first:
            out.append(f'<script type="application/ld+json">{self.facts(page, lang)}</script>')
        return "\n".join(out)

    def facts(self, page: Page, lang: str) -> str:
        """The business for search engines (schema.org)."""
        s = self.site
        d = {"@context": "https://schema.org", "@type": s.kind, "name": s.name, "url": s.url + "/", "description": page.about[lang], "telephone": s.phone, "email": s.email, "hasMap": s.map}
        if s.street or s.city:
            d["address"] = {k: v for k, v in {"@type": "PostalAddress", "streetAddress": s.street, "addressLocality": s.city, "addressCountry": s.country}.items() if v}
        if s.share:
            d["image"] = s.url + "/" + self.files[id(s.share)]
        names = dict(zip(DAYS, ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"), strict=True))
        d["openingHoursSpecification"] = [{"@type": "OpeningHoursSpecification", "dayOfWeek": names[k], "opens": clock(a), "closes": "23:59" if b == 1440 else clock(b)}
                                          for k, v in s.hours.items() for a, b in v]
        return json.dumps({k: v for k, v in d.items() if v}, ensure_ascii=False).replace("<", "\\u003c")

    def top(self, page: Page | None, lang: str, here: str, base: str = "") -> str:
        s, w = self.site, self.site.words[lang]

        def link(p: Page, x: str) -> str:
            return e(base + folder(s, p, x) if base else self.to(x, here, folder(s, p, x)))
        menu = "".join(f'<a href="{link(p, lang)}"' + (' aria-current="page"' if p is page else "") + f">{e(p.title[lang])}</a>" for p in s.pages[1:])
        other = "".join(f'<a href="{link(page or s.pages[0], x)}" lang="{x}" hreflang="{x}">{x.upper()}</a>' for x in s.languages if x != lang)
        return (f'<div class="wide top"><a class="brand" href="{link(s.pages[0], lang)}">{e(s.name)}</a>' + (f'<nav aria-label="{e(w["menu"])}">{menu}</nav>' if menu else "")
                + (f'<nav aria-label="{e(w["language"])}">{other}</nav>' if other else "") + "</div>")

    def page(self, page: Page, lang: str) -> str:
        s, w, here = self.site, self.site.words[lang], folder(self.site, page, lang)
        first = page is s.pages[0]
        week = self.week(lang)
        lead = f"<p>{self.inline(page.lead[lang], lang, here)}</p>" if page.lead else ""
        beside = week if first and not page.picture else ""             # with a picture the hours are at the foot, as on the other pages
        hero = f'<div class="wide hero{" two" if beside else ""}{"" if first else " inner"}"><div><h1>{e(page.title[lang])}</h1>{lead}{self.acts(lang) if first else ""}</div>{beside}</div>'
        if page.picture:
            hero += self.image(page.picture, page.alt[lang], here, lazy=False)
        where = ", ".join(x for x in (s.street, s.city) if x)
        lines = [e(where)] if where else []
        if s.map:
            lines.append(f'<a href="{e(s.map)}">{e(w["map"])}</a>')
        if s.phone:
            lines.append(f'<a href="tel:{digits(s.phone)}">{e(s.phone)}</a>')
        if s.email:
            lines.append(f'<a href="mailto:{e(s.email)}">{e(s.email)}</a>')
        foot = f'<div><h2>{e(w["contact"])}</h2><address>{"<br>".join([e(s.name), *lines])}</address></div>' + ("" if beside else week)
        return self.shell(lang, self.head(page, lang, here), self.top(page, lang, here), hero,
                          "\n".join(self.section(x, lang, here) for x in page.sections), foot, " pic" if page.picture else "")

    def shell(self, lang: str, head: str, top: str, hero: str, body: str, foot: str, more: str = "") -> str:
        w = self.site.words[lang]
        return (f'<!doctype html>\n<html lang="{lang}">\n<head>\n{head}\n</head>\n<body>\n<a class="skip" href="#main">{e(w["skip"])}</a>\n<header class="field">{top}</header>\n<main>\n'
                f'<div class="field{more}" id="main" tabindex="-1">{hero}</div>\n{body}\n</main>\n<footer class="foot"><div class="wide pair">{foot}</div></footer>\n</body>\n</html>\n')

    def lost(self) -> str:
        """404.html may be shown at any depth, so its addresses are complete."""
        s, lang = self.site, self.site.languages[0]
        w, base = s.words[lang], s.url + "/"
        head = "\n".join(['<meta charset="utf-8">', '<meta name="viewport" content="width=device-width,initial-scale=1">', '<meta name="robots" content="noindex">', f"<title>{e(w['lost'])} | {e(s.name)}</title>",
                          f'<link rel="stylesheet" href="{e(base + self.style)}">'])
        hero = f'<div class="wide hero"><div><h1>{e(w["lost"])}</h1><p>{e(w["lost_text"])}</p><div class="acts"><a class="act" href="{e(base)}">{e(w["home"])}</a></div></div></div>'
        return self.shell(lang, head, self.top(None, lang, "", base), hero, "", f"<div>{e(s.name)}</div>")


def clock(m: int) -> str:
    return "24:00" if m == 1440 else f"{m // 60 % 24:02d}:{m % 60:02d}"


def digits(phone: str) -> str:
    return ("+" if phone.strip().startswith("+") else "") + re.sub(r"\D", "", phone)
