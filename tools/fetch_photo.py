#!/usr/bin/env python3
"""
fetch_photo.py — download, verify, and optimize a vehicle photo.

Saves into static/images/photos/<slug>-N.jpg and prints the local path to drop
into the PHOTOS map in backend/seed_data.py. Hotlinking is never used — the site
only ever references the LOCAL file.

USAGE
  python3 tools/fetch_photo.py <slug> <image-url> [<image-url> ...]
  python3 tools/fetch_photo.py 2017-volkswagen-golf-gt-midnight-black "https://…/golf.jpg"

RULES ENFORCED (a URL is skipped, with a reason, if it fails any of these)
  • Rejects data: (base64) URLs  -> use the browser's "Copy Image Address" instead.
  • Requires HTTP 200 and an image/* content-type.
  • Rejects tiny images (< 15 KB on disk, or long side < 600 px) -> grab full size.
  • Rejects non-images / corrupt files (must open in Pillow).
  • Downscales to <= 1200 px on the long side, re-encodes JPEG q82 (progressive).
    PNG is kept only when the image actually has transparency.
"""
import os
import sys
import subprocess

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "static", "images", "photos")
URL_DIR = "/static/images/photos"

MAX_DIM = 1200          # long side cap
JPEG_QUALITY = 82
MIN_BYTES = 15_000      # smaller than this => almost certainly a thumbnail/placeholder
MIN_LONG_SIDE = 600     # px
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")


def _curl(url, dest):
    """Fetch url -> dest. Returns (ok, http_code, content_type, bytes)."""
    p = subprocess.run(
        ["curl", "-sS", "-L", "--max-time", "40", "-A", UA,
         "-o", dest, "-w", "%{http_code}\t%{content_type}\t%{size_download}", url],
        capture_output=True, text=True,
    )
    parts = (p.stdout or "\t\t").split("\t")
    code = parts[0].strip() if parts else ""
    ctype = parts[1].strip() if len(parts) > 1 else ""
    size = int(parts[2]) if len(parts) > 2 and parts[2].strip().isdigit() else 0
    return (p.returncode == 0, code, ctype, size)


def _next_index(slug):
    n = 1
    while os.path.exists(os.path.join(OUT_DIR, f"{slug}-{n}.jpg")) or \
            os.path.exists(os.path.join(OUT_DIR, f"{slug}-{n}.png")):
        n += 1
    return n


def fetch(slug, url):
    if url.strip().lower().startswith("data:"):
        return None, ("That's a base64 data: URL (huge, gets truncated). "
                      "Right-click the image -> 'Copy Image Address' and paste that instead.")

    os.makedirs(OUT_DIR, exist_ok=True)
    tmp = os.path.join(OUT_DIR, f".{slug}.tmp")
    ok, code, ctype, size = _curl(url, tmp)
    if not ok or code != "200":
        _rm(tmp)
        return None, f"download failed (HTTP {code or 'error'}) — dead or blocked link"
    if not ctype.startswith("image/"):
        _rm(tmp)
        return None, f"not an image (content-type {ctype or 'unknown'}) — likely an HTML/redirect page"
    if size < MIN_BYTES:
        _rm(tmp)
        return None, f"too small ({size} bytes) — looks like a thumbnail; grab the full-size image"

    try:
        im = Image.open(tmp)
        im.load()
    except Exception as e:
        _rm(tmp)
        return None, f"could not decode image ({e})"

    w, h = im.size
    if max(w, h) < MIN_LONG_SIDE:
        _rm(tmp)
        return None, f"low resolution ({w}x{h}) — grab a larger version"

    has_alpha = im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info)
    n = _next_index(slug)
    if has_alpha:
        ext = "png"
        out = im.convert("RGBA")
    else:
        ext = "jpg"
        out = im.convert("RGB")

    scale = MAX_DIM / float(max(w, h))
    if scale < 1:
        out = out.resize((round(w * scale), round(h * scale)), Image.LANCZOS)

    final = os.path.join(OUT_DIR, f"{slug}-{n}.{ext}")
    if ext == "jpg":
        out.save(final, "JPEG", quality=JPEG_QUALITY, optimize=True, progressive=True)
    else:
        out.save(final, "PNG", optimize=True)
    _rm(tmp)

    kb = os.path.getsize(final) // 1024
    return (f"{URL_DIR}/{os.path.basename(final)}",
            f"{out.size[0]}x{out.size[1]}, {kb} KB"), None


def _rm(p):
    try:
        os.remove(p)
    except OSError:
        pass


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    slug, urls = argv[1], argv[2:]
    saved = []
    for url in urls:
        rel, err = fetch(slug, url)
        if err:
            print(f"  SKIP  {url[:70]}\n        -> {err}")
        else:
            path, meta = rel
            print(f"  OK    {path}   ({meta})")
            saved.append(os.path.basename(path))
    if saved:
        print("\nAdd to PHOTOS in backend/seed_data.py:")
        files = ", ".join(f'"{f}"' for f in saved)
        print(f'    "{slug}": [{files}],')
    return 0 if saved else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
