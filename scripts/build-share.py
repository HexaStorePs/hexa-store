"""
Writes one tiny page per game in g/<id>.html.

Facebook, Messenger and WhatsApp never run the site's JavaScript, so a shared
"#g=..." link always showed the generic preview.  These pages carry the game's
own title, price and cover in their <meta> tags, then send the visitor straight
on to the game inside the store.

Run after scripts/build-data.mjs:  python3 scripts/build-share.py
"""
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
OUT = os.path.join(ROOT, "g")


def with_w(url, w):
    return url + ("&" if "?" in url else "?") + f"w={w}"


def page(g):
    gid = g["id"]
    name = g["name"]
    prices = [v for v in (g.get("prices") or {}).values() if v is not None]
    plats = " و ".join(p for p in ("PS5", "PS4") if p in (g.get("platforms") or [])) or "PlayStation"
    if g.get("subscription"):
        desc = f"اشتراك {name} من {min(prices):,} {CUR}. اطلبه من {SITE} وتستلمه فورًا."
    else:
        desc = f"{name} على {plats} من {min(prices):,} {CUR}. اطلبها من {SITE} وتستلمها فورًا، وعليها ضمان."
    cover = g.get("cover") or "assets/logo.png"
    img = with_w(cover, 1200) if cover.startswith("http") else BASE + cover
    e = lambda s: html.escape(str(s), quote=True)
    target = f"../#g={gid}"
    return f"""<!doctype html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8" />
<title>{e(name)} | {e(SITE)}</title>
<meta name="description" content="{e(desc)}" />
<meta property="og:type" content="product" />
<meta property="og:site_name" content="{e(SITE)}" />
<meta property="og:title" content="{e(name)} | {e(SITE)}" />
<meta property="og:description" content="{e(desc)}" />
<meta property="og:image" content="{e(img)}" />
<meta property="og:url" content="{e(BASE + 'g/' + gid + '.html')}" />
<meta property="og:locale" content="ar_EG" />
<meta name="twitter:card" content="summary_large_image" />
<meta name="robots" content="noindex" />
<link rel="canonical" href="{e(BASE + '#g=' + gid)}" />
<meta http-equiv="refresh" content="0;url={e(target)}" />
<script>location.replace({json.dumps(target)})</script>
</head><body style="background:#07061a;color:#f4f1ff;font-family:sans-serif;text-align:center;padding:48px">
<a href="{e(target)}" style="color:#ffc83d">افتح {e(name)} على {e(SITE)}</a>
</body></html>
"""


if os.path.isdir(OUT):
    shutil.rmtree(OUT)
os.makedirs(OUT)
n = 0
for g in GAMES:
    if not any(v is not None for v in (g.get("prices") or {}).values()):
        continue
    with open(os.path.join(OUT, g["id"] + ".html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(page(g))
    n += 1
print(f"share pages: {n}")
