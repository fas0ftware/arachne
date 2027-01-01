"""Everything that is seen follows from one colour. Shades are moved until text on them is easy to read."""
from __future__ import annotations

READ = 4.6                  # a little over the 4.5 that WCAG AA asks for

LETTERS = {"plain": '"Avenir Next Condensed","Bahnschrift","Roboto Condensed","Noto Sans Condensed","Arial Narrow",system-ui,sans-serif;font-stretch:condensed;font-weight:700',
           "book": '"Iowan Old Style","Palatino Linotype",Palatino,"Noto Serif",Georgia,serif;font-weight:600'}

RGB = tuple[float, float, float]


def rgb(h: str) -> RGB:
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def hexa(c: RGB) -> str:
    return "#" + "".join(f"{round(v):02x}" for v in c)


def mix(a: str, b: str, part: float) -> str:
    return hexa(tuple(x + (y - x) * part for x, y in zip(rgb(a), rgb(b), strict=True)))


def light(h: str) -> float:
    r, g, b = (v / 255 / 12.92 if v / 255 <= 0.04045 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    x, y = sorted((light(a), light(b)))
    return (y + 0.05) / (x + 0.05)


def towards(colour: str, goal: str, *grounds: str) -> str:
    """The first shade on the way to the goal that can be read on every ground."""
    for i in range(101):
        c = mix(colour, goal, i / 100)
        if min(contrast(c, g) for g in grounds) >= READ:
            return c
    return goal


def moved(colour: str) -> bool:
    return contrast(colour, "#ffffff") < READ


def shades(colour: str) -> dict[str, dict[str, str]]:
    paper, soft = "#ffffff", mix("#ffffff", colour, 0.08)
    night, dusk = mix("#000000", colour, 0.10), mix("#000000", colour, 0.20)
    ink = towards(mix(colour, "#000000", 0.80), "#000000", soft)
    snow = mix("#ffffff", colour, 0.10)
    on = max((ink, "#ffffff"), key=lambda c: contrast(c, colour))
    if contrast(on, colour) < READ:
        on = max(("#000000", "#ffffff"), key=lambda c: contrast(c, colour))
    return {"day": {"paper": paper, "soft": soft, "ink": ink, "quiet": towards(mix(ink, "#ffffff", 0.40), "#000000", paper, soft), "line": mix(paper, ink, 0.22),
                    "link": towards(colour, "#000000", paper, soft), "field": colour, "on": on, "track": mix(colour, on, 0.22)},
            "night": {"paper": night, "soft": dusk, "ink": snow, "quiet": towards(mix(snow, night, 0.35), "#ffffff", night, dusk), "line": mix(night, snow, 0.28),
                      "link": towards(colour, "#ffffff", night, dusk), "field": colour, "on": on, "track": mix(colour, on, 0.22)}}


def css(colour: str, letters: str = "plain") -> str:
    s = shades(colour)

    def block(v: dict[str, str]) -> str:
        return "".join(f"--{k}:{c};" for k, c in v.items())
    return f":root{{color-scheme:light dark;{block(s['day'])}}}\n@media(prefers-color-scheme:dark){{:root{{{block(s['night'])}}}}}\n" + STYLE.replace("LETTERS", LETTERS[letters])


STYLE = """\
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%;scroll-behavior:smooth}
body{margin:0;background:var(--paper);color:var(--ink);font:1.0625rem/1.6 system-ui,"Segoe UI",Roboto,"Noto Sans",sans-serif}
h1,h2,.brand,.price{font-family:LETTERS}
h1{font-size:clamp(2.5rem,1.4rem + 5vw,5.25rem);line-height:1;margin:0;letter-spacing:-.015em;text-wrap:balance;overflow-wrap:break-word}
h2{font-size:clamp(1.75rem,1.4rem + 1.4vw,2.5rem);line-height:1.1;margin:0 0 1.25rem;text-wrap:balance;overflow-wrap:break-word}
h3{font-size:1.125rem;line-height:1.35;margin:0}
p,ul{margin:0 0 1em;max-width:66ch}
ul{padding-left:1.2em}
a{color:var(--link);text-underline-offset:.18em;text-decoration-thickness:.08em}
a:hover{text-decoration-thickness:.16em}
:focus-visible{outline:3px solid currentColor;outline-offset:3px}
img{display:block;max-width:100%;height:auto}
.wide{width:min(72rem,100% - 2.5rem);margin-inline:auto}
.skip{position:absolute;left:-99rem}
.skip:focus{left:1rem;top:1rem;z-index:2;padding:.5rem 1rem;background:var(--paper)}
.field{background:var(--field);color:var(--on)}
.field a{color:inherit}
.top{display:flex;flex-wrap:wrap;gap:.25rem 1.75rem;align-items:baseline;padding-block:1rem}
.brand{font-size:1.375rem;text-decoration:none;margin-right:auto;padding-block:.35rem}
.top nav{display:flex;flex-wrap:wrap;gap:0 1.5rem}
.top nav a{padding-block:.5rem;text-decoration:none}
.top nav a:hover,.top nav [aria-current]{text-decoration:underline;text-decoration-thickness:.16em}
.hero{display:grid;gap:2.5rem 4rem;padding-block:clamp(2.5rem,7vw,6rem)}
.inner{padding-block:clamp(1.5rem,3vw,2.5rem) clamp(2.5rem,5vw,4rem)}
.inner h1{font-size:clamp(2.25rem,1.4rem + 3.4vw,4rem)}
.hero p{font-size:1.25rem;line-height:1.5;margin:1.5rem 0 0;max-width:38ch}
.pic>img{width:100%;height:100%;max-height:24rem;object-fit:cover}
.acts{display:flex;flex-wrap:wrap;gap:.75rem;margin-top:2rem}
.act{display:inline-block;padding:.7rem 1.25rem;border:2px solid currentColor;border-radius:.3rem;font:inherit;font-weight:600;text-decoration:none;cursor:pointer}
.field .act:first-child{background:var(--on);color:var(--field);border-color:var(--on)}
.act:hover{text-decoration:underline}
.week{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
.week caption{text-align:left;font-weight:600;padding-bottom:.6rem}
.week th{font-weight:400;text-align:left;padding:.3rem 1rem .3rem 0;white-space:nowrap;width:1%}
.week td{padding:.3rem 0}
.week td:last-child{padding-left:1rem;white-space:nowrap;width:1%;text-align:right}
.week svg{display:block;width:100%;height:1.1rem}
.week .all{fill:var(--track)}
.week .open{fill:currentColor}
main section{padding-block:clamp(2.5rem,6vw,4.75rem)}
main section+section{padding-top:0}
.pair{display:grid;gap:2rem 4rem}
.board{list-style:none;margin:0;padding:0;max-width:52rem;border-top:2px solid var(--ink)}
.board li{display:grid;grid-template-columns:1fr auto;gap:.1rem 1.5rem;padding:.85rem 0;border-bottom:1px solid var(--line);align-items:baseline}
.board p{margin:0;color:var(--quiet);grid-column:1}
.price{font-size:1.375rem;font-variant-numeric:tabular-nums;grid-column:2;grid-row:1}
.note{color:var(--quiet);margin-top:1rem}
.steps{margin:0;padding:0;list-style:none;counter-reset:s;display:grid;gap:1.75rem 3rem;grid-template-columns:repeat(auto-fit,minmax(min(15rem,100%),1fr))}
.steps li{counter-increment:s;border-top:2px solid var(--ink);padding-top:.75rem}
.steps h3::before{content:counter(s) ". "}
.steps p{margin:.35rem 0 0}
details{border-bottom:1px solid var(--line);max-width:52rem}
details:first-of-type{border-top:2px solid var(--ink)}
summary{padding:.9rem 0;font-weight:600;font-size:1.125rem;cursor:pointer}
details p:last-child{margin-bottom:1.25rem}
.pictures{display:grid;gap:1rem;grid-template-columns:repeat(auto-fill,minmax(min(19rem,100%),1fr))}
.pictures img{width:100%;aspect-ratio:4/3;object-fit:cover}
form{display:grid;gap:1.1rem;max-width:34rem}
label{font-weight:600}
input,textarea{display:block;width:100%;margin-top:.35rem;padding:.7rem .8rem;font:inherit;font-weight:400;color:inherit;background:var(--paper);border:1px solid var(--quiet);border-radius:.3rem}
form .act{justify-self:start;background:var(--field);color:var(--on);border-color:var(--field)}
.foot{background:var(--soft);padding-block:clamp(2.5rem,6vw,4rem)}
.foot address{font-style:normal;line-height:1.9}
.foot .week .all{fill:var(--line)}
.foot .week .open{fill:var(--link)}
@media(min-width:56rem){.pic{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));align-items:center}.pic .hero{width:auto;margin:0 3.5rem 0 max(1.25rem,100% - 36rem)}.pic>img{max-height:none;min-height:34rem;max-width:none}.pic h1{font-size:clamp(2.5rem,1.2rem + 3.6vw,4.5rem)}.hero.two{grid-template-columns:minmax(0,1.35fr) minmax(0,1fr);align-items:end}.pair{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
@media print{.top nav,.acts,form{display:none}}
"""
