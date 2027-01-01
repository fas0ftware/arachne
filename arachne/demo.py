"""A made-up bicycle workshop: the site file and its pictures."""
from __future__ import annotations

import math
import shutil
from pathlib import Path

SITE = '''\
url = "https://zil-bisiklet.example"
languages = ["tr", "en"]              # the first one is at the root, the others in /en/ and so on
colour = "#12564a"                    # every other shade follows from this one

[business]
name = "Zil Bisiklet"
kind = "BikeStore"                    # a type of schema.org, for search engines
phone = "0555 000 00 00"
whatsapp = "+90 555 000 00 00"
email = "atolye@zil-bisiklet.example"
street = "Örnek Sokak 12"
city = "İzmir"
country = "TR"

[hours]                               # days that are not here are closed
tue = "09:00-18:30"
wed = "09:00-18:30"
thu = ["09:00-13:00", "14:00-20:30"]
fri = "09:00-18:30"
sat = "10:00-16:00"

# ---------------------------------------------------------------- first page
[[page]]
id = "home"
title = { tr = "Sabah bırak, akşam pedalla", en = "Drop it off in the morning, ride home at night" }
about = { tr = "İzmir'de bisiklet bakımı ve onarımı: aynı gün teslim, fiyatlar baştan belli.", en = "Bicycle service and repair in Izmir: ready the same day, at prices you know beforehand." }
lead = { tr = "Bisikletinin nesi olduğunu tezgâhta birlikte buluruz. Fiyatı duymadan hiçbir vidaya dokunmayız.", en = "We find out what is wrong together, at the bench. We touch no screw before you have heard the price." }

[[page.section]]
kind = "steps"
title = { tr = "Nasıl işliyor", en = "How it works" }
items = [
  { name = { tr = "Getir", en = "Bring it" }, about = { tr = "Randevu gerekmez. Öğleden önce gelen bisiklet aynı gün biter.", en = "No appointment needed. A bike that arrives before noon is ready the same day." } },
  { name = { tr = "Fiyatı duy", en = "Hear the price" }, about = { tr = "On dakikada bakar, ne gerektiğini ve tutarını söyleriz.", en = "We look for ten minutes, then say what it needs and what it costs." } },
  { name = { tr = "Dene ve al", en = "Try it and go" }, about = { tr = "Teslimde sokakta bir tur atarsın. İçine sinmeyen yeri hemen düzeltiriz.", en = "Take a turn down the street. What does not feel right we fix at once." } },
]

[[page.section]]
title = { tr = "Tezgâhın arkasında iki kişiyiz", en = "Two of us behind the bench" }
body = { tr = """
2014'ten beri şehir bisikletleri, katlanırlar ve çocuk bisikletleri onarıyoruz. Yarış bisikletinin elektronik vitesine bakmıyoruz; onu iyi yapan birini tanıyoruz, adresini veririz.

- Eski parçanı geri veririz
- Yaptığımız işe **6 ay** arkasında dururuz

Ne kadar tutacağını merak ediyorsan [fiyatlara bak](page:prices).""", en = """
Since 2014 we have repaired city bikes, folding bikes and children's bikes. We do not service electronic racing gears; we know someone who does it well and will give you the address.

- You get your old part back
- We stand behind our work for **6 months**

To see what it will cost, [look at the prices](page:prices).""" }
image = "bike.svg"
alt = { tr = "Çizim: yeşil bir şehir bisikleti", en = "Drawing: a green city bike" }

[[page.section]]
kind = "questions"
title = { tr = "Sık sorulanlar", en = "What people ask" }
items = [
  { name = { tr = "Bisikletim eve gelip alınır mı?", en = "Can you pick up my bike?" }, about = { tr = "Evet, Bornova ve Karşıyaka'dan salı ve perşembe günleri alırız.", en = "Yes, from Bornova and Karşıyaka on Tuesdays and Thursdays." } },
  { name = { tr = "Başka yerden aldığım parçayı takar mısınız?", en = "Do you fit parts I bought elsewhere?" }, about = { tr = "Takarız. Garanti o zaman yalnız işçilik için geçerli.", en = "We do. The guarantee then covers only our work." } },
]

# ---------------------------------------------------------------- prices
[[page]]
id = "prices"
title = { tr = "Fiyatlar", en = "Prices" }
about = { tr = "Zil Bisiklet'te bakım ve onarım fiyatları.", en = "Prices for service and repair at Zil Bisiklet." }
lead = { tr = "Parça ücreti ayrıca yazılmadıysa fiyata dahildir.", en = "Parts are included unless it says otherwise." }

[[page.section]]
kind = "prices"
title = { tr = "Bakım", en = "Service" }
note = { tr = "Fiyatlar 2026 yılı içindir ve KDV dahildir.", en = "Prices are for 2026 and include VAT." }
items = [
  { name = { tr = "Küçük bakım", en = "Small service" }, about = { tr = "Fren ve vites ayarı, zincir yağı, lastik havası", en = "Brakes and gears adjusted, chain oiled, tyres pumped" }, price = "600 TL" },
  { name = { tr = "Büyük bakım", en = "Full service" }, about = { tr = "Hepsi sökülür, temizlenir, yeniden kurulur", en = "Everything taken apart, cleaned and put together again" }, price = "1.900 TL" },
  { name = { tr = "Çocuk bisikleti", en = "Children's bike" }, about = { tr = "Tek vitesli, 20 jant ve altı", en = "One gear, wheels up to 20 inches" }, price = "350 TL" },
]

[[page.section]]
kind = "prices"
title = { tr = "Onarım", en = "Repair" }
items = [
  { name = { tr = "Patlak lastik", en = "Flat tyre" }, about = { tr = "Beklerken yapılır", en = "Done while you wait" }, price = "150 TL" },
  { name = { tr = "Jant düzeltme", en = "Wheel straightened" }, price = "400 TL" },
  { name = { tr = "Zincir değişimi", en = "New chain" }, about = { tr = "Zincirin fiyatı eklenir", en = "Plus the price of the chain" }, price = "250 TL" },
]

# ---------------------------------------------------------------- contact
[[page]]
id = "write"
title = { tr = "Bize yaz", en = "Write to us" }
about = { tr = "Zil Bisiklet'e soru sor.", en = "Ask Zil Bisiklet a question." }

[[page.section]]
kind = "form"
title = { tr = "Bisikletinin nesi var?", en = "What is wrong with your bike?" }
action = "https://forms.example/zil"      # the address your form service gives you
note = { tr = "Aynı gün içinde cevap veririz.", en = "We answer the same day." }

[[page.section]]
kind = "pictures"
title = { tr = "Atölyeden", en = "From the workshop" }
items = [
  { image = "wheel.svg", alt = { tr = "Çizim: bir tekerlek", en = "Drawing: a wheel" } },
  { image = "bell.svg", alt = { tr = "Çizim: bir bisiklet zili", en = "Drawing: a bicycle bell" } },
]
'''


def _wheel(x: int, y: int, r: int) -> str:
    spokes = "".join(f"M{x} {y}L{x + r * math.cos(a):.1f} {y + r * math.sin(a):.1f}" for a in (math.pi * i / 9 for i in range(18)))
    return f'<path d="{spokes}" stroke="#7fa79e" stroke-width="1.5"/><circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="#0b1512" stroke-width="{r // 11}"/><circle cx="{x}" cy="{y}" r="7" fill="#0b1512"/>'


def _svg(body: str, ground: str) -> str:
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 600" fill="none" stroke-linecap="round" stroke-linejoin="round"><rect width="800" height="600" fill="{ground}"/>{body}</svg>\n'


PICTURES = {
    "bike.svg": _svg('<path d="M0 497H800" stroke="#9dbdb5" stroke-width="3"/>' + _wheel(215, 380, 115) + _wheel(585, 380, 115)
                     + '<g stroke="#12564a" stroke-width="15"><path d="M215 380L385 390L335 215M340 235C400 330 470 330 545 235M385 390L545 235M530 185L585 380"/></g><path d="M215 380L335 215" stroke="#12564a" stroke-width="10"/>'
                     '<g stroke="#0b1512" stroke-width="13"><path d="M335 215L325 175M285 172H365M530 185L520 140C490 125 465 135 450 150M385 390L410 440M392 442H432"/></g><circle cx="385" cy="390" r="27" stroke="#0b1512" stroke-width="7"/>'
                     '<path d="M215 372L385 363M215 388L385 417" stroke="#0b1512" stroke-width="3"/><path d="M505 132A17 17 0 0 1 539 132Z" fill="#e8b51d"/>', "#dcebe7"),
    "wheel.svg": _svg(_wheel(400, 300, 230), "#dcebe7"),
    "bell.svg": _svg('<path d="M120 455H680" stroke="#0b1512" stroke-width="34"/><path d="M230 420A170 170 0 0 1 570 420Z" fill="#e8b51d"/><path d="M280 400A125 125 0 0 1 345 300" stroke="#fff3c4" stroke-width="13"/>'
                     '<circle cx="400" cy="238" r="19" fill="#0b1512"/><path d="M570 412L640 372" stroke="#0b1512" stroke-width="15"/>', "#12564a"),
}


SHOPS = ("bikes", "barber", "cafe", "garage")


def make(folder: Path, shop: str = "bikes") -> Path:
    """Fills a new folder and returns the path of the site file."""
    if shop != "bikes":
        shutil.copytree(Path(__file__).parent / "shops" / shop, folder)
        return folder / "site.toml"
    folder.mkdir(parents=True)
    for name, text in PICTURES.items():
        (folder / name).write_text(text, encoding="utf-8")
    site = folder / "site.toml"
    site.write_text(SITE, encoding="utf-8")
    return site
