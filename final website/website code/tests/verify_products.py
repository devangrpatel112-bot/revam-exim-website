"""Fail the build if any product photo could be mixed up with another product.

Checks:
  1. every product has a photo, the source file exists, and every resized copy exists
  2. no two products share a photo (source file or output file)
  3. the photo's source file name corresponds to the product slug, and its folder to the category
  4. every <img> of a product photo on every page has alt text exactly equal to that product's name,
     its src and srcset point to one product only, and any caption / link around it names the same product
  5. every product page shows its own photo, and every spec field (label + value) from products.json
  6. logo rules: only "logo .jpeg" derivatives; hero logo on the home page only; at most two logo images

Run:  python tests/verify_products.py      (exit code 1 on any failure)
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DATA_FILE, OUT_DIR, PHOTO_DIR, PHOTO_WIDTHS, load_json  # noqa: E402
from htmldom import parse, clean  # noqa: E402

errors = []


def fail(msg):
    errors.append(msg)


def words(s):
    """'fenugreek seeds' / 'fenugreek-seeds' -> ('fenugreek', 'seed')"""
    return tuple(w[:-1] if w.endswith("s") and len(w) > 3 else w for w in re.split(r"[\s\-_]+", s.lower()) if w)


def main():
    data = load_json(DATA_FILE)
    products = data["products"]
    cats = {c["slug"]: c for c in data["categories"]}
    names = {p["slug"]: p["name"] for p in products}

    # 1-3 photo files
    seen = {}
    for p in products:
        src = p.get("photo_source")
        if not src:
            fail(f"{p['slug']}: no photo")
            continue
        path = PHOTO_DIR / src
        if not path.is_file():
            fail(f"{p['slug']}: photo file missing: {path}")
        if src in seen:
            fail(f"{p['slug']} and {seen[src]} share the photo {src}")
        seen[src] = p["slug"]
        if words(Path(src).stem) != words(p["slug"]):
            fail(f"{p['slug']}: photo file name '{Path(src).name}' does not correspond to the slug")
        if Path(src).parent.name != cats[p["category"]]["name"]:
            fail(f"{p['slug']}: photo folder '{Path(src).parent.name}' is not the category '{cats[p['category']]['name']}'")
        for w in PHOTO_WIDTHS:
            if not (OUT_DIR / "img" / "products" / f"{p['slug']}-{w}.webp").is_file():
                fail(f"{p['slug']}: resized photo {w}w missing")
    if len(set(p["slug"] for p in products)) != len(products):
        fail("duplicate slugs in products.json")

    # 4 every product <img> on every page
    pages = sorted(OUT_DIR.rglob("*.html"))
    img_re = re.compile(r"img/products/([a-z0-9-]+)-(\d+)\.webp")
    logo_counts = {}
    for page in pages:
        rel = page.relative_to(OUT_DIR).as_posix()
        root = parse(page.read_text(encoding="utf-8"))
        n_logo = 0
        for img in root.iter("img"):
            src, srcset = img.attrs.get("src", ""), img.attrs.get("srcset", "")
            if "logo" in src:
                n_logo += 1
                if "logo 2" in src or "0.5x" in src or "0.5x" in srcset:
                    fail(f"{rel}: forbidden logo file used")
                continue
            slugs = set(m.group(1) for m in img_re.finditer(src + " " + srcset))
            if not slugs:
                fail(f"{rel}: image that is neither logo nor product photo: {src}")
                continue
            if len(slugs) != 1:
                fail(f"{rel}: one <img> mixes photos of {sorted(slugs)}")
                continue
            slug = slugs.pop()
            if slug not in names:
                fail(f"{rel}: image for unknown product '{slug}'")
                continue
            alt = img.attrs.get("alt")
            if alt != names[slug]:
                fail(f"{rel}: alt '{alt}' should be '{names[slug]}' for photo {slug}")
            for attr in ("width", "height"):
                if not img.attrs.get(attr):
                    fail(f"{rel}: product photo {slug} has no {attr} attribute")
            fig = img.ancestor("figure")
            if fig is not None:
                cap = next(fig.iter("figcaption"), None)
                if cap is None or clean(cap.text()).rstrip(" ›") != names[slug]:
                    fail(f"{rel}: caption '{cap.text() if cap else None}' does not match photo {slug}")
            link = img.ancestor("a")
            if link is not None and not link.attrs.get("href", "").endswith(f"{slug}.html"):
                fail(f"{rel}: photo {slug} is inside a link to {link.attrs.get('href')}")
            if fig is not None:
                for a in fig.iter("a"):
                    if a.attrs.get("href", "").endswith(".html") and not a.attrs["href"].endswith(f"{slug}.html"):
                        fail(f"{rel}: caption link {a.attrs['href']} does not match photo {slug}")
        logo_counts[rel] = n_logo

    # 5 product pages: own photo + every field
    for p in products:
        page = OUT_DIR / "products" / f"{p['slug']}.html"
        if not page.is_file():
            fail(f"{p['slug']}: page missing")
            continue
        root = parse(page.read_text(encoding="utf-8"))
        # The hero photo is this product's own. Any other product photo may appear ONLY as a
        # related-product card: same category, not this product, inside its own link, named correctly.
        same_cat = {q["slug"] for q in products if q["category"] == p["category"] and q["slug"] != p["slug"]}
        hero, related = [], []
        for img in root.iter("img"):
            m = img_re.search(img.attrs.get("src", ""))
            if not m:
                continue
            slug = m.group(1)
            if img.ancestor_cls("pd-photo") is not None:
                hero.append(slug)
            elif img.ancestor_cls("related") is not None:
                related.append(slug)
                card = img.ancestor_cls("rcard")
                if card is None or clean(card.text()) != names[slug]:
                    fail(f"{p['slug']}: related card for {slug} is named '{card.text() if card else None}'")
                if img.attrs.get("loading") != "lazy" or not img.attrs.get("src", "").endswith("-480.webp"):
                    fail(f"{p['slug']}: related photo {slug} should be the lazy 480 px copy")
            else:
                fail(f"{p['slug']}: product photo {slug} outside the hero and the related cards")
        if hero != [p["slug"]]:
            fail(f"{p['slug']}: hero shows photos {hero} instead of exactly its own")
        if set(related) != same_cat or len(related) != len(same_cat):
            fail(f"{p['slug']}: related photos {sorted(related)} should be exactly {sorted(same_cat)}")
        for rel_root in root.find_cls("related"):
            for slug in names:
                if slug == p["slug"]:
                    continue
                q = next(x for x in products if x["slug"] == slug)
                for f in q["docx"]["fields"]:
                    if f["label"] in ("Botanical name", "Botanical names", "Botanical source", "Grade reference") \
                            and f["value"] in rel_root.text():
                        fail(f"{p['slug']}: related cards show data of {slug}")
        h1 = [clean(h.text()) for h in root.iter("h1")]
        if h1 != [p["name"]]:
            fail(f"{p['slug']}: h1 is {h1}")
        text = root.text().lower()
        for f in p["docx"]["fields"]:
            if f["label"] in ("Category", "Variants"):
                continue
            if f["label"].lower() not in text:
                fail(f"{p['slug']}: spec label '{f['label']}' missing")
            for piece in ([f["value"]] if f.get("value") else []) + f.get("items", []):
                if clean(piece).lower() not in text and not all(
                        clean(x).lower() in text for x in piece.split(": ", 1)):
                    fail(f"{p['slug']}: spec value '{piece}' missing")

    # home page: company only, no product photos at all
    home = parse((OUT_DIR / "index.html").read_text(encoding="utf-8"))
    for img in home.iter("img"):
        if "img/products/" in img.attrs.get("src", "") + img.attrs.get("srcset", ""):
            fail(f"index.html shows a product photo: {img.attrs.get('src')}")

    # 6 logos
    if logo_counts.get("index.html") != 2:
        fail(f"index.html should show exactly 2 logo images (top bar + hero), found {logo_counts.get('index.html')}")
    for rel, n in logo_counts.items():
        if rel != "index.html" and n != 1:
            fail(f"{rel} should show only the top-bar logo, found {n} logo images")

    print(f"Checked {len(products)} products, {len(pages)} pages.")
    if errors:
        print(f"FAILED: {len(errors)} problem(s)")
        for m in errors:
            print("  -", m)
        sys.exit(1)
    print("PASS: every product has its own photo, alt text, caption and spec fields; logo rules hold.")


if __name__ == "__main__":
    main()
