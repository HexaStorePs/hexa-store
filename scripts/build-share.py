"""
Writes one page per game in g/<id>.html, plus sitemap.xml.

Each page is a small real page (cover, prices, screenshots, similar games) that
Google can index, and its <meta> tags give Facebook / Messenger / WhatsApp the
game's own title, price and cover when a link is shared.  Buttons lead into the
store, opened on that game.

Run after scripts/build-data.mjs:  python3 scripts/build-share.py
"""
import datetime
import html
import json
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(ROOT, "site.config.json"), encoding="utf-8") as f:
    CFG = json.load(f)
with open(os.path.join(ROOT, "data", "games.json"), encoding="utf-8") as f:
    GAMES = json.load(f)["games"]

BASE = (CFG.get("siteUrl") or "https://hexastoreps.github.io/hexa-store/").rstrip("/") + "/"
CUR = CFG.get("currency") or "ج"
SITE = CFG.get("siteName") or "HEXA STORE"
GC = CFG.get("goatcounter")
OUT = os.path.join(ROOT, "g")
SLOTS = [
    ("ps5", "Primary PS5", "تشتغل على بروفايلك على PS5، وتلعب من غير نت"),
    ("ps4", "Primary PS4", "تشتغل على بروفايلك على PS4، وتلعب من غير نت"),
    ("sec", "Secondary", "أرخص بفرق كبير، بتلعب من الحساب اللي بنسلّمهولك والنت شغال"),
    ("full", "Full Account", "الأكونت كله بتاعك"),
]
SUB_D = {"ps5": "الاشتراك يتفعّل على بروفايلك على PS5", "ps4": "الاشتراك يتفعّل على بروفايلك على PS4",
         "sec": "أرخص، بتستخدم الاشتراك من الحساب اللي بنسلّمهولك"}
e = lambda s: html.escape(str(s), quote=True)
money = lambda v: f"{v:,.0f}"


def with_w(url, w):
    return url + ("&" if "?" in url else "?") + f"w={w}"


def priced(g):
    return any(v is not None for v in (g.get("prices") or {}).values())


def low(g):
    return min(v for v in g["prices"].values() if v is not None)


def similar(g, pool):
    gs = set(g.get("genres") or [])
    if g.get("subscription") or not gs:
        return []
    me = low(g)
    c = [x for x in pool if x is not g and not x.get("subscription") and x.get("cover") and gs & set(x.get("genres") or [])]
    c.sort(key=lambda x: (-len(gs & set(x.get("genres") or [])), abs(low(x) - me), x["name"]))
    return c[:6]


def page(g, pool):
    gid, name = g["id"], g["name"]
    sub = bool(g.get("subscription"))
    pr = g["prices"]
    plats = [p for p in ("PS5", "PS4") if p in (g.get("platforms") or [])]
    ptxt = " و ".join(plats) or "PlayStation"
    m = low(g)
    if sub:
        desc = f"اشتراك {name} بـ {money(m)} {CUR} من {SITE}. تستلمه فورًا وعليه ضمان."
    else:
        desc = f"اشتري {name} على {ptxt} من {money(m)} {CUR} بس. Primary أو Secondary، تستلمها فورًا وعليها ضمان سنة من {SITE}."
    cover = g.get("cover") or "assets/logo.png"
    remote = cover.startswith("http")
    og_img = with_w(cover, 1200) if remote else BASE + cover
    cov = with_w(cover, 440) if remote else "../" + cover
    shots = (g.get("shots") or [])[:4]
    bg = with_w(shots[0], 1280) if shots else (with_w(cover, 1000) if remote else "")
    store = f"../#g={gid}"
    url = BASE + "g/" + gid + ".html"
    genres = [x for x in (g.get("genres") or []) if x != "اشتراك"]

    opts = "".join(
        f'<a class="opt" href="{e(store)}"><span class="l">{label}</span>'
        f'<span class="p">{money(pr[k])}<small>{e(CUR)}</small></span>'
        f'<span class="d">{d}</span><span class="go">{"اطلبه" if sub else "اطلبها"} ←</span></a>'
        for k, label, d in [(k, l, SUB_D.get(k, d) if sub else d) for k, l, d in SLOTS] if pr.get(k) is not None
    )
    tags = "".join(f'<span class="tag p">{p}</span>' for p in plats) + "".join(f'<span class="tag">{e(t)}</span>' for t in genres)
    shots_html = "".join(f'<img src="{e(with_w(u, 640))}" alt="{e(name)} صورة {i + 1}" loading="lazy" />' for i, u in enumerate(shots))
    sim = similar(g, pool)
    sim_html = "".join(
        f'<a href="{e(x["id"])}.html"><img src="{e(with_w(x["cover"], 300))}" alt="{e(x["name"])}" loading="lazy" />'
        f'<span>{e(x["name"])}</span><em>من {money(low(x))} {e(CUR)}</em></a>'
        for x in sim
    )
    ld = {
        "@context": "https://schema.org", "@type": "Product", "name": name, "image": og_img, "description": desc,
        "brand": {"@type": "Brand", "name": SITE}, "url": url,
        "offers": {"@type": "AggregateOffer", "priceCurrency": "EGP", "lowPrice": m,
                   "highPrice": max(v for v in pr.values() if v is not None),
                   "offerCount": sum(1 for v in pr.values() if v is not None), "availability": "https://schema.org/InStock"},
    }
    gc = f'<script data-goatcounter="https://{GC}.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>' if GC else ""
    return f"""<!doctype html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
<title>{e(name)} | {e(SITE)}</title>
<meta name="description" content="{e(desc)}" />
<link rel="canonical" href="{e(url)}" />
<meta property="og:type" content="product" />
<meta property="og:site_name" content="{e(SITE)}" />
<meta property="og:title" content="{e(name)} | {e(SITE)}" />
<meta property="og:description" content="{e(desc)}" />
<meta property="og:image" content="{e(og_img)}" />
<meta property="og:url" content="{e(url)}" />
<meta property="og:locale" content="ar_EG" />
<meta name="twitter:card" content="summary_large_image" />
<meta name="theme-color" content="#07061a" />
<link rel="icon" href="../assets/favicon.png" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;700;800&display=swap" rel="stylesheet" />
<style>@font-face{{font-family:"PS2P";src:url(../assets/PressStart2P-latin.woff2) format("woff2");font-display:swap}}</style>
<link rel="stylesheet" href="../assets/game.css" />
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head><body>
<header class="top"><div class="wrap">
  <a class="brand" href="../"><img src="../assets/logo.png" alt="{e(SITE)}" /><span>HEXA <b>STORE</b></span></a>
  <a class="all" href="../">كل الألعاب</a>
</div></header>
<section class="hero">{f'<div class="bg" style="background-image:url({e(json.dumps(bg))})"></div>' if bg else ""}<div class="wrap">
  <img class="cov" src="{e(cov)}" alt="{e(name)}" />
  <div>
    <div class="crumb"><a href="../">{e(SITE)}</a> › {"اشتراكات PS Plus" if sub else (e(genres[0]) if genres else "ألعاب")}</div>
    <h1>{e(name)}</h1>
    <div class="tags">{tags}</div>
    <div class="from">تبدأ من <b>{money(m)}</b>{e(CUR)}</div>
  </div>
</div></section>
<main class="wrap">
  <p class="lead">{e(desc)}</p>
  <h2>اختار نسختك</h2>
  <div class="opts">{opts}</div>
  <a class="cta" href="{e(store)}">🛒 {"اطلبه" if sub else "اطلبها"} دلوقتي</a>
  {f'<h2>صور من اللعبة</h2><div class="shots">{shots_html}</div>' if shots_html else ""}
  <h2>ليه تشتري من {e(SITE)}؟</h2>
  <div class="why">
    <div><b>⚡ تستلم فورًا</b>بتطلب على ماسنجر أو واتساب وبتستلم الأكونت في دقايق.</div>
    <div><b>🛡️ ضمان سنة</b>على كل الأكونتات ضد الباند وأي مشكلة في الأكونت.</div>
    <div><b>♾️ دعم فني مدى الحياة</b>لو الأكونت خرج من جهازك بنرجّعهولك في ثواني.</div>
  </div>
  {f'<h2>ألعاب شبهها</h2><div class="sim">{sim_html}</div>' if sim_html else ""}
</main>
<footer><div class="wrap">{e(SITE)}: {e(CFG.get("slogan") or "")} · <a href="../">شوف كل الألعاب</a></div></footer>
{gc}
</body></html>
"""


if os.path.isdir(OUT):
    shutil.rmtree(OUT)
os.makedirs(OUT)
n = 0
POOL = [g for g in GAMES if priced(g)]
for g in POOL:
    with open(os.path.join(OUT, g["id"] + ".html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(page(g, POOL))
    n += 1
print(f"game pages: {n}")

# sitemap: the store + every game page, so Google finds them
today = datetime.date.today().isoformat()
urls = [BASE] + [BASE + "g/" + g["id"] + ".html" for g in POOL]
with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8", newline="\n") as f:
    f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
    f.write("".join(f"  <url><loc>{html.escape(u)}</loc><lastmod>{today}</lastmod></url>\n" for u in urls))
    f.write("</urlset>\n")
print(f"sitemap: {len(urls)} urls")
