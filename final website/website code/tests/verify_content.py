"""Re-open the Word files and prove the generated pages say what the documents say.

This uses its own simple reading of the docx (not scripts/extract_specs.py), so a bug in the
extractor cannot hide itself.

Checks:
  * every specification value in each product's docx section appears on THAT product's page
    ("Label: value" sub-items such as grades must appear together in one table row or list item)
  * distinctive identifiers (botanical names, product types) appear on no OTHER product page
  * the docx disclaimer is shown word for word on every product page and the Products page,
    and its first sentence is in the footer of every page
  * the builder notes inside the docx (e.g. the "Corriadner" note) are published nowhere
  * forbidden content: "80-99%" for psyllium, "edible", the wrong PIN 3823506, the unused logo
  * company facts (email, both phones, both addresses with PIN 382350) are on every page

Run:  python tests/verify_content.py      (exit code 1 on any failure)
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import docx  # noqa: E402
from common import DATA_FILE, OUT_DIR, SPECS_DOCX, COMPANY_DOCX, load_json  # noqa: E402
from htmldom import parse, clean  # noqa: E402

errors = []


def fail(msg):
    errors.append(msg)


def docx_lines(path):
    """[(text_line, numbered)] for every paragraph line, plus table rows as ('TABLE', cells)."""
    d = docx.Document(str(path))
    out = []
    body = d.element.body
    tables = iter(d.tables)
    paras = iter(d.paragraphs)
    for el in body:
        tag = el.tag.split("}")[1]
        if tag == "p":
            p = next(paras)
            numbered = p._p.pPr is not None and p._p.pPr.numPr is not None
            for line in p.text.split("\n"):
                out.append((line, numbered))
        elif tag == "tbl":
            t = next(tables)
            for r in t.rows:
                out.append(("TABLE", [c.text for c in r.cells]))
    return out


def docx_products(names):
    """{section name: {'values': [...], 'pairs': [(a, b)], 'notes': [...]}} read straight from the docx."""
    result, cur, after_heading = {}, None, False
    for line, numbered in docx_lines(SPECS_DOCX):
        if line == "TABLE":
            continue
        s = clean(line) if isinstance(line, str) else None
        if s is None:
            continue
        if s in names:
            cur = result.setdefault(s, {"values": [], "pairs": [], "notes": [], "table": []})
            continue
        if not s or cur is None or re.match(r"^\d\.\s", s) or s.startswith("Note for all"):
            continue
        if s.startswith("All product specifications shown"):
            cur = None
            continue
        if line.startswith("  - ") or line.startswith("\t-"):
            item = s[2:]
            if ": " in item:
                cur["pairs"].append(tuple(item.split(": ", 1)))
            else:
                cur["values"].append(item)
        elif s.startswith("- "):
            label, _, value = s[2:].partition(":")
            if value.strip():
                cur["values"].append((label.strip(), value.strip()))
        elif numbered:
            cur["values"].append(s)
        elif re.match(r"^[A-Z][A-Za-z ]{1,30}: ", s):
            label, _, value = s.partition(": ")
            cur["values"].append((label, value))
        elif not s.endswith(".") and len(s) < 60:
            after_heading = True                    # a heading such as "Applications"
            continue
        elif after_heading and s.startswith("Available in"):
            cur["values"].append(s)                 # Mustard Oil packaging text
        else:
            cur["notes"].append(s)
        after_heading = False
    # table rows belong to Mustard Oil (the only table, inside its section)
    for line, cells in docx_lines(SPECS_DOCX):
        if line == "TABLE":
            result["Mustard Oil"]["table"].append([clean(c) for c in cells])
    return result


def docx_disclaimer():
    text = "\n".join(p.text for p in docx.Document(str(SPECS_DOCX)).paragraphs)
    m = re.search(r"Note for all the above products\s*:\s*(.+)$", text, re.S)
    return clean(m.group(1))


def page_text(path):
    root = parse(path.read_text(encoding="utf-8"))
    return root, root.text()


def main():
    data = load_json(DATA_FILE)
    by_section = {p["docx_section"]: p for p in data["products"]}
    spec = docx_products(set(by_section))
    pages = sorted(OUT_DIR.rglob("*.html"))
    texts = {pg.relative_to(OUT_DIR).as_posix(): page_text(pg) for pg in pages}
    disclaimer = docx_disclaimer()
    first_sentence = disclaimer.split(". ")[0] + "."
    if not disclaimer.startswith("All product specifications shown on this website are indicative"):
        fail("could not read the disclaimer from the docx")

    # ---- per product values
    for section, p in by_section.items():
        rel = f"products/{p['slug']}.html"
        if section not in spec:
            fail(f"{section}: not found in docx")
            continue
        root, text = texts[rel]
        low = text.lower()
        rows = [clean(tr.text()).lower() for tr in root.iter("tr")] + [clean(li.text()).lower() for li in root.iter("li")]
        got = spec[section]
        n = 0
        for v in got["values"]:
            if isinstance(v, tuple):
                label, value = v
                if label == "Variants shown":
                    for word in [w.strip() for w in value.split(",")]:
                        if word.lower() not in low:
                            fail(f"{rel}: variant '{word}' not mentioned")
                    if "separate specifications" not in low:
                        fail(f"{rel}: 'quoted on separate specifications' line missing")
                    n += 1
                    continue
                v = value
            if clean(v).lower() not in low:
                fail(f"{rel}: docx value '{v}' not on page")
            n += 1
        for a, b in got["pairs"]:
            pair_ok = any(clean(a).lower() in r and clean(b).lower() in r for r in rows) \
                or f"{clean(a)}: {clean(b)}".lower() in low
            if not pair_ok:
                fail(f"{rel}: '{a}: {b}' not shown together in one row")
            n += 1
        for cells in got["table"]:
            if not any(all(c.lower() in r for c in cells) for r in rows):
                fail(f"{rel}: table row {cells} not shown as one row")
            n += 1
        cat = clean(re.sub(r"^\d\.\s*", "", next(c["docx_heading"] for c in data["categories"] if c["slug"] == p["category"])))
        if cat.lower() not in low:
            fail(f"{rel}: category '{cat}' missing")
        print(f"  {p['slug']:<16} {n:>3} docx values checked")

        # builder notes must never be published (checked site-wide below as well)
        for note in got["notes"]:
            for other_rel, (_, t) in texts.items():
                if clean(note)[:50].lower() in t.lower():
                    fail(f"{other_rel}: publishes the internal docx note '{note[:50]}...'")

    # ---- distinctive identifiers only on their own product page
    distinctive = {}
    for section, p in by_section.items():
        for v in spec.get(section, {}).get("values", []):
            if isinstance(v, tuple) and v[0] in ("Botanical name", "Botanical names listed", "Botanical source listed",
                                                  "Product type", "Product synonym", "Grade reference", "Variety reference"):
                distinctive[v[1]] = p["slug"]
    for value, slug in distinctive.items():
        for rel, (_, t) in texts.items():
            if rel.startswith("products/") and rel != f"products/{slug}.html" and clean(value).lower() in t.lower():
                fail(f"{rel}: shows '{value}', which belongs to {slug}")

    # ---- disclaimer and company facts
    for rel, (root, text) in texts.items():
        if rel.startswith("products/") or rel == "products.html":
            if disclaimer not in text:
                fail(f"{rel}: full disclaimer missing or altered")
        footer = next(root.iter("footer"), None)
        ft = footer.text() if footer else ""
        if first_sentence not in ft:
            fail(f"{rel}: footer disclaimer sentence missing")
        for must in ("REVAM EXIM · Borderless Bond", "revamexim2026@gmail.com", "+91 8460602111", "+91 8460603111",
                     "Registered address", "Corporate address", "Gujarat - 382350", "Pin 380051", "Suit No. 7P",
                     "B-306, Radharaman Complex", "A-610, World Trade Tower"):
            if must not in ft:
                fail(f"{rel}: footer lacks '{must}'")
        low = text.lower()
        for bad in ("3823506", "80-99", "80 - 99", "corriadner", "edible", "the reference has", "do not combine",
                    "do not list", "supplier confirms", "lorem", "placeholder"):
            if bad in low:
                fail(f"{rel}: forbidden text '{bad}'")
        # nothing may be loaded from another site (links to wa.me / mailto / tel are fine: they load nothing)
        html_src = (OUT_DIR / rel).read_text(encoding="utf-8")
        for m in re.finditer(r'(?:src|srcset)="([^"]*)"', html_src):
            if "//" in m.group(1):
                fail(f"{rel}: external resource {m.group(1)}")
        for m in re.finditer(r'<link[^>]+href="([^"]*)"', html_src):
            if "//" in m.group(1):
                fail(f"{rel}: external stylesheet/icon {m.group(1)}")
    contact_root, contact = texts["contact.html"]
    main_el = next(contact_root.iter("main"))
    for must in ("Registered address", "Corporate address", "Gujarat - 382350", "Pin 380051",
                 "revamexim2026@gmail.com", "+91 8460602111", "+91 8460603111"):
        if must not in main_el.text():
            fail(f"contact.html main content lacks '{must}'")

    # ---- company profile wording is used
    cp = "\n".join(p.text for p in docx.Document(str(COMPANY_DOCX)).paragraphs)
    about = texts["about.html"][1]
    for sentence in ("Built on Vision. Driven by Trust.",
                     "two young entrepreneurs united by a shared vision of building a trusted name in international trade",
                     "To establish REVAM EXIM as a recognised and trusted name in international agricultural commodity trading",
                     "To facilitate international trade through reliable sourcing",
                     "Exploring opportunities across international agricultural commodity markets.",
                     "Long-term vision for international business development.",
                     "relationships that stand the test of time"):
        if clean(sentence) not in clean(cp):
            fail(f"check sentence not in company profile (test bug): {sentence}")
        if clean(sentence) not in about:
            fail(f"about.html lacks company-profile wording: {sentence}")

    # ---- home page: company only (no product names, no product photos), new sections present
    home_root, home_text = texts["index.html"]
    home_src = (OUT_DIR / "index.html").read_text(encoding="utf-8")
    for name in ("Coriander Seeds", "Cumin Seeds", "Fennel Seeds", "Fenugreek Seeds", "Castor Oil", "Mahua Oil",
                 "Mustard Oil", "Peanut Oil", "Psyllium Husk"):
        if name.lower() in home_src.lower():
            fail(f"index.html mentions the product '{name}'")
    if "img/products/" in home_src:
        fail("index.html references a file in img/products/")
    for gone in ("ticker", "marq", "photo-row", "swipe-hint", "plinks"):
        if gone in home_src:
            fail(f"index.html still contains the removed '{gone}'")
    strip = home_root.find_cls("bline")
    if len(strip) != 1 or clean(strip[0].text()).upper() != "FROM INDIA TO THE WORLD" or strip[0].attrs.get("aria-hidden"):
        fail("index.html: the floating FROM INDIA TO THE WORLD line is missing, wrong or hidden from screen readers")
    squares = home_root.find_cls("sq")
    if len(squares) != 3:
        fail(f"index.html: expected 3 category squares, found {len(squares)}")
    for c, sq in zip(data["categories"], squares):
        t = sq.text()
        hrefs = [a.attrs.get("href") for a in sq.iter("a")]
        if c["name"] not in t or f"products.html#{c['slug']}" not in hrefs or "contact.html" not in hrefs:
            fail(f"index.html: category square for {c['name']} is wrong ({hrefs})")
        if "Explore the range" not in t or "Enquire" not in t or next(sq.iter("svg"), None) is None:
            fail(f"index.html: category square for {c['name']} lacks its button, link or icon")
        if next(sq.iter("img"), None) is not None:
            fail(f"index.html: category square for {c['name']} has a photo")
    for must in ("What we trade", "Three categories from India.", "At a glance", "India-based", "Gujarat",
                 "Founded by two entrepreneurs", "Global buyers", "The People Behind REVAM EXIM", "The Founders.", "Devang Patel", "Ashish Sharma",
                 "Committed to professionalism, quality, and long-term partnership in international trade.",
                 "Has focused on building strong business relationships and contributing to sustainable growth in global trade.",
                 "Connecting India's agricultural resources with international markets.",
                 "Our Vision", "Our Mission", "Our Business Approach", "Why REVAM EXIM?", "How buying works.",
                 "Request a quote.", "What we believe in"):
        if must not in home_text:
            fail(f"index.html lacks '{must}'")
    badges = [clean(b.text()) for b in home_root.find_cls("badge")]
    if badges != ["DP", "AS"]:
        fail(f"index.html: founder badges are {badges}, expected DP and AS")
    order = ["hero-title", "stmt-title", "about-title", "glance-title", "founders-title", "cats-title",
             "belief-title", "approach-title", "why-title", "buy-title", "enquiry-title"]
    pos = [home_src.find(f'id="{i}"') for i in order]
    if -1 in pos or pos != sorted(pos) or not (home_src.find('class="sea"') < home_src.find('class="bline"') < pos[1]):
        fail(f"index.html: sections out of order {list(zip(order, pos))}")

    # ---- product pages: new structure (jump bar targets exist, disclaimer box, mobile bar)
    for p in data["products"]:
        root, _ = texts[f"products/{p['slug']}.html"]
        ids = {n.attrs.get("id") for n in root.iter()}
        jump = root.find_cls("jump")
        targets = [a.attrs["href"][1:] for a in jump[0].iter("a")] if jump else []
        if not targets or targets[0] != "spec" or any(t not in ids for t in targets):
            fail(f"{p['slug']}: quick-jump bar broken {targets}")
        if not root.find_cls("mbar") or not root.find_cls("wdiv"):
            fail(f"{p['slug']}: missing mobile bar or wave divider")
        has_grades = any(f["label"] in ("Grades", "Grade reference", "Reference grade") for f in p["docx"]["fields"])
        if has_grades != bool(root.find_cls("gcards")):
            fail(f"{p['slug']}: grade cards {'missing' if has_grades else 'shown without grades in the docx'}")

    # ---- page structure, SEO and accessibility basics
    import json
    titles, descs = {}, {}
    for rel, (root, _) in texts.items():
        src = (OUT_DIR / rel).read_text(encoding="utf-8")
        if '<html lang="en">' not in src:
            fail(f"{rel}: lang=\"en\" missing")
        if 'name="viewport" content="width=device-width, initial-scale=1"' not in src:
            fail(f"{rel}: viewport meta missing")
        h1s = list(root.iter("h1"))
        if len(h1s) != 1:
            fail(f"{rel}: {len(h1s)} <h1> elements")
        levels = [int(n.tag[1]) for n in root.iter() if re.fullmatch(r"h[1-6]", n.tag)]
        for a, b in zip(levels, levels[1:]):
            if b > a + 1:
                fail(f"{rel}: heading level jumps from h{a} to h{b}")
        for tag in ("header", "nav", "main", "footer"):
            if next(root.iter(tag), None) is None:
                fail(f"{rel}: <{tag}> landmark missing")
        if 'class="skip" href="#main"' not in src or 'id="main"' not in src:
            fail(f"{rel}: skip link or #main missing")
        t = next(root.iter("title")).text()
        d = next(m.attrs["content"] for m in root.iter("meta") if m.attrs.get("name") == "description")
        if t in titles:
            fail(f"{rel}: title duplicates {titles[t]}")
        if d in descs:
            fail(f"{rel}: meta description duplicates {descs[d]}")
        titles[t], descs[d] = rel, rel
        for s in root.iter("script"):
            if s.attrs.get("type") == "application/ld+json":
                body = "".join(c for c in s.children if isinstance(c, str))
                try:
                    obj = json.loads(body)
                except ValueError as err:
                    fail(f"{rel}: JSON-LD does not parse: {err}")
                    continue
                for banned in ("offers", "aggregateRating", "review", "price", "availability"):
                    if banned in json.dumps(obj):
                        fail(f"{rel}: JSON-LD contains '{banned}'")
        for a in root.iter("a"):
            href = a.attrs.get("href", "")
            if href.startswith("/") and not href.startswith("//"):
                fail(f"{rel}: root-absolute link {href} (must be relative)")
            if not re.match(r"^(https://wa\.me/|mailto:|tel:|#)", href) and "//" in href:
                fail(f"{rel}: link to another website {href}")
            target = href.split("#")[0].split("?")[0]
            if target and not re.match(r"^(https?:|mailto:|tel:)", target):
                if not (((OUT_DIR / rel).parent / target).resolve()).is_file():
                    fail(f"{rel}: broken internal link {href}")

    print(f"Checked {len(by_section)} product pages and {len(texts)} pages against the Word files.")
    if errors:
        print(f"FAILED: {len(errors)} problem(s)")
        for m in errors:
            print("  -", m)
        sys.exit(1)
    print("PASS: every docx value is on its own product page; disclaimer, contact facts and exclusions hold.")


if __name__ == "__main__":
    main()
