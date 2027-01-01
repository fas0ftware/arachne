# Arachne

![Version](https://img.shields.io/badge/version-0.3.0-blue)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)
![License](https://img.shields.io/badge/license-MIT-green)

Weaves the website of a small business from one text file: several pages, several languages, opening hours, prices, questions, pictures
and a contact form. The result is plain files without JavaScript that any host can serve. Named after the weaver of Greek myth.

![The first page of a made-up workshop](docs/site.png)

*The workshop in the picture is made up (`demo`).*

![A barber, a café and a garage, each with a picture at the top](docs/shops.png)

*The same program with a picture at the top: `demo --shop barber`, `cafe` and `garage`. All three are made up, and in Turkish.*

## Start

```sh
git clone https://github.com/fas0ftware/arachne && cd arachne
python3 -m arachne demo shop                              # a site file and three pictures to begin with
python3 -m arachne build shop/site.toml -o shop/public
python3 -m arachne show shop/public                       # http://127.0.0.1:8760/
```

Then change `shop/site.toml` and build again. Put the folder `public` on GitHub Pages, Netlify or your own server.

## The site file

```toml
url = "https://shop.example"
languages = ["en", "tr"]            # the first one is at the root, the other in /tr/
colour = "#12564a"                  # all other shades follow from it
letters = "plain"                   # headings: "plain" or "book"

[business]
name = "Bell Bikes"
phone = "0555 000 00 00"
whatsapp = "+90 555 000 00 00"

[hours]                             # days that are not here are closed
tue = "09:00-18:30"
thu = ["09:00-13:00", "14:00-20:30"]

[[page]]
title = { en = "Prices", tr = "Fiyatlar" }
about = { en = "What a repair costs.", tr = "Onarım ne kadar tutar." }     # for search engines
image = "bench.jpg"                 # may be left out; stands at the top, next to the title
alt = { en = "The workbench", tr = "Tezgâh" }

[[page.section]]
kind = "prices"
title = { en = "Repair", tr = "Onarım" }
items = [{ name = { en = "Flat tyre", tr = "Patlak lastik" }, price = "150 TL" }]
```

A text is either the same for all languages or a table with one for each. A missing translation is named, and nothing is written until
it is there.

| `kind` | |
|---|---|
| `text` | `body` with paragraphs, `- ` lists, `**bold**`, `[links](https://...)` and `[pages](page:prices)`; perhaps `image` + `alt` |
| `prices` | `items` with `name`, `price` and perhaps `about`; perhaps a `note` |
| `steps`, `questions` | `items` with `name` and `about` |
| `pictures` | `items` with `image` and `alt` |
| `form` | `action`: the address of your form service, because plain files cannot receive messages |

`tr` and `en` are built in. For another language give its words in `[words.de]`; `check` lists them.

## What you do not have to think about

- **Colours:** shades are moved until every text has a contrast of at least 4.5 to 1, by day and in dark mode.
- **Photos:** the place, time and camera that a phone or a photo program writes into JPEG, PNG and WebP are removed. Which side is up is kept.
- **Search engines:** titles, descriptions, `hreflang`, a sitemap, and address and opening hours as schema.org data.
- **Speed:** no script and no web font. The made-up site with 6 pages is 43 KB in all.
- **Safety:** a strict content security policy in every page; no text of the site file can become code.
- **Your files:** a build removes only what an earlier build wrote. A folder with other things in it is refused.

## Limits

- One design with two kinds of headings. It adapts to the colour, the picture at the top and the content, but it is not a page builder.
- Pictures are not made smaller; it says when one is too large. GIF and SVG are published as they are.
- Headers such as `X-Frame-Options` and compression are up to the server.

## How it was checked

[Aletheia](https://github.com/fas0ftware/aletheia) found nothing to fix in links, search engines and accessibility. The cleaned photos were
compared with the originals pixel by pixel on 300 random JPEGs with Pillow and on 200 random PNG and WebP files with ImageMagick. 1,500 random colours were tried for contrast.

```sh
pip install -r requirements-dev.txt
python -m pytest -q
```

## License

MIT
