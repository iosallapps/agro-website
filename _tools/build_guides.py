#!/usr/bin/env python3
"""Guides build for agrondo.com.   python3 _tools/build_guides.py

Sources
  _tools/guides/en/<slug>.html          English body fragment of each guide
  _tools/guides/<lang>/<slug>.html      the same guide in <lang> (file named by the English slug)
  _tools/guides/i18n/<lang>.json        per language: ui strings, guides index, guide metadata
                                        (slug, title, desc, h1, card), home teaser, optional order

Output
  guides/<slug>/index.html, <lang>/guides/<local-slug>/index.html, the guides index of each
  language, the Guides link in the header and footer of the site pages of every language that has
  guides, the guides teaser on those home pages, the guide URLs in sitemap.xml and the Guides block
  of llms.txt.

The site pages are hand-written files (no generator). Guide pages take their header and footer
from <lang>/support.html (support.html for English), with the links rebuilt for the guide.
Idempotent: run it after every edit of a fragment, a JSON file or a site page, then run
python3 _tools/check_guides.py (must print errors: 0). Bump CSS_V on style changes.
Same recipe as serenityjournalapp.com and appsrankapp.com _tools/build_guides.py.
"""
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "_tools" / "guides"
BASE = "https://agrondo.com"
APP_ID = "6775927132"
STORE = f"https://apps.apple.com/app/id{APP_ID}"
CSS_V = "20261229b"
# One campaign per page type, so Apple's privacy threshold does not hide the numbers.
CT = "web-guide"
BADGE_W40 = {"en": 119.66, "de": 119.66, "es": 119.66, "fr": 126.51, "it": 119.66, "ja": 108.85, "ko": 129.7, "nl": 119.66, "pl": 119.66, "pt-BR": 119.66, "pt-PT": 119.66, "ro": 119.66, "sv": 119.66, "tr": 151.29, "zh-Hans": 108.85, "zh-Hant": 108.85}
BADGE_ALT = {"en": "Download on the App Store",
             "de": "Laden im App Store",
             "es": "Descárgalo en el App Store",
             "fr": "Télécharger dans l’App Store",
             "it": "Scarica su App Store",
             "ja": "App Storeからダウンロード",
             "ko": "App Store에서 다운로드하기",
             "nl": "Download in de App Store",
             "pl": "Pobierz w App Store",
             "pt-BR": "Baixar na App Store",
             "pt-PT": "Descarregar na App Store",
             "ro": "Descarcă din App Store",
             "sv": "Hämta i App Store",
             "tr": "App Store’dan İndirin",
             "zh-Hans": "在 App Store 下载",
             "zh-Hant": "在 App Store 下載"}
LASTMOD = "2026-12-13"
ORG_ID = "https://vistoapps.com/#org"
ORG = {"@type": "Organization", "@id": ORG_ID, "name": "Visto Apps", "url": "https://vistoapps.com"}

# Every language of the site, in the order of its language picker.
SITE_LANGS = ["en", "de", "es", "fr", "it", "nl", "pl", "pt-BR", "pt-PT", "ro", "sv", "tr", "ja", "ko",
              "zh-Hans", "zh-Hant"]
LANG_NAME = {"en": "English", "de": "Deutsch", "es": "Español", "fr": "Français", "it": "Italiano",
             "nl": "Nederlands", "pl": "Polski", "pt-BR": "Português (Brasil)", "pt-PT": "Português (Portugal)",
             "ro": "Română", "sv": "Svenska", "tr": "Türkçe", "ja": "日本語", "ko": "한국어",
             "zh-Hans": "简体中文", "zh-Hant": "繁體中文"}
LOCALE = {"en": "en_US", "de": "de_DE", "es": "es_ES", "fr": "fr_FR", "it": "it_IT", "nl": "nl_NL",
          "pl": "pl_PL", "pt-BR": "pt_BR", "pt-PT": "pt_PT", "ro": "ro_RO", "sv": "sv_SE", "tr": "tr_TR",
          "ja": "ja_JP", "ko": "ko_KR", "zh-Hans": "zh_CN", "zh-Hant": "zh_TW"}
CJK = ("ja", "ko", "zh-Hans", "zh-Hant")

GUIDES_INDEX = {
    "title": "Agrondo Guides: Measure Land and Keep Farm Records",
    "desc": "Step by step guides to measuring land area in acres or hectares on iPhone and Google Maps, finding your acreage, spray records and crop rotation.",
    "h1": "Field and farm record guides",
    "lede": "Plain, step by step answers to the land measuring and farm record questions people search for most. Each guide starts with what you can already do for free, then shows how Agrondo does it on iPhone.",
}
# order = order on the guides index and the home teaser
GUIDES = {
    "measure-land-area-iphone": {
        "title": "How to Measure Land Area on iPhone in Acres",
        "desc": "Measure a field or a plot on your iPhone in acres, hectares or square meters by tracing its boundary on a satellite map, and get the area as you go.",
        "h1": "How to measure land area on iPhone",
        "card": "Trace the boundary on a satellite map and read the area in acres, hectares or square meters.",
    },
    "measure-area-google-maps": {
        "title": "How to Measure Area on Google Maps and Google Earth",
        "desc": "Google Maps measures distance, not area. Here is how to measure the area of a field or a plot for free in Google Earth, and the iPhone way.",
        "h1": "How to measure area on Google Maps",
        "card": "Why Google Maps only gives you a distance, and where the free area tool really is.",
    },
    "how-many-acres-is-my-property": {
        "title": "How Many Acres Is My Property? 3 Ways to Find Out",
        "desc": "Find out how many acres your property or land is: check the deed and the tax record, look it up on a parcel map, or measure it yourself on a map.",
        "h1": "How many acres is my property?",
        "card": "The deed, the county parcel map, or a measurement of your own, and which number to trust.",
    },
    "spray-records": {
        "title": "Spray Records: What to Write Down After Spraying",
        "desc": "What a good spray record holds after every pesticide, herbicide or fertilizer application, a simple template, and how to keep the log on your iPhone.",
        "h1": "Spray records: what to write down after every application",
        "card": "The details worth logging after every application, and a log you will actually keep up.",
    },
    "farm-record-keeping": {
        "title": "Farm Record Keeping: A Simple System for a Season",
        "desc": "A simple farm record keeping system: which records matter, how to log work per field, track costs and harvests, and see the profit of each field.",
        "h1": "Farm record keeping: a simple system that lasts the season",
        "card": "Which records matter, how to log them per field, and how to see what each field made.",
    },
    "crop-rotation-plan": {
        "title": "How to Plan Crop Rotation, With a Simple Example",
        "desc": "Plan a crop rotation for a small farm or a field: the rules that matter, a four year example, and how to keep each field's crop history.",
        "h1": "How to plan a crop rotation",
        "card": "The few rules that matter, a four year example, and a crop history per field.",
    },
}
EN_UI = {
    "updated": "Updated",
    "date": "December 13, 2026",
    "cta_h2": "Measure it once, <em>keep it all season.</em>",
    "cta_lede": "Agrondo draws your fields on a satellite map, gives you the area, and keeps the journal of every field on your iPhone. No account. Free to download.",
    "download": "Download on the App Store",
    "more_guides": "More guides",
    "read_guide": "Read the guide",
    "crumb_guides": "Guides",
    "crumb_aria": "Breadcrumb",
    "langs_label": "Also in",
    "langs_aria": "Languages",
    "toc": "On this page",
    "nav": "Guides",
}
EN_HOME = {"eyebrow": "Guides", "h2": "Field questions, <em>answered.</em>",
           "lede": "Step by step help for measuring land and keeping farm records, with the free way first.",
           "all": "All guides"}


# ---------- helpers ----------
def esc(s):
    return html.escape(s, quote=True)


def load_i18n():
    out = {}
    for lang in SITE_LANGS[1:]:
        f = SRC / "i18n" / f"{lang}.json"
        if f.exists():
            out[lang] = json.loads(f.read_text())
    return out


I18N = load_i18n()


def lang_dir(lang):
    return "" if lang == "en" else "/" + lang


def home_path(lang):
    return "/" if lang == "en" else f"/{lang}/"


def has_guide(slug, lang):
    if lang == "en":
        return True
    return slug in I18N.get(lang, {}).get("guides", {}) and (SRC / lang / f"{slug}.html").exists()


def guide_langs(slug=None):
    langs = [l for l in SITE_LANGS if l == "en" or l in I18N]
    if slug is None:
        return [l for l in langs if l == "en" or any(has_guide(s, l) for s in GUIDES)]
    return [l for l in langs if has_guide(slug, l)]


def ordered(lang):
    order = I18N.get(lang, {}).get("order") or list(GUIDES)
    return [s for s in order if has_guide(s, lang)]


def gmeta(slug, lang):
    return GUIDES[slug] if lang == "en" else I18N[lang]["guides"][slug]


def gslug(slug, lang):
    return slug if lang == "en" else gmeta(slug, lang)["slug"]


def guide_path(slug=None, lang="en"):
    return f"{lang_dir(lang)}/guides/" + (f"{gslug(slug, lang)}/" if slug else "")


def guide_url(slug=None, lang="en"):
    return BASE + guide_path(slug, lang)


def ui(lang):
    return EN_UI if lang == "en" else {**EN_UI, **I18N[lang]["ui"]}


def alternates(slug):
    alts = [(l, guide_url(slug, l)) for l in guide_langs(slug)]
    return alts + [("x-default", guide_url(slug, "en"))]


def store_link():
    return f"https://apps.apple.com/app/apple-store/id{APP_ID}?pt=127986706&amp;ct={CT}&amp;mt=8"


def store_badge(lang):
    """Apple's official badge in the page language, 52px tall."""
    alt = esc(BADGE_ALT[lang])
    width = round(BADGE_W40[lang] * 52 / 40)
    return f'<img src="/img/badges/app-store-black-{lang}.svg" width="{width}" height="52" alt="{alt}" loading="lazy">'


def check_meta(title, desc, lang):
    if lang in CJK:
        assert len(title) <= 40, (lang, title, len(title))
        assert 45 <= len(desc) <= 125, (lang, title, len(desc))
    else:
        assert len(title) <= 60, (lang, title, len(title))
        assert 100 <= len(desc) <= 154, (lang, title, len(desc))


def plain(x):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip()


# ---------- the Guides link on the existing site pages ----------
GUIDES_A_RE = re.compile(r'\n?[ \t]*<a href="[^"]*/guides/"[^>]*data-guides[^>]*>[^<]*</a>')
HELP_A_RE = re.compile(r'([ \t]*)(<a href="[^"]*help\.html"[^>]*>[^<]*</a>)')


def site_pages(lang):
    d = ROOT if lang == "en" else ROOT / lang
    return [d / n for n in ("index.html", "help.html", "support.html", "privacy.html", "terms.html") if (d / n).exists()]


def patch_site_pages():
    """Adds (or refreshes) the Guides link in the header and footer of every page of each language
    that has guides: after Help on the subpages and in every footer, last in the home page's
    anchor nav. Languages without guides get no link."""
    for lang in guide_langs():
        a = f'<a href="{guide_path(None, lang)}" data-guides>{esc(ui(lang)["nav"])}</a>'
        for page in site_pages(lang):
            text = page.read_text()
            new = GUIDES_A_RE.sub("", text)

            def in_nav(cls, s):
                m = re.search(rf'<nav class="{cls}"[^>]*>(.*?)</nav>', s, re.S)
                assert m, (page, cls)
                body = m.group(1)
                if HELP_A_RE.search(body):
                    body = HELP_A_RE.sub(lambda h: h.group(1) + h.group(2) + "\n" + h.group(1) + a, body, count=1)
                else:
                    body = body.rstrip() + "\n      " + a + "\n    "
                return s[:m.start(1)] + body + s[m.end(1):]
            new = in_nav("nav__links", new)
            new = in_nav("foot__links", new)
            new = re.sub(r'styles\.css\?v=[0-9a-z]+', f"styles.css?v={CSS_V}", new)
            if new != text:
                page.write_text(new)
    # Every other page of the site gets the same stylesheet version (404, languages without guides).
    for f in [ROOT / "404.html"] + [p for l in SITE_LANGS if l not in guide_langs() for p in site_pages(l)]:
        f.write_text(re.sub(r'styles\.css\?v=[0-9a-z]+', f"styles.css?v={CSS_V}", f.read_text()))


# ---------- header and footer for guide pages ----------
def picker_items(lang, slug):
    items = []
    for l in SITE_LANGS:
        if l == lang:
            items.append(f'        <li><span class="langs__item langs__item--on" aria-current="true">{esc(LANG_NAME[l])}</span></li>')
        else:
            built = has_guide(slug, l) if slug else l in guide_langs()
            href = guide_path(slug, l) if built else home_path(l)
            items.append(f'        <li><a class="langs__item" href="{href}" hreflang="{l}" lang="{l}">{esc(LANG_NAME[l])}</a></li>')
    return "\n".join(items)


def site_chrome(lang, slug):
    """Header and footer of the language's support page. The page links are rebuilt (home, help
    and support of this language, privacy and terms where they exist, Guides marked current), the
    language pickers point to this guide in each language or to that language's home, and the
    header badge carries the guide campaign token."""
    src = ROOT / ("support.html" if lang == "en" else f"{lang}/support.html")
    page = src.read_text()
    labels = re.findall(r'<a href="[^"]*"(?![^>]*data-guides)[^>]*>([^<]+)</a>',
                        re.search(r'<nav class="nav__links"[^>]*>(.*?)</nav>', page, re.S).group(1))
    assert len(labels) == 5, (lang, labels)
    d = lang_dir(lang)
    legal = "/ro" if lang == "ro" else ""
    hrefs = [home_path(lang), f"{d}/help.html", f"{d}/support.html", f"{legal}/privacy.html", f"{legal}/terms.html"]
    links = [f'<a href="{h}">{esc(html.unescape(t))}</a>' for h, t in zip(hrefs, labels)]
    links.insert(2, f'<a href="{guide_path(None, lang)}" aria-current="page" data-guides>{esc(ui(lang)["nav"])}</a>')
    nav_body = "\n" + "".join(f"      {x}\n" for x in links) + "    "
    parts = []
    for tag in ("header", "footer"):
        m = re.search(rf"<{tag}\b.*?</{tag}>", page, re.S)
        block = m.group(0)
        block = re.sub(r'(<nav class="(?:nav__links|foot__links)"[^>]*>).*?(</nav>)',
                       lambda n: n.group(1) + nav_body + n.group(2), block, flags=re.S)
        block = re.sub(r'(class="(?:nav__brand|foot__brand)" href=")[^"]*"', rf'\g<1>{home_path(lang)}"', block)
        block = re.sub(r'(<ul class="langs__menu">).*?(\n\s*</ul>)',
                       lambda n: n.group(1) + "\n" + picker_items(lang, slug) + n.group(2), block, flags=re.S)
        block, n = re.subn(r"([?&](?:amp;)?ct=)[^&\"]+", lambda c: c.group(1) + CT, block)
        assert n == (1 if tag == "header" else 0), (lang, tag, n)
        block = block.replace("&ct=", "&amp;ct=").replace("&mt=", "&amp;mt=")
        parts.append(block)
    return parts


def skip_text(lang):
    page = (ROOT / ("support.html" if lang == "en" else f"{lang}/support.html")).read_text()
    return re.search(r'<a class="skip" href="#main">(.*?)</a>', page).group(1)


# ---------- JSON-LD from the visible page ----------
def howto_from_html(body, url, lang):
    m = re.search(r'<ol class="guide-steps" data-howto="([^"]+)">(.*?)</ol>', body, re.S)
    if not m:
        return None
    steps = []
    for i, li in enumerate(re.findall(r"<li>(.*?)</li>", m.group(2), re.S), 1):
        h = re.search(r"<h3>(.*?)</h3>", li, re.S)
        steps.append({"@type": "HowToStep", "position": i, "name": plain(h.group(1)) if h else f"Step {i}",
                      "text": plain(re.sub(r"<h3>.*?</h3>", "", li, flags=re.S))})
    return {"@type": "HowTo", "@id": url + "#howto", "name": html.unescape(m.group(1)), "inLanguage": lang, "step": steps}


def faq_from_html(body):
    items = re.findall(r'<details class="faq__item">\s*<summary class="faq__q">(.*?)<span class="faq__icon"></span></summary>\s*<div class="faq__a">(.*?)</div>\s*</details>', body, re.S)
    return {"@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": plain(q), "acceptedAnswer": {"@type": "Answer", "text": plain(a)}} for q, a in items]}


# ---------- page parts ----------
def guide_cards(slugs, level, lang):
    u = ui(lang)
    cards = [f'<a class="guide-card" href="{guide_path(s, lang)}"><{level}>{esc(gmeta(s, lang)["h1"])}</{level}>'
             f'<p>{esc(gmeta(s, lang)["card"])}</p><span class="guide-more" aria-hidden="true">{esc(u["read_guide"])}</span></a>'
             for s in slugs]
    return '<div class="guide-cards">\n        ' + "\n        ".join(cards) + "\n      </div>"


def lang_switcher(slug, lang):
    u = ui(lang)
    langs = guide_langs(slug) if slug else guide_langs()
    items = [f'<li><a href="{guide_path(slug, l)}" hreflang="{l}" lang="{l}">{esc(LANG_NAME[l])}</a></li>'
             for l in langs if l != lang]
    if not items:
        return ""
    return (f'<nav class="guide-langs" aria-label="{esc(u["langs_aria"])}"><span>{esc(u["langs_label"])}</span>'
            f'<ul>{"".join(items)}</ul></nav>')


def cta(lang):
    u = ui(lang)
    return f"""
      <section class="guide-cta" aria-labelledby="cta-title">
        <img class="guide-cta__icon" src="/img/app-icon.webp" alt="" width="64" height="64" loading="lazy" decoding="async">
        <h2 id="cta-title">{u["cta_h2"]}</h2>
        <p>{esc(u["cta_lede"])}</p>
        <a class="store-badge" href="{store_link()}" rel="noopener">{store_badge(lang)}</a>
      </section>"""


def render(lang, slug, title, desc, url, alts, graph, crumbs, article, og_type):
    check_meta(title, desc, lang)
    header, footer = site_chrome(lang, slug)
    alt_links = "\n".join(f'<link rel="alternate" hreflang="{h}" href="{a}">' for h, a in alts)
    others = [LOCALE[l] for l, _ in alts if l not in ("x-default", lang)]
    og_alt = "".join(f'\n<meta property="og:locale:alternate" content="{o}">' for o in others)
    crumb_items = [{"@type": "ListItem", "position": i + 1, "name": n, "item": c} for i, (n, c) in enumerate(crumbs)]
    graph = graph + [{"@type": "BreadcrumbList", "itemListElement": crumb_items}, ORG]
    ld = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("</", "<\\/")
    crumb_html = "".join(
        f'<li><a href="{c.replace(BASE, "")}">{esc(n)}</a></li>' if i < len(crumbs) - 1 else f'<li aria-current="page">{esc(n)}</li>'
        for i, (n, c) in enumerate(crumbs))
    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
<meta name="apple-itunes-app" content="app-id={APP_ID}">
<meta name="color-scheme" content="dark">
<meta name="theme-color" content="#15432d" data-scrolled="#06140f">
<meta name="robots" content="index,follow,max-image-preview:large">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="author" content="Visto Apps">
<link rel="canonical" href="{url}">
{alt_links}
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="Agrondo">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{BASE}/img/og-image.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(title)}">
<meta property="og:locale" content="{LOCALE[lang]}">{og_alt}
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{BASE}/img/og-image.jpg">
<link rel="icon" href="/img/favicon.png" type="image/png" sizes="48x48">
<link rel="apple-touch-icon" href="/img/apple-touch-icon.png">
<link rel="stylesheet" href="/styles.css?v={CSS_V}">
<script type="application/ld+json">{ld}</script>
</head>
<body>

<a class="skip" href="#main">{skip_text(lang)}</a>

{header}

<main class="legal wrap wrap--narrow guide" id="main">
  <nav class="crumbs" aria-label="{esc(ui(lang)["crumb_aria"])}"><ol>{crumb_html}</ol></nav>
{article}
</main>

{footer}

<script src="/script.js" defer></script>
</body>
</html>
"""


def localize_links(body, lang):
    def fix(m):
        slug, rest = m.group(1), m.group(2) or ""
        if slug in GUIDES and has_guide(slug, lang):
            return f'href="{guide_path(slug, lang)}{rest}"'
        return m.group(0)
    return re.sub(r'href="/guides/([a-z0-9-]+)/(#[^"]*)?"', fix, body)


def build_lang(lang):
    u = ui(lang)
    slugs = ordered(lang)
    home = BASE + home_path(lang)
    updated = f'<p class="last-updated">{esc(u["updated"])} <time datetime="{LASTMOD}">{esc(u["date"])}</time></p>'
    written = []
    for i, slug in enumerate(slugs):
        g = gmeta(slug, lang)
        url = guide_url(slug, lang)
        body = localize_links((SRC / lang / f"{slug}.html").read_text().strip(), lang)
        others = slugs[i + 1:] + slugs[:i]
        related = ""
        if others:
            related = f"""
      <section class="guide-related" aria-labelledby="more-title">
        <h2 id="more-title">{esc(u["more_guides"])}</h2>
      {guide_cards(others, "h3", lang)}
      </section>"""
        article = f"""  <h1>{esc(g["h1"])}</h1>
  {updated}
  {lang_switcher(slug, lang)}
{body}
{cta(lang)}{related}"""
        graph = [{"@type": "Article", "@id": url + "#article", "headline": g["h1"], "description": g["desc"],
                  "inLanguage": lang, "datePublished": LASTMOD, "dateModified": LASTMOD, "mainEntityOfPage": url,
                  "image": BASE + "/img/og-image.jpg", "author": {"@id": ORG_ID}, "publisher": {"@id": ORG_ID},
                  "about": {"@type": "MobileApplication", "name": "Agrondo", "operatingSystem": "iOS",
                            "applicationCategory": "BusinessApplication", "installUrl": STORE, "url": home}}]
        howto = howto_from_html(body, url, lang)
        assert howto, (lang, slug, "no guide-steps")
        graph.append(howto)
        faq = faq_from_html(body)
        assert faq["mainEntity"], (lang, slug)
        graph.append(faq)
        crumbs = [("Agrondo", home), (u["crumb_guides"], guide_url(None, lang)), (g["h1"], url)]
        out = ROOT / guide_path(slug, lang).strip("/") / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render(lang, slug, g["title"], g["desc"], url, alternates(slug), graph, crumbs, article,
                              "article"))
        written.append(out)

    gi = GUIDES_INDEX if lang == "en" else I18N[lang]["index"]
    url = guide_url(None, lang)
    article = f"""  <h1>{esc(gi["h1"])}</h1>
  {lang_switcher(None, lang)}
  <p class="guide-lede">{esc(gi["lede"])}</p>
      {guide_cards(slugs, "h2", lang)}
{cta(lang)}"""
    graph = [{"@type": "CollectionPage", "@id": url + "#page", "url": url, "name": gi["title"], "inLanguage": lang,
              "publisher": {"@id": ORG_ID},
              "mainEntity": {"@type": "ItemList", "itemListElement": [
                  {"@type": "ListItem", "position": i + 1, "url": guide_url(s, lang), "name": gmeta(s, lang)["h1"]}
                  for i, s in enumerate(slugs)]}}]
    out = ROOT / guide_path(None, lang).strip("/") / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(lang, None, gi["title"], gi["desc"], url, alternates(None), graph,
                          [("Agrondo", home), (u["crumb_guides"], url)], article, "website"))
    written.append(out)
    return written


# ---------- home teasers, sitemap, llms.txt ----------
def home_teaser(lang):
    h = EN_HOME if lang == "en" else I18N[lang]["home"]
    slugs = ordered(lang)
    return f"""<!--guides:start-->
  <section class="section guides-teaser" id="guides" aria-labelledby="guides-h">
    <div class="wrap">
      <div class="stack-16">
        <p class="eyebrow">{esc(h["eyebrow"])}</p>
        <h2 class="h-2" id="guides-h">{h["h2"]}</h2>
        <p class="body">{esc(h["lede"])}</p>
      </div>
      {guide_cards(slugs, "h3", lang)}
      <p class="guides-all"><a href="{guide_path(None, lang)}">{esc(h["all"])}</a></p>
    </div>
  </section>
  <!--guides:end-->
"""


def patch_homes():
    for lang in guide_langs():
        f = ROOT / ("index.html" if lang == "en" else f"{lang}/index.html")
        text = f.read_text()
        text = re.sub(r"<!--guides:start-->.*?<!--guides:end-->\n?\s*", "", text, flags=re.S)
        i = text.index('<section class="section section--spine" id="download"')
        i = text.rindex("<!-- 09", 0, i)
        line_start = text.rindex("\n", 0, i) + 1
        text = text[:line_start] + "  " + home_teaser(lang) + "\n" + text[line_start:]
        f.write_text(text)


def patch_sitemap():
    f = ROOT / "sitemap.xml"
    text = f.read_text()
    text = re.sub(r"\s*<url>\s*<loc>[^<]*/guides/[^<]*</loc>.*?</url>", "", text, flags=re.S)
    rows = []
    for slug in [None] + list(GUIDES):
        alts = alternates(slug)
        for lang, url in alts[:-1]:
            rows.append("  <url>\n    <loc>" + url + "</loc>\n    <lastmod>" + LASTMOD + "</lastmod>\n" +
                        "".join(f'    <xhtml:link rel="alternate" hreflang="{h}" href="{u}"/>\n' for h, u in alts) + "  </url>")
    text = text.replace("</urlset>", "\n".join(rows) + "\n</urlset>")
    f.write_text(text)


def patch_llms():
    f = ROOT / "llms.txt"
    text = re.sub(r"\n## Guides\n.*?(?=\n## |\Z)", "", f.read_text(), flags=re.S).rstrip("\n") + "\n"
    lines = ["", "## Guides", f"- [Guides index (English)]({guide_url(None, 'en')})"]
    lines += [f"- [{GUIDES[s]['h1']}]({guide_url(s, 'en')})" for s in GUIDES]
    for lang in guide_langs()[1:]:
        gi = I18N[lang]["index"]
        lines.append(f"- [{gi['h1']} ({LANG_NAME[lang]})]({guide_url(None, lang)})")
        lines += [f"  - [{gmeta(s, lang)['h1']}]({guide_url(s, lang)})" for s in ordered(lang)]
    f.write_text(text + "\n".join(lines) + "\n")


def main():
    for slug, g in GUIDES.items():
        check_meta(g["title"], g["desc"], "en")
    patch_site_pages()
    written = []
    for lang in guide_langs():
        written += build_lang(lang)
    patch_homes()
    patch_sitemap()
    patch_llms()
    print("wrote", len(written), "guide pages:", ", ".join(guide_langs()))


if __name__ == "__main__":
    main()
