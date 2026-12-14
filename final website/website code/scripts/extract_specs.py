"""Extract every product specification from the specifications Word file into data/products.json.

The photo/slug/category mapping in products.json is written by hand and never changed here.
This script only (re)writes each product's "docx" block and the top-level "disclaimer".

How the document is read:
  * "1. Agricultural Seeds & Spices" style lines are category headings.
  * A line equal to a product's "docx_section" starts that product.
  * "- Label: value" lines are specification fields; "  - text" lines are sub-items of the field above.
  * Unprefixed "Label: value" lines (Mustard Oil header block) are also fields.
  * Bold short lines without a full stop are section headings (Mustard Oil: Applications, Packaging, ...).
    Numbered paragraphs after them are list items; the first plain paragraph is the section text.
  * The table that follows a heading belongs to that heading.
  * Any other plain sentence inside a product is an internal note to the website builder.
    It is stored under "internal_notes" so the tests can prove it is NEVER published.

Run:  python scripts/extract_specs.py
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import docx  # python-docx
from docx.oxml.ns import qn

from common import SPECS_DOCX, DATA_FILE, load_json, save_json, norm

FIELD_RE = re.compile(r"^([A-Za-z][^:]{0,60}?):\s*(.*)$")


def iter_blocks(document):
    """Yield ('p', text, is_numbered, is_bold) and ('tbl', rows) in body order."""
    for el in document.element.body:
        tag = el.tag.split("}")[1]
        if tag == "p":
            text = "".join((t.text or "") if t.tag == qn("w:t") else "\n"
                           for t in el.iter(qn("w:t"), qn("w:br")))
            numbered = el.find(".//" + qn("w:numPr")) is not None
            bold = any(r.find(qn("w:rPr") + "/" + qn("w:b")) is not None for r in el.iter(qn("w:r")))
            yield ("p", text, numbered, bold)
        elif tag == "tbl":
            rows = []
            for tr in el.iter(qn("w:tr")):
                cells = []
                for tc in tr.iter(qn("w:tc")):
                    cells.append(norm("".join(t.text or "" for t in tc.iter(qn("w:t")))))
                rows.append(cells)
            yield ("tbl", rows)


def extract(data):
    document = docx.Document(str(SPECS_DOCX))
    tidy = data.get("label_tidy", {})
    cat_by_heading = {c["docx_heading"]: c for c in data["categories"]}
    prod_by_section = {p["docx_section"]: p for p in data["products"]}

    out = {}
    disclaimer_parts = []
    state = {"category": None, "product": None, "section": None, "field": None, "mode": None}
    warnings = []

    def cur():
        return out[state["product"]] if state["product"] else None

    for block in iter_blocks(document):
        if block[0] == "tbl":
            rows = block[1]
            if not cur() or not state["section"]:
                warnings.append("table outside a product section")
                continue
            state["section"]["table"] = {"header": rows[0], "rows": rows[1:]}
            continue

        _, text, numbered, bold = block
        for raw in text.split("\n"):
            line = raw.rstrip()
            s = norm(line)
            if not s or s == "REVAM EXIM - Borderless Bond.":
                continue
            if s in cat_by_heading:
                state.update(category=s, product=None, section=None, field=None)
                continue
            if s in prod_by_section:
                state.update(product=s, section=None, field=None)
                out[s] = {"docx_category": state["category"], "fields": [], "sections": [],
                          "internal_notes": [], "covered_by_disclaimer": []}
                continue
            if s.startswith("Note for all the above products"):
                state["mode"] = "disclaimer"
                continue
            if state["mode"] == "disclaimer":
                disclaimer_parts.append(s)
                continue
            p = cur()
            if p is None:
                warnings.append("text outside any product: " + s[:60])
                continue

            if re.match(r"^\s{2,}-\s", line) or line.startswith("\t-"):
                if state["field"] is None:
                    warnings.append("sub-item without field: " + s)
                    continue
                state["field"].setdefault("items", []).append(norm(s[1:]))
                continue
            if s.startswith("- ") or (not state["section"] and FIELD_RE.match(s) and not s.endswith(".")):
                body = s[2:] if s.startswith("- ") else s
                m = FIELD_RE.match(body)
                if not m:
                    warnings.append("unparsed field: " + s)
                    continue
                label, value = m.group(1).strip(), m.group(2).strip()
                field = {"label": tidy.get(label, label), "source_label": label, "value": value}
                p["fields"].append(field)
                state["field"] = field
                continue
            if numbered and state["section"] is not None:
                state["section"].setdefault("items", []).append(s)
                continue
            if bold and len(s) < 60 and not s.endswith("."):
                sec = {"title": s}
                p["sections"].append(sec)
                state.update(section=sec, field=None)
                continue
            sec = state["section"]
            if sec is not None and "items" not in sec and "text" not in sec and "table" not in sec:
                sec["text"] = s
                continue
            # Anything else is an instruction to us, not website copy.
            if s.startswith("Specifications are indicative"):
                p["covered_by_disclaimer"].append(s)
            else:
                p["internal_notes"].append(s)
            state.update(section=None, field=None)

    for name in prod_by_section:
        if name not in out:
            raise SystemExit("ERROR: product section not found in docx: " + name)
    for prod in data["products"]:
        prod["docx"] = out[prod["docx_section"]]
    data["disclaimer"] = " ".join(disclaimer_parts)
    return data, warnings


def main():
    data = load_json(DATA_FILE)
    data, warnings = extract(data)
    save_json(DATA_FILE, data)
    for w in warnings:
        print("WARNING:", w)
    for p in data["products"]:
        d = p["docx"]
        print(f"{p['slug']:<16} fields={len(d['fields']):>2} sections={len(d['sections'])} "
              f"notes={len(d['internal_notes'])} category={d['docx_category']}")
    print("disclaimer:", data["disclaimer"][:70], "...")
    if warnings:
        sys.exit(1)


if __name__ == "__main__":
    main()
