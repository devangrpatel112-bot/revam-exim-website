# REVAM EXIM website: source code

This folder rebuilds the finished site in `../result website/`. Upload the contents of
`result website` to any normal web host. It also opens by double-clicking `index.html`.

## Rebuild

Needs Python 3 with `python-docx` and `Pillow`:

```
pip install python-docx pillow
python make.py              # images + pages + both verification scripts
python make.py --extract    # also re-read the specifications Word file first
```

`make.py` deletes and recreates `result website`, so that folder only ever holds the finished site.
It reads, but never changes, `../../basic information` and `../../products photo`.

Preview with a local server (closest to a real host):

```
cd "../result website"
python -m http.server 8000      # then open http://localhost:8000
```

## What is where

| Path | Purpose |
|---|---|
| `data/products.json` | **The single source for products.** The hand-written photo-to-product mapping (slug, name, category, photo file) plus each product's `docx` block (specifications extracted from the Word file) and the disclaimer. |
| `data/site.json` | Company content from `company profile.docx`: description, founders, contact details, both addresses, about, approach, vision, mission, why us, brand philosophy, buying steps, the home page's "At a glance" cards, the founder line, and the category copy and icon used on the home page squares and the Products page. Also `site_url` (empty until the domain is known). |
| `scripts/extract_specs.py` | Reads `products catagory and products specifactions.docx` into the `docx` blocks of `products.json`. Notes to the website builder inside the docx are stored as `internal_notes` and never published. |
| `scripts/process_images.py` | Makes the WebP photo copies (480, 800, 1280 px, quality 78, never upscaled), hero logo copies (384, 768), the cropped top-bar logo (top 85.5% of the logo, tagline removed), the Open Graph image and the favicon. |
| `build.py` | Fills the templates in `src/templates/` and writes every page. All product pages come from `products.json`. Holds the small inline SVG line icons (`ICONS`). Copies `src/css/site.css` (minified) and `src/js/site.js`. |
| `src/templates/` | `layout.html` (head, top bar, footer), `home.html`, `about.html`, `products.html`, `product.html`, `contact.html`, `404.html`, `partials/enquiry.html`. |
| `src/css/site.css` | The one stylesheet. Mobile first. All effects are CSS-only and switch off under "reduce motion". |
| `src/js/site.js` | About 5 KB: mobile menu, enquiry form, product pre-selection from `contact.html?product=<slug>`. |
| `tests/verify_products.py` | Fails if a product has no photo, two products share a photo, a photo file name does not match its slug, any product `<img>` alt text, caption or link names another product, or a product page lacks a spec field. Product photos may appear on a product page only as its own hero photo and as related-product cards for the *other* products of the same category, each named correctly. The home page may show no product photo. Also checks the logo rules. |
| `tests/verify_content.py` | Re-opens the Word files with its own parser and checks that every spec value is on the right product page (and identifiers are on no other product page), the disclaimer is word for word, contact facts and PIN 382350 are everywhere, builder notes and forbidden text never appear, links are relative and resolve, headings, landmarks, titles and JSON-LD are valid. Checks the home page is company-only (none of the nine product names, nothing from `img/products/`), has the floating "From India to the world" strip, three category squares, founders and the right section order, and that each product page's quick-jump bar points at real sections. |
| `tests/browser_check.py` | Opens the site in Chrome via Playwright (`pip install playwright`; uses the installed Chrome or Edge). Screenshots at 360/390/412/768/1440 px into `tests/screenshots/`, horizontal-scroll, image, tap-target, text-size, menu, form, reduced-motion (home and a product page), file://, page-weight, sticky jump bar and table labels, mobile bottom bar, floating strip and equal-height category squares checks. Also fails if the home page requests a product image. |

## Changing content

* **Specifications:** edit the Word file, run `python make.py --extract`, then proofread the change in `data/products.json`.
* **A product photo:** replace the file in `products photo` with the same name, or change `photo_source` in `products.json`. Run `python make.py`. The tests will stop the build if a photo no longer matches its product.
* **Company text:** edit `data/site.json`.

## Enquiry form: no server yet

There is no backend. The form checks the required fields, then **Send by email** opens the visitor's
email app (`mailto:revamexim2026@gmail.com` with subject and message filled in) and **Send on WhatsApp**
opens `wa.me/918460602111` with the message typed in. Nothing is sent until the visitor presses send in
that app, and the page says so. It never shows a "sent" confirmation.

To accept enquiries directly on the website later, add a server endpoint or a form service and point
the form's `action` at it (in `src/templates/partials/enquiry.html` and `src/js/site.js`).

## When the domain is known

1. Put it in `data/site.json`, for example `"site_url": "https://www.example.com"`.
2. Run `python make.py`. Pages then get `canonical` and `og:url` tags, and the Open Graph image and JSON-LD
   image and logo URLs become absolute (social networks need absolute image URLs).
3. Add a `sitemap.xml` (not created yet because it needs the full URLs) and reference it in `robots.txt`.
4. Ask the host to serve `404.html` for missing pages.

## Home page and product pages (round 2)

* **Home page is about the company only.** No product names and no product photos. The tests enforce this.
  For the same reason, the home page enquiry form asks for a *product category*; the Contact page form still lists the nine products.
* **Product pages:** cream hero with gold frame, key-fact cards, a sticky quick-jump bar, spec tables with sticky
  column labels, grade cards, packaging/loading/shelf-life cards, wave divider, enquiry band, related-product photo
  cards and, on phones, a bottom Enquire / WhatsApp bar. All effects are CSS-only.
* The jump bar highlights the section in view with CSS only (`scroll-target-group`, Chrome/Edge 140+). Other
  browsers show a plain jump bar that still works.

## Notes on decisions

* Images: phones are given a `sizes` value of at most 266 px so that even 3x screens download the 800 px
  copy, never the 1280 px one.
* Logo: only `basic information/logo .jpeg` is used, as resized copies. The unused zoomed-out file is never read.
  Two logos on the whole site: the full logo in the home page hero, and the cropped logo in the top bar.
* Spec labels were tidied for the web where the docx label was a note ("Molecular weight shown in the
  reference" shows as "Molecular weight"; see `label_tidy` in `products.json`). Values are unchanged.
* Peanut Oil's "Variants shown" line is replaced by: "Cold-pressed, hot-pressed and organic supplies are
  quoted on separate specifications on request." Castor Oil is never called edible.
