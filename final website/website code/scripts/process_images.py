"""Make optimised image copies for the site. Source folders are only read, never changed.

Outputs (in ../result website/img/):
  products/<slug>-480.webp, -800.webp, -1280.webp   from the photo mapped to <slug> in products.json
  logo-384.webp, logo-768.webp                      hero logo (full logo, home page only)
  logo-nav-122.webp, -244.webp, -366.webp           top-bar logo: top 85.5% of the logo (tagline strip cropped off)
  logo-og.jpg                                        Open Graph image (full logo)
  ../favicon.ico, ../apple-touch-icon.png           clean red "R" on white

Never upscales. Uses only "basic information/logo .jpeg".

Run:  python scripts/process_images.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PIL import Image, ImageDraw, ImageFont

from common import DATA_FILE, PHOTO_DIR, LOGO_FILE, OUT_DIR, PHOTO_WIDTHS, load_json

NAV_CROP = 0.855          # keep the top 85.5% of the logo height
NAV_HEIGHTS = (54, 108, 162)
PHOTO_QUALITY = 78
LOGO_QUALITY = 88


def resize_to_width(im, width):
    if width >= im.width:
        return im.copy()                      # never upscale
    h = round(im.height * width / im.width)
    return im.resize((width, h), Image.LANCZOS)


def products():
    data = load_json(DATA_FILE)
    out = OUT_DIR / "img" / "products"
    out.mkdir(parents=True, exist_ok=True)
    report = []
    for p in data["products"]:
        src = PHOTO_DIR / Path(p["photo_source"])
        if not src.is_file():
            raise SystemExit(f"ERROR: photo for {p['slug']} not found: {src}")
        with Image.open(src) as im:
            im = im.convert("RGB")
            for w in PHOTO_WIDTHS:
                if w > im.width:
                    raise SystemExit(f"ERROR: {src.name} is narrower than {w}px; would need upscaling")
                dst = out / f"{p['slug']}-{w}.webp"
                resize_to_width(im, w).save(dst, "WEBP", quality=PHOTO_QUALITY, method=6)
                report.append((dst.relative_to(OUT_DIR).as_posix(), dst.stat().st_size))
    return report


def logos():
    out = OUT_DIR / "img"
    out.mkdir(parents=True, exist_ok=True)
    report = []
    with Image.open(LOGO_FILE) as logo:
        logo = logo.convert("RGB")
        for w in (384, 768):
            dst = out / f"logo-{w}.webp"
            resize_to_width(logo, w).save(dst, "WEBP", quality=LOGO_QUALITY, method=6)
            report.append((dst.relative_to(OUT_DIR).as_posix(), dst.stat().st_size))
        resize_to_width(logo, 768).save(out / "logo-og.jpg", "JPEG", quality=85, optimize=True, progressive=True)

        crop_h = round(logo.height * NAV_CROP)
        cropped = logo.crop((0, 0, logo.width, crop_h))
        for h in NAV_HEIGHTS:
            w = round(cropped.width * h / cropped.height)
            if h > cropped.height:
                raise SystemExit("ERROR: nav logo would be upscaled")
            dst = out / f"logo-nav-{w}.webp"
            cropped.resize((w, h), Image.LANCZOS).save(dst, "WEBP", quality=LOGO_QUALITY, method=6)
            report.append((dst.relative_to(OUT_DIR).as_posix(), dst.stat().st_size))
    return report


def favicon():
    size = 256
    im = Image.new("RGB", (size, size), "#FFFFFF")
    d = ImageDraw.Draw(im)
    font = None
    for name in ("arialbd.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"):
        try:
            font = ImageFont.truetype(name, 210)
            break
        except OSError:
            continue
    if font is None:
        font = ImageFont.load_default(size=210)
    box = d.textbbox((0, 0), "R", font=font)
    x = (size - (box[2] - box[0])) / 2 - box[0]
    y = (size - (box[3] - box[1])) / 2 - box[1]
    d.text((x, y), "R", fill="#C20000", font=font)
    im.save(OUT_DIR / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
    im.resize((180, 180), Image.LANCZOS).save(OUT_DIR / "apple-touch-icon.png", optimize=True)
    return [("favicon.ico", (OUT_DIR / "favicon.ico").stat().st_size),
            ("apple-touch-icon.png", (OUT_DIR / "apple-touch-icon.png").stat().st_size)]


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    report = products() + logos() + favicon()
    for path, size in report:
        print(f"{size/1024:7.1f} KB  {path}")


if __name__ == "__main__":
    main()
