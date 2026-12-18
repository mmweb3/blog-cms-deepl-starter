"""Make the site's pictures light, at build time.

Every PNG or JPG in dist/img gets a WebP copy (at most 1600 px wide), and every <img> on the
site is pointed at that copy and given its width and height, so the page does not jump while
it loads. The originals stay in place: link previews (og:image) keep using them, because some
apps do not show WebP previews.

So a PNG uploaded through Pages CMS is served as a light WebP without anyone converting it.
If Pillow is missing, the site still builds, just with the original pictures.
"""
import re
from pathlib import Path

try:
    from PIL import Image
except ImportError:  # the build must never fail because of pictures
    Image = None

MAX_W = 1600
QUALITY = 80
SKIP = {"icon-512.png", "og.png"}  # app icon and default link preview stay as they are

IMG_TAG = re.compile(r"<img\b[^>]*>", re.I)
SRC = re.compile(r'\ssrc="(/img/[^"]+)"')


def optimize(dist: Path) -> dict:
    """Write the WebP copies. Returns {"/img/x.png": ("/img/x.webp", width, height), ...}
    for every picture in dist/img that Pillow can read, so <img> tags can get their size."""
    out = {}
    if Image is None:
        print("images: Pillow not installed, pictures left as they are")
        return out
    root = dist / "img"
    saved = 0
    for f in sorted(root.rglob("*")):
        if not f.is_file() or f.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp", ".gif"):
            continue
        src = "/img/" + f.relative_to(root).as_posix()
        try:
            with Image.open(f) as im:
                w, h = im.size
                convert = f.suffix.lower() in (".png", ".jpg", ".jpeg") and f.name not in SKIP
                if not convert:
                    out[src] = (src, w, h)
                    continue
                if w > MAX_W:
                    h, w = round(h * MAX_W / w), MAX_W
                    im = im.resize((w, h), Image.LANCZOS)
                im = im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") else "RGB")
                target = f.with_name(f.stem + ".opt.webp")
                im.save(target, "WEBP", quality=QUALITY, method=6)
        except Exception as e:  # a broken picture is served as it is
            print(f"images: skipped {src} ({e})")
            continue
        if target.stat().st_size < f.stat().st_size:
            saved += f.stat().st_size - target.stat().st_size
            out[src] = ("/img/" + target.relative_to(root).as_posix(), w, h)
        else:
            target.unlink()
            out[src] = (src, w, h)
    print(f"images: {len(out)} pictures checked, {saved // 1024} KB saved with WebP")
    return out


def rewrite(html: str, pics: dict) -> str:
    """Point each <img> at the light copy and add width and height when the tag has none."""
    if not pics:
        return html

    def fix(m):
        tag = m.group(0)
        s = SRC.search(tag)
        if not s or s.group(1) not in pics:
            return tag
        new, w, h = pics[s.group(1)]
        tag = tag.replace(s.group(0), f' src="{new}"', 1)
        if not re.search(r"\swidth=", tag, re.I):
            tag = tag[:4] + f' width="{w}" height="{h}"' + tag[4:]
        return tag

    return IMG_TAG.sub(fix, html)
