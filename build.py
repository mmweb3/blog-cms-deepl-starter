"""Build the 0iq Marketing static site into ./dist.

Usage:  pip install -r requirements.txt && python build.py
Cloudflare Pages: build command `pip install -r requirements.txt && python build.py`, output dir `dist`.
"""
import datetime as dt
import hashlib
import os
import re
import shutil
from email.utils import format_datetime
from pathlib import Path

import markdown
import yaml
from jinja2 import Environment, FileSystemLoader
from markupsafe import escape

import images
from translate import Translator

ROOT = Path(__file__).parent
DIST = ROOT / "dist"
CONTENT = ROOT / "content"
PICS = {}  # filled by images.optimize(): light WebP copies and sizes of the pictures
TURNSTILE_KEY = os.environ.get("TURNSTILE_SITE_KEY", "1x00000000000000000000AA")  # Cloudflare test key until set


def load(p):
    return yaml.safe_load(Path(p).read_text(encoding="utf-8"))


MONTHS = {"fr": ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]}
LANGS = {"en": {"prefix": "", "label": "EN"}, "fr": {"prefix": "/fr", "label": "FR"}}


def human_date(s, lang="en"):
    d = dt.date.fromisoformat(str(s))
    if lang in MONTHS:
        return f"{d.day} {MONTHS[lang][d.month - 1]} {d.year}"
    return f"{d.day} {d.strftime('%B %Y')}"


def euro(n, lang="en"):
    if lang == "fr":
        return f"{int(n):,}".replace(",", "\u202f") + "\u00a0€"
    return f"€{int(n):,}"


def md_inline(text):
    html = str(escape(text))
    html = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html)
    html = re.sub(r"\[(\d+)\]", r'<span class="chip">[\1]</span>', html)
    return html


def read_md(path):
    raw = path.read_text(encoding="utf-8")
    _, fm, body = raw.split("---", 2)
    meta = yaml.safe_load(fm) or {}
    meta["body"] = body
    return meta


def youtube_id(url):
    m = re.search(r"(?:youtu\.be/|v=|/shorts/|/embed/|/live/)([A-Za-z0-9_-]{11})", url or "")
    return m.group(1) if m else None


def md_html(text):
    return markdown.markdown(text, extensions=["extra", "sane_lists"])


def logo_svg():
    svg = (ROOT / "static/img/logo.svg").read_text()
    svg = re.sub(r' width="\d+" height="\d+"', "", svg, count=1)
    svg = svg.replace('fill="#0A0F1C"', 'fill="currentColor"', 1)
    return svg.replace("<svg ", '<svg role="img" aria-label="0iq" ', 1)


PAGE_NAMES = ("home", "pricing", "case", "about", "faq", "local", "crypto", "online", "skill")


def main():
    site_raw = load(CONTENT / "site.yml")
    url = site_raw["url"]
    raw = {
        "site": site_raw,
        "ui": load(CONTENT / "ui.yml"),
        "pages": {n: load(CONTENT / f"pages/{n}.yml") for n in PAGE_NAMES},
        "legal": read_md(CONTENT / "pages/legal.md"),
        "posts": sorted(({**read_md(f), "slug": f.stem} for f in (CONTENT / "blog").glob("*.md")),
                        key=lambda x: str(x["date"]), reverse=True),
    }
    raw["posts"] = [p for p in raw["posts"] if not p.get("draft")]  # drafts are not published

    tm = Translator(CONTENT / "fr/translations.yml", os.environ.get("DEEPL_API_KEY"))
    tm.collect({k: v for k, v in raw.items() if k not in ("legal", "posts")})
    tm.collect({k: v for k, v in raw["legal"].items() if k != "body"})
    tm.collect_markdown(raw["legal"]["body"])
    for p in raw["posts"]:
        tm.collect({k: v for k, v in p.items() if k != "body"})
        tm.collect_markdown(p["body"])
    tm.fetch_missing()

    if DIST.exists():
        shutil.rmtree(DIST)
    shutil.copytree(ROOT / "static", DIST)
    PICS.update(images.optimize(DIST))

    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=True)
    env.filters["md_inline"] = md_inline
    shared = dict(logo=logo_svg(), turnstile_key=TURNSTILE_KEY,
                  css_v=hashlib.md5((ROOT / "static/site.css").read_bytes()).hexdigest()[:8],
                  ai_icons={f.stem: f.read_text().replace("<svg ", '<svg aria-hidden="true" width="14" height="14" fill="currentColor" ', 1)
                            for f in (ROOT / "static/img/ai").glob("*.svg")})
    pages = []  # (lang, path)
    built = {}
    for lang in LANGS:
        if lang == "en":
            data = raw
        else:
            data = {"site": {**raw["site"], **tm.tr({k: raw["site"][k] for k in ("tagline", "description", "team", "tracker")})},
                    "ui": tm.tr(raw["ui"]), "pages": tm.tr(raw["pages"]),
                    "legal": {**tm.tr({k: v for k, v in raw["legal"].items() if k != "body"}), "body": tm.markdown(raw["legal"]["body"])},
                    "posts": [{**tm.tr({k: v for k, v in p.items() if k != "body"}), "body": tm.markdown(p["body"])} for p in raw["posts"]]}
        built[lang] = build_lang(lang, data, env, shared, pages, url)
    tm.report(DIST)

    # sitemap.xml with language alternates
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    lastmod = {f"/blog/{p['slug']}/": str(p.get("updated") or p["date"]) for p in raw["posts"]}
    for lang, p in pages:
        base = p[len(LANGS[lang]["prefix"]):] or "/"
        alts = "".join(f'<xhtml:link rel="alternate" hreflang="{l}" href="{url}{LANGS[l]["prefix"]}{base}"/>' for l in LANGS)
        alts += f'<xhtml:link rel="alternate" hreflang="x-default" href="{url}{base}"/>'
        sm.append(f"<url><loc>{url}{p}</loc><lastmod>{lastmod.get(base, str(site_raw['updated']))}</lastmod>{alts}</url>")
    sm.append("</urlset>")
    (DIST / "sitemap.xml").write_text("\n".join(sm), encoding="utf-8")
    write_feeds(built["en"], url)
    print(f"Built {len(pages)} pages into {DIST}")


def build_lang(lang, data, env, shared, pages, url):
    L = LANGS[lang]["prefix"]
    site = dict(data["site"])
    site["tracker"] = dict(site["tracker"])
    site["updated_h"] = human_date(site["updated"], lang)
    site["tracker"]["checked_h"] = human_date(site["tracker"]["checked"], lang)
    prices = site["prices"]
    ui = data["ui"]

    def fill(o):  # {audit}, {crypto}... → current price, {email} → the email
        if isinstance(o, str):
            for k, v in prices.items():
                o = o.replace("{" + k + "}", euro(v, lang))
            return o.replace("{email}", site["email"])
        if isinstance(o, list):
            return [fill(x) for x in o]
        if isinstance(o, dict):
            return {k: fill(v) for k, v in o.items()}
        return o

    P = {n: fill(v) for n, v in data["pages"].items()}
    home, pricing, case, about, faq = (P[n] for n in ("home", "pricing", "case", "about", "faq"))
    segments = [P[s] for s in ("local", "crypto", "online")]
    for s in segments:
        s["price_h"] = euro(prices[s["price_key"]], lang)
    for g in pricing["groups"]:
        for i in g["items"]:
            i["price_h"] = euro(prices[i["key"]], lang) if i.get("key") else i["price"]

    def local_links(text):  # on /fr/, links inside articles go to French pages
        return re.sub(r"\]\(/(?!fr/|img/)", f"]({L}/", text) if L else text

    posts = []
    for p in data["posts"]:
        p = fill(dict(p))
        p["author"] = p.get("author") or site["team"][0]["name"]  # no author picked -> the founder
        p["description"] = p.get("description") or p.get("tldr") or p["title"]
        p["tldr"] = p.get("tldr") or p["description"]
        body = local_links(p["body"])
        for n, pic in enumerate(p.get("pictures") or [], 1):  # {picture 1} in the text -> that picture with its alt text
            if not pic or not pic.get("image"):
                continue
            cap = f"<figcaption>{escape(pic['caption'])}</figcaption>" if pic.get("caption") else ""
            fig = (f'\n\n<figure><img src="{escape(pic["image"])}" alt="{escape(pic.get("alt") or "")}" loading="lazy">'
                   f"{cap}</figure>\n\n")
            body = re.sub(r"\\?\{\s*(?:picture|image)\s*%d\s*\\?\}" % n, lambda _m: fig, body, flags=re.I)
        p["html"] = md_html(body)
        p["date_h"] = human_date(p["date"], lang)
        p["updated"] = p.get("updated") or p["date"]
        p["updated_h"] = human_date(p["updated"], lang)
        p["yt"] = youtube_id(p.get("video"))
        posts.append(p)
    legal = fill(dict(data["legal"]))
    legal["html"] = md_html(local_links(legal["body"]))

    org_id = f"{url}/#org"
    persons = [
        {"@context": "https://schema.org", "@type": "Person", "@id": f"{url}/#{t['name'].split()[0].lower()}", "name": t["name"],
         "jobTitle": t["role"], "description": t["bio"], "worksFor": {"@id": org_id}, "url": f"{url}{L}/about/#{t['name'].split()[0].lower()}",
         **({"sameAs": [x for x in (t.get("linkedin"), t.get("telegram")) if x]} if (t.get("linkedin") or t.get("telegram")) else {}),
         **({"image": url + t["photo"]} if t.get("photo") else {})}
        for t in site["team"]
    ]
    org = {
        "@context": "https://schema.org",
        "@type": "ProfessionalService", "dateModified": str(site["updated"]),
        "@id": org_id,
        "name": site["name"],
        "alternateName": ["0iq", "0iqmarketing"],
        "description": " ".join(site["description"].split()),
        "url": url + "/",
        "logo": url + "/img/icon-512.png",
        "image": url + site["og_image"],
        "email": site["email"],
        "foundingDate": site["founded"],
        "founder": [{"@id": persons[0]["@id"]}],
        "employee": [{"@id": p["@id"]} for p in persons],
        "address": {"@type": "PostalAddress", "addressLocality": site["city"], "addressRegion": "Provence-Alpes-Côte d'Azur", "addressCountry": "FR"},
        "areaServed": ["Nice", "Côte d'Azur", "France", "Europe", "Worldwide"],
        "knowsLanguage": ["en", "fr", "uk", "ru"],
        "knowsAbout": ["Answer engine optimisation", "Generative engine optimisation", "AI search visibility", "SEO", "Google Business Profile", "Crypto marketing", "Web3 marketing"],
        "priceRange": f"{euro(prices['maps_ads'])}–{euro(prices['crypto'])}/month",
        "paymentAccepted": "Bank transfer, USDC, USDT",
        "sameAs": [x for x in (site["x"], site["linkedin"], site.get("telegram")) if x],
    }
    website = {"@context": "https://schema.org", "@type": "WebSite", "@id": f"{url}/#site", "url": url + "/", "name": site["name"],
               "publisher": {"@id": org_id}, "inLanguage": ["en", "fr"]}
    home_word = ui["not_found"]["home"]

    def faq_ld(items):
        return {"@context": "https://schema.org", "@type": "FAQPage", "dateModified": str(site["updated"]), "inLanguage": lang, "mainEntity": [
            {"@type": "Question", "name": i["q"], "acceptedAnswer": {"@type": "Answer", "text": i["a"]}} for i in items]}

    def crumbs(*pairs):
        return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": n + 1, "name": name, "item": url + L + path} for n, (name, path) in enumerate([(home_word, "/"), *pairs])]}

    other = "fr" if lang == "en" else "en"
    common = dict(**shared, site=site, segments=segments, t=ui, lang=lang, L=L, case=case, services_block=home["services"])

    def render(tpl, path, out=None, **ctx):
        full = L + path if path != "/404" else path
        ctx.setdefault("alternates", [*({"lang": l, "path": LANGS[l]["prefix"] + path} for l in LANGS), {"lang": "x-default", "path": path}])
        ctx.setdefault("lang_switch", {"lang": other, "label": LANGS[other]["label"], "path": (LANGS[other]["prefix"] + path) if path != "/404" else LANGS[other]["prefix"] + "/"})
        ctx.setdefault("check_link", "#check" if ctx.get("has_form") else f"{L}/#check")
        html = images.rewrite(env.get_template(tpl).render(path=full, **common, **ctx), PICS)
        target = DIST / (L.strip("/") if L else "") / (out or (path.strip("/") + "/index.html" if path != "/" else "index.html"))
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(html, encoding="utf-8")
        if out is None:
            pages.append((lang, full))

    render("home.html", "/", p=home, page_title=home["title"], meta=home["meta"], has_form=True, jsonld=[org, website])

    for s in segments:
        service = {"@context": "https://schema.org", "@type": "Service", "dateModified": str(site["updated"]), "name": f"{s['card']} marketing by 0iq", "inLanguage": lang,
                   "serviceType": s["card"], "provider": {"@id": org_id}, "areaServed": org["areaServed"], "description": s["meta"],
                   "offers": {"@type": "Offer", "name": s["card"], "priceCurrency": "EUR", "price": str(prices[s["price_key"]]),
                              "url": f"{url}{L}/pricing/"}}
        render("segment.html", f"/{s['slug']}/", p=s, page_title=s["title"], meta=s["meta"], has_form=True,
               jsonld=[service, crumbs((s["card"], f"/{s['slug']}/"))])

    offers = [{"@type": "Offer", "name": i["name"], "priceCurrency": "EUR", "price": str(prices[i["key"]]) if i.get("key") else "0",
               "description": i["text"]} for g in pricing["groups"] for i in g["items"]]
    render("pricing.html", "/pricing/", p=pricing, page_title=pricing["title"], meta=pricing["meta"], has_form=True,
           jsonld=[{"@context": "https://schema.org", "@type": "OfferCatalog", "dateModified": str(site["updated"]), "name": pricing["h1"], "url": f"{url}{L}/pricing/",
                    "itemListElement": offers}, crumbs((pricing["h1"], "/pricing/"))])

    case_path = f"/case/{case['slug']}/"
    article = {"@context": "https://schema.org", "@type": "Article", "headline": case["h1"], "description": case["meta"], "inLanguage": lang,
               "datePublished": str(case["published"]), "dateModified": str(site["updated"]),
               "author": {"@id": persons[0]["@id"], "@type": "Person", "name": persons[0]["name"]}, "publisher": {"@id": org_id},
               "mainEntityOfPage": url + L + case_path, "image": url + site["og_image"],
               "about": {"@type": "Organization", "name": "SuperGrowth"}}
    render("case.html", case_path, c=case, page_title=case["title"], meta=case["meta"], og_type="article", has_form=True,
           jsonld=[article, crumbs((case["crumb"], case_path))])

    render("about.html", "/about/", p=about, page_title=about["title"], meta=about["meta"], has_form=True,
           jsonld=[{**org, "mainEntityOfPage": f"{url}{L}/about/"}, *persons,
                   {"@context": "https://schema.org", "@type": "AboutPage", "dateModified": str(site["updated"]), "url": f"{url}{L}/about/", "mainEntity": {"@id": org_id}, "inLanguage": lang},
                   crumbs((about["h1"], "/about/"))])

    render("faq.html", "/faq/", p=faq, page_title=faq["title"], meta=faq["meta"], has_form=True,
           jsonld=[faq_ld([i for g in faq["groups"] for i in g["items"]]), crumbs(("FAQ", "/faq/"))])

    skill = P["skill"]
    skill_path = f"/{skill['slug']}/"
    app = {"@context": "https://schema.org", "@type": "SoftwareApplication", "name": "Web3 AEO Checker", "applicationCategory": "DeveloperApplication",
           "operatingSystem": "Claude", "description": skill["meta"], "url": f"{url}{L}{skill_path}", "downloadUrl": skill["github"], "license": "https://opensource.org/licenses/MIT",
           "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"}, "author": {"@id": org_id}, "dateModified": str(site["updated"]), "inLanguage": lang}
    render("skill.html", skill_path, p=skill, page_title=skill["title"], meta=skill["meta"], has_form=True,
           jsonld=[app, faq_ld(skill["faq"]), crumbs(("Web3 AEO Checker", skill_path))])

    render("blog_index.html", "/blog/", posts=posts, page_title=ui["blog"]["title"], meta=ui["blog"]["meta"],
           jsonld=[crumbs((ui["blog"]["h1"], "/blog/"))])

    team = {t["name"]: t for t in site["team"]}
    for post in posts:
        author = team.get(post["author"], {"role": "", "photo": ""})
        art = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": post["title"], "description": post["description"],
               "inLanguage": lang, "datePublished": str(post["date"]), "dateModified": str(post["updated"]),
               "author": {"@type": "Person", "name": post["author"]}, "publisher": {"@id": org_id},
               "mainEntityOfPage": f"{url}{L}/blog/{post['slug']}/", "image": url + (post.get("cover") or site["og_image"])}
        lds = [art, crumbs((ui["blog"]["h1"], "/blog/"), (post["title"], f"/blog/{post['slug']}/"))]
        if post.get("faq"):
            lds.append(faq_ld(post["faq"]))
        if post["yt"]:
            yt = post["yt"]
            lds.append({"@context": "https://schema.org", "@type": "VideoObject", "inLanguage": lang,
                        "name": post.get("video_title") or post["title"],
                        "description": post.get("video_description") or post["description"],
                        "thumbnailUrl": [f"https://i.ytimg.com/vi/{yt}/maxresdefault.jpg", f"https://i.ytimg.com/vi/{yt}/hqdefault.jpg"],
                        "uploadDate": str(post.get("video_date") or post["date"]),
                        "embedUrl": f"https://www.youtube-nocookie.com/embed/{yt}",
                        "contentUrl": f"https://www.youtube.com/watch?v={yt}",
                        **({"transcript": post["video_transcript"]} if post.get("video_transcript") else {}),
                        "publisher": {"@id": org_id}})
        render("post.html", f"/blog/{post['slug']}/", post=post, author=author,
               page_title=f"{post.get('seo_title') or post['title']} | 0iq", og_image=post.get("cover"),
               meta=post["description"], og_type="article", jsonld=lds)

    render("legal.html", "/legal/", p=legal, page_title=legal["title"], meta=legal["meta"], jsonld=[])
    render("404.html", "/404", out="404.html", page_title=ui["not_found"]["title"], meta=ui["not_found"]["h1"], jsonld=[])
    return dict(skill=P["skill"], site=site, segments=segments, pricing=pricing, case=case, about=about, faq=faq, posts=posts, case_path=case_path)


def write_feeds(d, url):
    site, segments, pricing, case, about, faq, posts, case_path = (d[k] for k in ("site", "segments", "pricing", "case", "about", "faq", "posts", "case_path"))
    # rss
    items = "".join(
        f"<item><title>{escape(p['title'])}</title><link>{url}/blog/{p['slug']}/</link><guid>{url}/blog/{p['slug']}/</guid>"
        f"<pubDate>{format_datetime(dt.datetime.fromisoformat(str(p['date'])).replace(tzinfo=dt.timezone.utc))}</pubDate>"
        f"<description>{escape(p['description'])}</description></item>" for p in posts)
    (DIST / "blog/rss.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>0iq Marketing blog</title>'
        f"<link>{url}/blog/</link><description>AEO, AI visibility and our weekly log.</description>{items}</channel></rss>", encoding="utf-8")

    # llms.txt (built from the same content, so new pages appear automatically)
    seg_lines = "\n".join(f"- [{s['card']}]({url}/{s['slug']}/): {s['meta']}" for s in segments)
    post_lines = "\n".join(f"- [{p['title']}]({url}/blog/{p['slug']}/): {p['description']}" for p in posts)
    faq_lines = "\n".join(f"- **{i['q']}** {i['a']}" for g in faq["groups"] for i in g["items"])
    team_lines = "\n".join(f"- {t['name']}, {t['role']}. {t['bio']}" for t in site["team"])
    price_lines = "\n".join(
        f"- {i['name']}: {'from ' + i['price_h'] if i.get('key') else i['price_h']}{(' ' + i['unit']) if i.get('unit') else ''}"
        f"{(' (' + i['note'] + ')') if i.get('note') else ''}" for g in pricing["groups"] for i in g["items"])
    case_stats = "; ".join(f"{s['n']} {s['t']}" for s in case["results"]["stats"])
    (DIST / "llms.txt").write_text(f"""# 0iq Marketing

> {' '.join(site['description'].split())}

- Name: 0iq Marketing (spelled with a zero; not related to "IQ Marketing" agencies or the "0 IQ" slang)
- Founded: April 2022
- Location: Nice, France. Works remotely worldwide.
- Contact: {site['email']} · Free AI check: {url}/#check · Book a call: {site['calendly']}
- Payment: bank transfer, USDC, USDT

## Team
{team_lines}

## Services and prices
{price_lines}

## Pages
- [Home]({url}/)
{seg_lines}
- [Pricing]({url}/pricing/): {pricing['meta']}
- [Free Web3 AEO Checker (Claude skill)]({url}/{d['skill']['slug']}/): {d['skill']['meta']}
- [SuperGrowth case study]({url}{case_path}): {case['meta']}
- [About 0iq Marketing]({url}/about/): {about['meta']}
- [FAQ]({url}/faq/): {faq['meta']}
- [Blog]({url}/blog/)
- French version of every page: {url}/fr/ (for example {url}/fr/local/, {url}/fr/pricing/)

## Case study
- SuperGrowth (name changed; a DeFi growth firm), AI visibility led in-house by Oleksii Sorokin in 2026: {case_stats}. Details: {url}{case_path}

## Blog
{post_lines}

## FAQ
{faq_lines}
""", encoding="utf-8")


if __name__ == "__main__":
    main()
