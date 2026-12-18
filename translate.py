"""English → French for the /fr/ version.

How a French text is chosen, for every English text on the site:
  1. content/fr/translations.yml has it  → that French text (Eliott edits these in Pages CMS)
  2. DEEPL_API_KEY is set (Cloudflare env var) → DeepL machine translation at build time
  3. otherwise → the English text stays (the build log lists these)

Translations are matched by the exact English text, so when an English text changes,
its French version is translated again automatically and never goes stale.
"""
import html
import json
import os
import re
import urllib.parse
import urllib.request
from pathlib import Path

import yaml

# Keys whose values are never translated (addresses, ids, file paths, codes, dates, names of people).
SKIP_KEYS = {
    "slug", "icon", "hero_gif_fr", "hero_still_fr", "whatsapp", "video", "video_date", "pictures_image", "price_key", "key", "href", "id", "src_url", "image", "hero_gif", "hero_still", "photo", "cover",
    "og_image", "url", "email", "telegram", "x", "linkedin", "calendly", "founded", "published", "date", "updated",
    "checked", "author", "status", "lang", "draft", "us", "value", "body", "html", "github", "install_cmd", "prompt",
}
PLACEHOLDER = re.compile(r"\{(\s*\w+(?:\s+\d+)?\s*)\}")  # {name}, {picture 1}: never sent to DeepL as words


class Translator:
    def __init__(self, memory_path: Path, deepl_key: str | None = None):
        self.memory_path = memory_path
        self.key = (deepl_key or "").strip() or None
        data = yaml.safe_load(memory_path.read_text(encoding="utf-8")) if memory_path.exists() else None
        self.memory = {e["en"]: e["fr"] for e in (data or {}).get("entries", []) if e.get("en") and e.get("fr")}
        self.machine = {}   # translated by DeepL during this build
        self.missing = []   # no translation available
        self.order = []     # every English text seen, in page order

    # ---- collecting -------------------------------------------------------
    def _wanted(self, s):
        return isinstance(s, str) and s.strip() and re.search(r"[A-Za-z]", s)

    def collect(self, obj, key=None):
        if key in SKIP_KEYS:
            return
        if isinstance(obj, dict):
            for k, v in obj.items():
                self.collect(v, k)
        elif isinstance(obj, list):
            for v in obj:
                self.collect(v, key)
        elif self._wanted(obj) and obj not in self.order:
            self.order.append(obj)

    def collect_markdown(self, text):
        for block in md_blocks(text):
            if self._wanted(block) and block not in self.order:
                self.order.append(block)

    # ---- machine translation ---------------------------------------------
    def fetch_missing(self):
        todo = [s for s in self.order if s not in self.memory]
        if not todo:
            return
        if not self.key:
            self.missing = todo
            return
        host = "api-free.deepl.com" if self.key.endswith(":fx") else "api.deepl.com"
        for i in range(0, len(todo), 40):
            batch = todo[i:i + 40]
            body = [("source_lang", "EN"), ("target_lang", "FR"), ("formality", "prefer_more"),
                    ("tag_handling", "xml"), ("ignore_tags", "x")]
            body += [("text", protect(s)) for s in batch]
            req = urllib.request.Request(
                f"https://{host}/v2/translate", data=urllib.parse.urlencode(body).encode(),
                headers={"Authorization": f"DeepL-Auth-Key {self.key}"})
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    out = json.load(r)["translations"]
                for en, t in zip(batch, out):
                    self.machine[en] = unprotect(t["text"])
            except Exception as e:  # never break the build because of translation
                print(f"DeepL error: {e}")
                self.missing += batch

    # ---- applying ---------------------------------------------------------
    def text(self, s):
        if not self._wanted(s):
            return s
        return self.memory.get(s) or self.machine.get(s) or s

    def tr(self, obj, key=None):
        if key in SKIP_KEYS:
            return obj
        if isinstance(obj, dict):
            return {k: self.tr(v, k) for k, v in obj.items()}
        if isinstance(obj, list):
            return [self.tr(v, key) for v in obj]
        return self.text(obj)

    def markdown(self, text):
        return "\n\n".join(self.text(b) for b in md_blocks(text))

    def report(self, dist: Path):
        """Machine translations of this build, ready to paste into content/fr/translations.yml."""
        if self.machine:
            entries = [{"en": en, "fr": fr, "checked": False} for en, fr in self.machine.items()]
            (dist / "translations-new.yml").write_text(
                yaml.safe_dump({"entries": entries}, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8")
        print(f"French: {len(self.order)} texts, {len(self.machine)} by DeepL, {len(self.missing)} still in English")
        for s in self.missing[:20]:
            print(f"  not translated: {s[:80]}")


def md_blocks(text):
    return [b.strip() for b in re.split(r"\n\s*\n", text or "") if b.strip()]


def protect(s):
    return PLACEHOLDER.sub(r"<x>{\1}</x>", html.escape(s, quote=False))


def unprotect(s):
    return html.unescape(re.sub(r"</?x>", "", s))
