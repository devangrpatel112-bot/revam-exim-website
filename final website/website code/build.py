"""Build the REVAM EXIM static site into ../result website/.

Every product page is generated from data/products.json (the single source of the
photo-to-product mapping and of all specifications) and data/site.json (company content).

Run:  python build.py          (images must already exist: run scripts/process_images.py, or use make.py)
"""
import datetime
import html
import json
import re
import shutil
import sys
from urllib.parse import quote

from common import (DATA_FILE, SITE_FILE, SRC_DIR, OUT_DIR, PHOTO_WIDTHS, load_json)

TPL_DIR = SRC_DIR / "templates"

# Labels that get their own block on the product page instead of a row in the main table.
GRADE_LABELS = {"Grades", "Grade reference", "Reference grade", "Swell volume (minimum)", "Light extraneous matter"}
PACK_LABELS = {"Packaging", "Loading", "Shelf life"}
OWN_BLOCK_LABELS = {"Suggested buyer sectors"}
HIDDEN_LABELS = {"Category"}        # shown as the page's category already
REPLACED_LABELS = {"Variants"}      # Peanut Oil: replaced by a "quoted separately" note (see products.json site_notes)
KEY_FACTS = [                       # (strip label, docx labels in order of preference)
    ("Origin", ["Origin"]),
    ("Botanical name", ["Botanical name", "Botanical names", "Botanical source", "Source"]),
    ("Form", ["Form"]),
    ("Colour", ["Colour", "Appearance"]),
]

e = html.escape

# Simple line icons (24x24, stroke = currentColor). Decorative only: always aria-hidden.
ICONS = {
    "globe": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3.5 3 14.5 0 18M12 3c-3 3.5-3 14.5 0 18"/>',
    "pin": '<path d="M12 21s-7-6.5-7-12a7 7 0 0 1 14 0c0 5.5-7 12-7 12z"/><circle cx="12" cy="9" r="2.5"/>',
    "people": '<circle cx="9" cy="8" r="3"/><circle cx="17" cy="9" r="2.5"/><path d="M3 20c0-3.5 2.7-6 6-6s6 2.5 6 6M15 14.6c3.3-.4 6 1.6 6 5.4"/>',
    "buyers": '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M3 13h18"/>',
    "leaf": '<path d="M5 19c0-8 5-14 14-14 0 9-6 14-14 14z"/><path d="M5 19l9-9"/>',
    "drop": '<path d="M12 3s6.5 7.2 6.5 11.5a6.5 6.5 0 0 1-13 0C5.5 10.2 12 3 12 3z"/><path d="M9 15a3 3 0 0 0 3 3"/>',
    "grain": '<path d="M12 22V8"/><path d="M12 13c-3 0-4.5-2-4.5-4.5 3 0 4.5 2 4.5 4.5zM12 13c3 0 4.5-2 4.5-4.5-3 0-4.5 2-4.5 4.5zM12 8.5C9.5 8.5 8.5 6.5 8.5 4.5c2.5 0 3.5 2 3.5 4zM12 8.5c2.5 0 3.5-2 3.5-4-2.5 0-3.5 2-3.5 4zM12 18c-3 0-4.5-2-4.5-4.5 3 0 4.5 2 4.5 4.5zM12 18c3 0 4.5-2 4.5-4.5-3 0-4.5 2-4.5 4.5z"/>',
    "cube": '<path d="M12 3l8 4.5v9L12 21l-8-4.5v-9z"/><path d="M12 12l8-4.5M12 12v9M12 12L4 7.5"/>',
    "palette": '<path d="M12 3a9 9 0 1 0 0 18c1.4 0 2-1 2-2s-1-1.5-1-2.5 1-1.5 2-1.5h2a4 4 0 0 0 4-4c0-4.4-4-8-9-8z"/><circle cx="7.5" cy="11" r="1.2"/><circle cx="10.5" cy="7" r="1.2"/><circle cx="15" cy="7.5" r="1.2"/>',
    "bag": '<path d="M6 8h12l-1 12H7L6 8z"/><path d="M9 8V6a3 3 0 0 1 6 0v2"/>',
    "container": '<rect x="2" y="7" width="20" height="11" rx="1"/><path d="M6 10v5M10 10v5M14 10v5M18 10v5"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/>',
    "check": '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    "doc": '<path d="M7 3h7l4 4v14H7z"/><path d="M14 3v4h4M10 12h5M10 16h5"/>',
    "star": '<path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1-4.4-4.3 6.1-.9z"/>',
    "users": '<circle cx="12" cy="8" r="3.5"/><path d="M5 20c0-3.9 3.1-6.5 7-6.5s7 2.6 7 6.5"/>',
}


def icon(name):
    return f'<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">{ICONS[name]}</svg>'




def render(template, ctx):
    def sub(m):
        key = m.group(1)
        if key not in ctx:
            raise KeyError(f"template placeholder '{key}' has no value")
        return str(ctx[key])
    return re.sub(r"\{\{\s*(\w+)\s*\}\}", sub, template)


def tpl(name):
    return (TPL_DIR / name).read_text(encoding="utf-8")


def srcset(prefix, slug):
    return ", ".join(f"{prefix}img/products/{slug}-{w}.webp {w}w" for w in PHOTO_WIDTHS)


def product_img(root, p, sizes, cls="", eager=False):
    """The one place product <img> tags are made: src, srcset and alt all come from the product record."""
    load = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    c = f' class="{cls}"' if cls else ""
    return (f'<img{c} src="{root}img/products/{p["slug"]}-800.webp" srcset="{srcset(root, p["slug"])}" '
            f'sizes="{sizes}" width="1280" height="720" alt="{e(p["name"])}" {load}>')


def field(p, *labels):
    for f in p["docx"]["fields"]:
        if f["label"] in labels:
            return f
    return None


def card_fact(p):
    f = field(p, p["card_fact"])
    return f"{f['label']}: {f['value']}"


def disp(value):
    """Display a docx value: only the first letter may be capitalised (e.g. 'cosmetic, ...')."""
    return value[:1].upper() + value[1:] if value else value


# ----------------------------------------------------------------- shared blocks

def address_html(a):
    return "<br>".join(e(line) for line in a["lines"])


def vision_mission(site):
    return f"""<div class="duo">
<div class="vm vm-grey rev"><span class="eyebrow">Where we are going</span><h2>Our Vision</h2><p>{e(site['vision'])}</p></div>
<div class="vm vm-cream rev"><span class="eyebrow">What we do every day</span><h2>Our Mission</h2><p>{e(site['mission'])}</p></div>
</div>"""


def approach(site):
    cards = "\n".join(
        f'<li class="card rev"><span class="ico" aria-hidden="true">{i}</span><h3>{e(t)}</h3><p>{e(d)}</p></li>'
        for i, (t, d) in enumerate(site["approach"]["items"], 1))
    return f"""<section class="sec sec-grey" aria-labelledby="approach-title">
<div class="wrap">
<div class="sec-head"><h2 id="approach-title" class="rev">Our Business Approach</h2><p>{e(site['approach']['intro'])}</p></div>
<ul class="cards cards-3">
{cards}
</ul>
</div>
</section>"""


def why(site):
    items = "\n".join(f"<li>{e(t)}</li>" for t in site["why"])
    return f"""<section class="sec" aria-labelledby="why-title">
<div class="wrap">
<div class="sec-head"><h2 id="why-title" class="rev">Why REVAM EXIM?</h2></div>
<ul class="why rev">
{items}
</ul>
</div>
</section>"""


def buying(site):
    steps = "\n".join(
        f'<li class="card rev"><span class="num" aria-hidden="true">{i}</span><h3><span class="sr-only">Step {i}: </span>{e(t)}</h3><p>{e(d)}</p></li>'
        for i, (t, d) in enumerate(site["buying_steps"], 1))
    return f"""<section class="sec sec-grey" aria-labelledby="buy-title">
<div class="wrap">
<div class="sec-head"><h2 id="buy-title" class="rev">How buying works.</h2><p>Four simple steps from first enquiry to documents.</p></div>
<ol class="cards cards-4">
{steps}
</ol>
</div>
</section>"""


def philosophy(site):
    return "\n".join(f"<p>{e(t)}</p>" for t in site["philosophy"])


def enquiry(site, data, heading, by_category=False):
    if by_category:
        label = "Product category"
        options = "\n".join(f'<option value="{c["slug"]}">{e(c["name"])}</option>' for c in data["categories"])
    else:
        label = "Product"
        groups = []
        for c in data["categories"]:
            opts = "".join(f'<option value="{p["slug"]}">{e(p["name"])}</option>'
                           for p in data["products"] if p["category"] == c["slug"])
            groups.append(f'<optgroup label="{e(c["name"])}">{opts}</optgroup>')
        options = "\n".join(groups)
    phones = "\n".join(f'<a href="tel:{ph["tel"]}">{e(ph["display"])}</a>' for ph in site["phones"])
    return render(tpl("partials/enquiry.html"), {
        "enquiry_heading": e(heading), "email": site["email"], "product_options": options,
        "product_label": label, "choose_text": "Choose a category" if by_category else "Choose a product",
        "contact_line_phones": phones, "wa_main": site["phones"][0]["wa"]})


# ----------------------------------------------------------------- JSON-LD

def jsonld(obj):
    text = json.dumps(obj, ensure_ascii=False, indent=1).replace("</", "<\\/")
    return f'<script type="application/ld+json">\n{text}\n</script>\n'


def abs_url(site, path):
    return (site["site_url"].rstrip("/") + "/" + path) if site["site_url"] else path


def org_jsonld(site):
    def addr(a):
        return {"@type": "PostalAddress", "name": a["label"], "streetAddress": a["street"],
                "addressLocality": a["locality"], "addressRegion": a["region"],
                "postalCode": a["postal"], "addressCountry": "IN"}
    obj = {
        "@context": "https://schema.org", "@type": "Organization",
        "name": site["name"], "slogan": site["tagline"], "description": site["description"],
        "email": site["email"], "telephone": [ph["display"] for ph in site["phones"]],
        "founder": [{"@type": "Person", "name": n} for n in site["founders"]],
        "address": [addr(site["addresses"]["registered"]), addr(site["addresses"]["corporate"])],
        "logo": abs_url(site, "img/logo-768.webp"),
    }
    if site["site_url"]:
        obj["url"] = site["site_url"]
    return jsonld(obj)


def product_jsonld(site, p, cat):
    props = [{"@type": "PropertyValue", "name": f["label"], "value": f["value"]}
             for f in p["docx"]["fields"] if f.get("value") and f["label"] not in HIDDEN_LABELS | REPLACED_LABELS]
    obj = {"@context": "https://schema.org", "@type": "Product", "name": p["name"],
           "category": cat["name"], "image": abs_url(site, f"img/products/{p['slug']}-1280.webp"),
           "description": f"{p['name']} ({cat['name']}). {card_fact(p)}.",
           "additionalProperty": props}
    origin = field(p, "Origin")
    if origin and origin["value"].startswith("India"):
        obj["countryOfOrigin"] = {"@type": "Country", "name": "India"}
    return jsonld(obj)


# ----------------------------------------------------------------- product page parts

WAVES = ('<div class="wdiv" aria-hidden="true">'
         '<div class="wave wave-back"><svg viewBox="0 0 2880 120" preserveAspectRatio="none" focusable="false"><path d="M0 50 q90 -34 180 0 t180 0 t180 0 t180 0 t180 0 t180 0 t180 0 t180 0 t180 0 t180 0 t180 0 t180 0 t180 0 t180 0 t180 0 t180 0 V120 H0Z" fill="#BCD6EE" fill-opacity=".7"/></svg></div>'
         '<div class="wave wave-front"><svg viewBox="0 0 2880 120" preserveAspectRatio="none" focusable="false"><path d="M0 50 q90 -34 180 0 t180 0 t180 0 t180 0 t180 0 t180 0 t180 0 t180 0 t180 0 t180 0 t180 0 t180 0 t180 0 t180 0 t180 0 t180 0 V120 H0Z" fill="#8DB8E0" fill-opacity=".75"/></svg></div>'
         '</div>')
FACT_ICONS = {"Origin": "globe", "Botanical name": "leaf", "Form": "cube", "Colour": "palette"}


def table(rows, head=None, title_id=None):
    """A real table. Two-column tables fit phones; wider ones scroll inside their own box."""
    thead = ""
    if head:
        thead = "<thead><tr>" + "".join(f'<th scope="col">{e(h)}</th>' for h in head) + "</tr></thead>"
    body = []
    for r in rows:
        cells = f'<th scope="row">{e(r[0])}</th>' + "".join(f"<td>{c}</td>" for c in r[1:])
        body.append(f"<tr>{cells}</tr>")
    label = f' aria-labelledby="{title_id}"' if title_id else ""
    if max(len(r) for r in rows) > 2:
        return (f'<div class="tbl-box tbl-scroll" role="region" tabindex="0"{label}><table class="spec">{thead}'
                f'<tbody>{"".join(body)}</tbody></table></div>')
    return f'<div class="tbl-box"><table class="spec"{label}>{thead}<tbody>{"".join(body)}</tbody></table></div>'


def value_html(f):
    out = e(disp(f["value"])) if f.get("value") else ""
    if f.get("items"):
        out += ("<br>" if out else "") + "<br>".join(e(i) for i in f["items"])
    return out


def icard(ic, title, body, extra_cls=""):
    return (f'<div class="icard rev{extra_cls}"><span class="ico-c" aria-hidden="true">{icon(ic)}</span>'
            f'<h3>{e(title)}</h3>{body}</div>')


def ilist(items, ic):
    return '<ul class="ilist">' + "".join(
        f'<li><span class="ic" aria-hidden="true">{icon(ic)}</span><span>{e(x)}</span></li>' for x in items) + "</ul>"


def section(sid, title, body):
    return f'<section id="{sid}" class="pd-sec" aria-labelledby="{sid}-title">\n<h2 id="{sid}-title">{e(title)}</h2>\n{body}\n</section>'


def product_sections(p):
    """Returns [(id, jump-bar label, html)] in page order."""
    d = p["docx"]
    parts = []

    # 1. Specification table
    rows = [(f["label"], value_html(f)) for f in d["fields"]
            if f["label"] not in GRADE_LABELS | PACK_LABELS | OWN_BLOCK_LABELS | HIDDEN_LABELS | REPLACED_LABELS]
    notes = "".join(f'<p class="note-line">{e(n)}</p>' for n in p.get("site_notes", []))
    parts.append(("spec", "Specification",
                  section("spec", "Specification", table(rows, head=("Parameter", "Indicative value"), title_id="spec-title") + notes)))

    # 2. The docx's own sections (Mustard Oil): table, packaging text, lists
    pack_text, more = None, []
    for s in d["sections"]:
        if "table" in s:
            t = s["table"]
            parts.append(("quality", "Quality parameters", section(
                "quality", s["title"], table([[r[0]] + [e(c) for c in r[1:]] for r in t["rows"]], head=t["header"],
                                             title_id="quality-title"))))
        elif s["title"].lower() == "packaging":
            pack_text = s.get("text")
        else:
            title = s["title"][:1] + s["title"][1:].lower()       # "Documentation Available on Request" -> sentence case
            ic = "doc" if "document" in title.lower() else "check"
            body = ilist(s["items"], ic) if s.get("items") else f"<p>{e(s.get('text', ''))}</p>"
            more.append(icard("doc" if ic == "doc" else "star", title, body))

    # 3. Grades as cards
    cards = []
    lead = ""
    g = field(p, "Grades")
    swell, lem = field(p, "Swell volume (minimum)"), field(p, "Light extraneous matter")
    if swell and lem:
        sw = dict(x.split(": ", 1) for x in swell["items"])
        lm = dict(x.split(": ", 1) for x in lem["items"])
        if g and g.get("value"):
            lead = f'<p class="grade-lead">Grades: {e(g["value"])}</p>'
        for x in swell["items"]:
            gr = x.split(": ", 1)[0]
            cards.append(f'<li class="gcard rev"><span class="glabel">Grade</span><span class="gname">{e(gr)}</span>'
                         f'<dl><div><dt>{e(swell["label"])}</dt><dd>{e(sw[gr])}</dd></div>'
                         f'<div><dt>{e(lem["label"])}</dt><dd>{e(lm[gr])}</dd></div></dl></li>')
    elif g and g.get("items"):
        for x in g["items"]:
            name, desc = x.split(": ", 1)
            cards.append(f'<li class="gcard rev"><span class="glabel">Grade</span><span class="gname">{e(name)}</span>'
                         f'<p>{e(desc)}</p></li>')
    for lbl in ("Grade reference", "Reference grade"):
        f = field(p, lbl)
        if f:
            cards.append(f'<li class="gcard rev"><span class="glabel">{e(f["label"])}</span>'
                         f'<span class="gname" style="font-size:22px">{e(f["value"])}</span></li>')
    if cards:
        title = "Grades" if len(cards) > 1 else "Grade"
        parts.append(("grades", title, section("grades", title, lead + '<ul class="gcards">' + "".join(cards) + "</ul>")))

    # 4. Packaging, loading, shelf life
    boxes = []
    pk = field(p, "Packaging")
    if pk:
        body = ("<ul>" + "".join(f"<li>{e(x)}</li>" for x in pk["items"]) + "</ul>") if pk.get("items") else f"<p>{e(pk['value'])}</p>"
        boxes.append(icard("bag", "Packaging", body))
    elif pack_text:
        boxes.append(icard("bag", "Packaging", f"<p>{e(pack_text)}</p>"))
    ld = field(p, "Loading")
    if ld:
        body = ("<ul>" + "".join(f"<li>{e(x)}</li>" for x in ld["items"]) + "</ul>") if ld.get("items") else f"<p>{e(ld['value'])}</p>"
        boxes.append(icard("container", "Loading", body))
    sl = field(p, "Shelf life")
    if sl:
        boxes.append(icard("clock", "Shelf life", f"<p>{e(sl['value'])}</p>"))
    if boxes:
        title = "Packaging and loading" if (ld or sl) else "Packaging"
        parts.append(("packaging", title, section("packaging", title, '<div class="icards">' + "".join(boxes) + "</div>")))

    # 5. Applications, documentation, buyer sectors
    bs = field(p, "Suggested buyer sectors")
    if bs:
        more.insert(0, icard("users", "Suggested buyer sectors", f"<p>{e(disp(bs['value']))}</p>"))
    if more:
        if any("ocumentation" in m for m in more):
            sid, label, title = "documentation", "Documentation", "Applications and documentation"
        else:
            sid, label, title = "buyers", "Buyer sectors", "Suggested buyer sectors" if len(more) == 1 else "More information"
        if bs and len(more) == 1:
            more = [f'<div class="icard rev"><span class="ico-c" aria-hidden="true">{icon("users")}</span><p>{e(disp(bs["value"]))}</p></div>']
        parts.append((sid, label, section(sid, title, '<div class="icards">' + "".join(more) + "</div>")))
    return parts


def key_facts(p):
    out = []
    for strip_label, labels in KEY_FACTS:
        f = field(p, *labels)
        if f:
            out.append(f'<div><dt><span class="ico-c" aria-hidden="true">{icon(FACT_ICONS[strip_label])}</span>'
                       f'{e(f["label"])}</dt><dd>{e(disp(f["value"]))}</dd></div>')
    return out


# ----------------------------------------------------------------- pages

def page(site, data, *, root, title, description, content, current=None, extra_jsonld="", path="", body_class=""):
    first_sentence = data["disclaimer"].split(". ")[0] + "."
    phones = "\n".join(
        f'<li><a href="tel:{ph["tel"]}">{e(ph["display"])}</a> · <a href="https://wa.me/{ph["wa"]}">WhatsApp</a></li>'
        for ph in site["phones"])
    url_meta = ""
    if site["site_url"]:
        url_meta = (f'<link rel="canonical" href="{abs_url(site, path)}">\n'
                    f'<meta property="og:url" content="{abs_url(site, path)}">\n')
    og_image = abs_url(site, "img/logo-og.jpg") if site["site_url"] else f"{root}img/logo-og.jpg"
    ctx = {
        "root": root, "title": e(title), "description": e(description), "content": content,
        "og_image": og_image, "url_meta": url_meta, "jsonld": extra_jsonld,
        "cur_products": ' aria-current="page"' if current == "products" else "",
        "cur_about": ' aria-current="page"' if current == "about" else "",
        "cur_contact": ' aria-current="page"' if current == "contact" else "",
        "company_description": e(site["description"]),
        "registered_address": address_html(site["addresses"]["registered"]),
        "corporate_address": address_html(site["addresses"]["corporate"]),
        "email": site["email"], "footer_phones": phones,
        "disclaimer_short": e(first_sentence), "year": datetime.date.today().year,
        "body_attr": f' class="{body_class}"' if body_class else "",
    }
    return render(tpl("layout.html"), ctx)


def build_home(site, data):
    """Home page: company only. No product names and no product photos (tested by verify_content.py)."""
    glance = "\n".join(
        f'<li class="gl rev"><span class="ico-c" aria-hidden="true">{icon(ic)}</span><h3>{e(t)}</h3><p>{e(d)}</p></li>'
        for ic, t, d in site["glance"])
    glance = f"""<section class="sec sec-grey" aria-labelledby="glance-title">
<div class="wrap">
<div class="sec-head"><span class="eyebrow">At a glance</span><h2 id="glance-title" class="rev">REVAM EXIM in brief.</h2></div>
<ul class="glance">
{glance}
</ul>
</div>
</section>"""

    badges = ("badge-red", "badge-gold")
    cards = []
    for n, name in enumerate(site["founders"]):
        initials = "".join(w[0] for w in name.split())
        cards.append(f'<li class="fcard rev"><span class="badge {badges[n % 2]}" aria-hidden="true">{e(initials)}</span>'
                     f'<div><h3>{e(name)}</h3><span class="role">Founder</span><p>{e(site["founder_lines"][name])}</p></div></li>')
    founders = f"""<section class="sec" aria-labelledby="founders-title">
<div class="wrap">
<div class="sec-head"><span class="eyebrow">The People Behind REVAM EXIM</span><h2 id="founders-title" class="rev">The Founders.</h2></div>
<ul class="fgrid">
{chr(10).join(cards)}
</ul>
</div>
</section>"""

    squares = []
    for c in data["categories"]:
        cc = site["category_copy"][c["slug"]]
        lines = "".join(f"<p>{e(t)}</p>" for t in cc["lines"])
        squares.append(f"""<article class="sq {cc['style']} rev" aria-labelledby="t-{c['slug']}">
<span class="sq-ico" aria-hidden="true">{icon(cc['icon'])}</span>
<span class="eyebrow">{e(c['name'])}</span>
<h3 id="t-{c['slug']}">{e(c['tile_headline'])}</h3>
{lines}
<div class="actions"><a class="pill {cc['pill']}" href="products.html#{c['slug']}">Explore the range</a><a class="lnk{cc['lnk']}" href="contact.html">Enquire ›</a></div>
</article>""")
    category_squares = f"""<section id="products" class="sec" style="padding-top:0" aria-labelledby="cats-title">
<div class="wrap">
<div class="sec-head"><span class="eyebrow">What we trade</span><h2 id="cats-title" class="rev">Three categories from India.</h2></div>
<div class="cat3">
{chr(10).join(squares)}
</div>
</div>
</section>"""

    content = render(tpl("home.html"), {
        "company_description": e(site["description"]), "glance": glance, "founders": founders,
        "category_squares": category_squares, "philosophy": philosophy(site),
        "vision_mission": vision_mission(site), "approach": approach(site), "why": why(site),
        "buying": buying(site), "enquiry": enquiry(site, data, "Request a quote.", by_category=True),
    })
    return page(site, data, root="", title="REVAM EXIM | Borderless Bond",
                description="REVAM EXIM is an India-based international trading and export venture specialising in agricultural commodities, spices, seeds and natural oils. Borderless Bond.",
                content=content, extra_jsonld=org_jsonld(site), path="")


def build_about(site, data):
    content = render(tpl("about.html"), {
        "company_description": e(site["description"]),
        "about_paragraphs": "\n".join(f"<p>{e(t)}</p>" for t in site["about"]["paragraphs"]),
        "founders": "".join(f"<li>{e(n)}</li>" for n in site["founders"]),
        "vision_mission": vision_mission(site), "approach": approach(site), "why": why(site),
        "philosophy": philosophy(site),
    })
    return page(site, data, root="", title="About us | REVAM EXIM", current="about", path="about.html",
                description="REVAM EXIM was founded by Devang Patel and Ashish Sharma. Read our story, vision, mission, business approach and the Borderless Bond philosophy.",
                content=content)


def build_products(site, data):
    secs = []
    for c in data["categories"]:
        cc = site["category_copy"][c["slug"]]
        prods = [p for p in data["products"] if p["category"] == c["slug"]]
        cards = []
        for p in prods:
            img = product_img("", p, "(min-width: 1000px) 390px, (min-width: 600px) 48vw, 266px")
            cards.append(f"""<li class="rev"><a class="pcard" href="products/{p['slug']}.html">
<div class="pimg">{img}</div>
<div class="pbody"><h3>{e(p['name'])}</h3><p class="fact">{e(card_fact(p))}</p><span class="more" aria-hidden="true">View specification ›</span></div>
</a></li>""")
        n = len(prods)
        secs.append(f"""<section id="{c['slug']}" class="cat" aria-labelledby="h-{c['slug']}">
<div class="cat-tile {cc['style']} rev"><span class="sq-ico" aria-hidden="true">{icon(cc['icon'])}</span>
<div><span class="count">{n} product{'s' if n != 1 else ''}</span><h2 id="h-{c['slug']}">{e(c['name'])}</h2><p>{e(" ".join(cc['lines']))}</p></div></div>
<ul class="pgrid">
{chr(10).join(cards)}
</ul>
</section>""")
    content = render(tpl("products.html"), {"category_sections": "\n".join(secs), "info_icon": icon("info"),
                                            "disclaimer": e(data["disclaimer"]), "wa_main": site["phones"][0]["wa"]})
    return page(site, data, root="", title="Products | REVAM EXIM", current="products", path="products.html",
                description="REVAM EXIM products: Agricultural Seeds & Spices, Natural & Vegetable Oils and Natural Dietary Fibre. 9 products with indicative specifications.",
                content=content)


def build_product(site, data, p, cats):
    cat = cats[p["category"]]
    facts = key_facts(p)
    others = [q for q in data["products"] if q["category"] == p["category"] and q["slug"] != p["slug"]]
    if others:
        cards = "".join(
            f'<li><a class="rcard" href="{q["slug"]}.html"><div class="rimg">'
            f'<img src="../img/products/{q["slug"]}-480.webp" width="480" height="270" alt="{e(q["name"])}" loading="lazy" decoding="async">'
            f'</div><span>{e(q["name"])}</span></a></li>' for q in others)
        related = (f'<nav class="related" aria-labelledby="rel-title"><h2 id="rel-title">More in {e(cat["name"])}</h2>'
                   f'<ul class="rgrid">{cards}</ul></nav>')
    else:
        related = ('<nav class="related" aria-labelledby="rel-title" style="text-align:center"><h2 id="rel-title">Explore the range</h2>'
                   '<a class="pill pill-dark" href="../products.html">See all products</a></nav>')
    sections = product_sections(p)
    jump = "".join(f'<li><a href="#{sid}">{e(label)}</a></li>' for sid, label, _ in sections)
    wa_text = quote(f"Hello REVAM EXIM, I would like a quote for {p['name']}.")
    content = render(tpl("product.html"), {
        "slug": p["slug"], "name": e(p["name"]), "category_slug": cat["slug"], "category_name": e(cat["name"]),
        "category_icon": icon(site["category_copy"][cat["slug"]]["icon"]),
        "srcset": srcset("../", p["slug"]), "sub": e(card_fact(p)), "wa_main": site["phones"][0]["wa"],
        "wa_text": wa_text, "fact_count": len(facts), "key_facts": "\n".join(facts), "jump": jump,
        "sections": "\n\n".join(h for _, _, h in sections), "disclaimer": e(data["disclaimer"]),
        "info_icon": icon("info"), "waves": WAVES, "related": related,
    })
    facts_txt = "; ".join(f"{f['label']}: {f['value']}" for f in
                          (field(p, *labels) for _, labels in KEY_FACTS) if f)
    desc = f"{p['name']} from REVAM EXIM ({cat['name']}). {facts_txt}. Indicative specification, grades, packaging and loading."
    return page(site, data, root="../", title=f"{p['name']} | REVAM EXIM", current="products",
                path=f"products/{p['slug']}.html", description=desc, content=content,
                extra_jsonld=product_jsonld(site, p, cat), body_class="has-mbar")


def build_contact(site, data):
    phones = "\n".join(
        f'<p><a href="tel:{ph["tel"]}">{e(ph["display"])}</a> · <a href="https://wa.me/{ph["wa"]}">WhatsApp</a></p>'
        for ph in site["phones"])
    content = render(tpl("contact.html"), {
        "email": site["email"], "contact_phones": phones, "wa_main": site["phones"][0]["wa"],
        "registered_address": address_html(site["addresses"]["registered"]),
        "corporate_address": address_html(site["addresses"]["corporate"]),
        "enquiry": enquiry(site, data, "Send an enquiry."),
    })
    return page(site, data, root="", title="Contact | REVAM EXIM", current="contact", path="contact.html",
                description="Contact REVAM EXIM by email at revamexim2026@gmail.com or on WhatsApp at +91 8460602111 and +91 8460603111. Registered and corporate addresses in Ahmedabad, Gujarat.",
                content=content)


def build_404(site, data):
    return page(site, data, root="", title="Page not found | REVAM EXIM", path="404.html",
                description="This page could not be found on the REVAM EXIM website.", content=tpl("404.html"))


def minify_css(css):
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = re.sub(r"\s+", " ", css)
    css = re.sub(r"\s*([{};,>])\s*", r"\1", css)
    return css.replace(";}", "}").strip() + "\n"


def write(rel, text):
    path = OUT_DIR / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    # tidy: drop blank lines the templates leave behind
    text = re.sub(r"\n\s*\n+", "\n", text)
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def main():
    data, site = load_json(DATA_FILE), load_json(SITE_FILE)
    if "disclaimer" not in data or not all("docx" in p for p in data["products"]):
        sys.exit("products.json has no extracted specifications: run scripts/extract_specs.py first")
    if not (OUT_DIR / "img" / "products").is_dir():
        sys.exit("images missing: run scripts/process_images.py first")

    # Remove previous HTML/CSS/JS output (images are kept; make.py rebuilds everything from scratch).
    for sub in ("products", "css", "js"):
        shutil.rmtree(OUT_DIR / sub, ignore_errors=True)
    for f in OUT_DIR.glob("*.html"):
        f.unlink()

    by_slug = {p["slug"]: p for p in data["products"]}
    cats = {c["slug"]: c for c in data["categories"]}

    write("index.html", build_home(site, data))
    write("about.html", build_about(site, data))
    write("products.html", build_products(site, data))
    write("contact.html", build_contact(site, data))
    write("404.html", build_404(site, data))
    for p in data["products"]:
        write(f"products/{p['slug']}.html", build_product(site, data, p, cats))

    (OUT_DIR / "css").mkdir(exist_ok=True)
    (OUT_DIR / "js").mkdir(exist_ok=True)
    (OUT_DIR / "css" / "site.css").write_text(minify_css((SRC_DIR / "css" / "site.css").read_text(encoding="utf-8")), encoding="utf-8")
    shutil.copyfile(SRC_DIR / "js" / "site.js", OUT_DIR / "js" / "site.js")
    (OUT_DIR / "robots.txt").write_text("User-agent: *\nAllow: /\n", encoding="utf-8")
    print(f"Built {5 + len(data['products'])} pages into {OUT_DIR}")


if __name__ == "__main__":
    main()
