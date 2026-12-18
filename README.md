# Blog + CMS + DeepL starter

A fast static website with a blog, a visual editor (Pages CMS) and automatic French translation (DeepL). Built by [0iq Marketing](https://0iq.marketing) and shared as a starter: the content in `content/` is 0iq's own site, left in as a working example. Replace it with yours.

- Static HTML and CSS, no database, no server to maintain
- Edit every page, blog post, picture and button text in Pages CMS, no code
- English is the source; the French site is translated at build time with DeepL
- Schema.org markup, sitemap, `llms.txt`, RSS and WebP images are generated for you
- Contact form that sends leads to Telegram (Cloudflare Pages Function, Turnstile spam check)

## 1. Make your copy

Click **Use this template** (or **Fork**) on GitHub. Keep the repository private or public, either works.

## 2. Host it on Cloudflare Pages (free)

1. Cloudflare dashboard → **Workers & Pages** → **Create** → **Pages** → **Connect to Git** → pick your repository.
2. Build settings:
   - Build command: `pip install -r requirements.txt && python build.py`
   - Build output directory: `dist`
3. **Environment variables** (Settings → Variables and secrets):

| Variable | What it is | Needed for |
|---|---|---|
| `DEEPL_API_KEY` | Key from deepl.com/pro-api (the free plan covers a small site) | French translation |
| `TELEGRAM_BOT_TOKEN` | Token from @BotFather | Contact form |
| `TELEGRAM_CHAT_ID` | Chat or group id that receives leads | Contact form |
| `TURNSTILE_SECRET` | Cloudflare Turnstile secret key | Form spam check (optional) |
| `TELEGRAM_THREAD_ID` | Topic id inside a group | Optional |

4. Save and deploy. Every push to `main` rebuilds the site in 3 to 5 minutes. Add your domain under **Custom domains**.

Without `DEEPL_API_KEY` the build still works: French pages fall back to the translations already saved in `content/fr/translations.yml`, or to English.

## 3. Edit content in Pages CMS

1. Open https://app.pagescms.org and sign in with GitHub.
2. Pick your repository and the `main` branch.
3. Edit **Blog posts**, **Pages** and **Site settings** (name, URL, contacts, prices, team, all menu and button texts). Save, and the site rebuilds itself.

What the editor shows is defined in `.pages.yml`. Pictures go to `static/img`.

## 4. Replace before going live

- `content/site.yml`: name, `url`, email, Telegram, Calendly link, team, prices
- `content/pages/` and `content/blog/`: your pages and posts (delete the 0iq examples)
- `templates/base.html`: your Google Analytics (`G-XXXXXXXXXX`), Tag Manager (`GTM-XXXXXXX`) and Microsoft Clarity (`YOUR_CLARITY_ID`) ids, or delete those blocks
- `static/img`: logo and pictures
- `content/fr/translations.yml`: delete it to translate your new content from scratch with DeepL

## How translation works

`build.py` collects every English string from the content files. `translate.py` looks each one up in `content/fr/translations.yml`; anything missing is sent to DeepL during the build. To fix a French phrase by hand, edit its value in `translations.yml` and it will be kept on the next build. Fields that should never be translated (URLs, slugs, code) are listed in `SKIP_KEYS` in `translate.py`.

## Run it locally

```
pip install -r requirements.txt
python build.py
python -m http.server -d dist 8000
```

## Licence

MIT. Free to use and change. A credit link to https://0iq.marketing is appreciated, not required.
