# Build the final REVAM EXIM website

You are Claude Code, working in the folder `C:\website 2` (Windows). Build the complete, finished website for **REVAM EXIM** ("Borderless Bond") from the material in this folder. Work through the whole job without stopping for questions. When something is unclear, take the most reasonable reading, note it in the final report, and carry on.

The design must match `reference-homepage.html`, a homepage we already designed and approved. The owner loves it. Open that file first.

---

## 1. Folders

Existing, in `C:\website 2`:

```
basic information\
    company profile.docx                              (all company content)
    products catagory and products specifactions.docx (all product content)
    logo .jpeg                                         (USE THIS LOGO)
    logo 2 0.5x.jpeg                                   (zoomed-out version: DO NOT USE; it may already be deleted)
products photo\
    Agricultural Seeds & Spices\   coriander seed.webp, cumin seed.webp, fennel seed.webp, fenugreek seeds.webp
    Natural & Vegetable Oils\      castor oil.webp, mahua oil.webp, mustard oil.webp, peanut oil.webp
    Natural Dietary Fibre\         psyllium husk.webp
final website\                                         (empty now)
reference-homepage.html                                (approved design reference)
```

Create exactly two folders inside `final website\`:

```
final website\
    website code\     ALL source: product data (JSON), page templates, build script, CSS, JS,
                      image-processing script, tests, README. Everything needed to rebuild.
    result website\   ONLY the finished, upload-ready static site that the build produces:
                      HTML, CSS, JS, optimised images. Nothing else.
```

Rules:
- Never edit, move or delete anything in `basic information` or `products photo`. Read from them and write copies.
- The site in `result website\` must open correctly by double-clicking `index.html` and must also work when uploaded to any normal web host. Use relative links only.
- Use plain static HTML, CSS and a very small amount of vanilla JavaScript. No frameworks, no CDNs, no Google Fonts, no external requests of any kind. Build with a script (Python or Node, whichever is installed) so every product page is generated from one data file.

---

## 2. Company facts (confirmed, use exactly)

Still read both Word files in full with `python-docx` (or similar) before writing anything. The facts below are the confirmed parts. Do not paraphrase numbers or names.

**Company:** REVAM EXIM. **Tagline / brand philosophy:** Borderless Bond.
**Description:** an India-based international trading and export venture specialising in agricultural commodities, spices, seeds and natural oils. Operating from Gujarat, India.
**Founders:** Devang Patel and Ashish Sharma, two young entrepreneurs united by a shared vision of building a trusted name in international trade.

**Contact**
- Email: revamexim2026@gmail.com
- WhatsApp or call: +91 8460602111 and +91 8460603111
- Registered address: B-306, Radharaman Complex, Opp Ranjan School NH-8, T B Nagar, Ahmedabad City, Ahmedabad, Gujarat - 382350 (the Word file has a typo, "3823506"; the owner confirmed the correct PIN is **382350**, so use 382350 everywhere)
- Corporate address: A-610, World Trade Tower, Skoda Showroom, Village Makarba, Taluka, Ahmedabad City, Pin 380051, Suit No. 7P
- Show BOTH addresses, clearly labelled "Registered address" and "Corporate address", on the Contact page and in the footer of every page.
- WhatsApp links: `https://wa.me/918460602111` and `https://wa.me/918460603111`. Phone links: `tel:+918460602111` and `tel:+918460603111`.

**Sections to build from `company profile.docx`** (use the document's own wording, lightly tidied for the web, never inventing facts):
About Us ("Built on Vision. Driven by Trust."), Our Business Approach (the six points: Product Quality, Responsible Sourcing, Competitive Procurement, Customer Satisfaction, Professional Relationships, Market Development, each with its sentence), Our Vision, Our Mission, Why REVAM EXIM (the six bullets), Our Brand Philosophy ("Borderless Bond" with its two paragraphs), Contact, Addresses.

**Do not invent anything.** No certifications, awards, years in business, customer names, countries served, statistics, testimonials or delivery promises unless they appear in the two Word files. The only counts you may state are "3 categories" and "9 products".

---

## 3. Products and the photo-to-product mapping (must match exactly)

The owner's biggest concern: **each photo must sit with its own product's information, never mixed up.** I checked all nine photos; each shows what its file name says. Use exactly this mapping, defined once in `products.json` and used everywhere (cards, detail pages, tiles, alt text):

| Category | Product name on the site | slug | Photo file | Spec section in the docx |
|---|---|---|---|---|
| Agricultural Seeds & Spices | Coriander Seeds | coriander-seeds | Agricultural Seeds & Spices\coriander seed.webp | "Coriander Seeds" |
| Agricultural Seeds & Spices | Cumin Seeds | cumin-seeds | Agricultural Seeds & Spices\cumin seed.webp | "Cumin Seeds" |
| Agricultural Seeds & Spices | Fennel Seeds | fennel-seeds | Agricultural Seeds & Spices\fennel seed.webp | "Fennel Seeds" |
| Agricultural Seeds & Spices | Fenugreek Seeds | fenugreek-seeds | Agricultural Seeds & Spices\fenugreek seeds.webp | "Fenugreek Seeds" |
| Natural & Vegetable Oils | Castor Oil | castor-oil | Natural & Vegetable Oils\castor oil.webp | "Castor Oil" |
| Natural & Vegetable Oils | Mahua Oil | mahua-oil | Natural & Vegetable Oils\mahua oil.webp | "Mahua Oil" |
| Natural & Vegetable Oils | Mustard Oil | mustard-oil | Natural & Vegetable Oils\mustard oil.webp | "Mustard Oil" |
| Natural & Vegetable Oils | Peanut Oil | peanut-oil | Natural & Vegetable Oils\peanut oil.webp | "Peanut Oil" |
| Natural Dietary Fibre | Psyllium Husk (Isabgol) | psyllium-husk | Natural Dietary Fibre\psyllium husk.webp | "Psyllium Husk (Isabgol)" |

Category names on the site: **Agricultural Seeds & Spices**, **Natural & Vegetable Oils**, **Natural Dietary Fibre**.

Write a test script `verify_products.py` (in `website code`) that fails the build if: any product has no photo; two products share a photo; a photo's source file name does not correspond to its slug; any `<img>` alt text differs from the product name; or any product page lacks the spec fields extracted from its docx section. Run it and show the result.

### How to get the specifications
Extract every spec line for each product from `products catagory and products specifactions.docx` **programmatically** into `products.json`, then proofread each value against the document. Keep numbers, units and wording exactly as written. A second script `verify_content.py` must re-open the docx and assert that every extracted value appears on the right product's generated page.

Each product detail page shows: photo, name, category, a "key facts" strip (origin, botanical name, form, colour or appearance), then the full specification as a clean table, then grades, packaging, loading, shelf life where the document gives them, then an "Enquire about this product" button.

### Rules hidden in the docx (these are notes to you, NOT website copy; never publish the note text itself)
- The customer-facing name is **Coriander Seeds** (ignore the "Corriadner" spelling).
- **Castor Oil:** do not call it edible and make no food claims. List it as a natural oil with its technical specification, packaging reference and grade (First Special Grade, 99% minimum purity).
- **Mahua Oil:** include the listed physical data and the suggested buyer sectors (cosmetic, skincare, haircare, personal-care, soap and botanical-formulation buyers).
- **Peanut Oil:** also called groundnut oil. Show the one specification given. Do not merge variants: add a short line that cold-pressed, hot-pressed and organic supplies are quoted on separate specifications on request.
- **Mustard Oil:** Kachi Ghani / Cold-Pressed. Show the Typical Quality Parameters table as a real table, plus Applications, Packaging and "Documentation available on request" (Certificate of Analysis, product specification sheet, packing list, country-of-origin documentation, lot-specific food-safety and residue reports where required).
- **Psyllium Husk:** show only the four grades 85%, 95%, 98% and 99% (swell volume and light extraneous matter per grade as a grade table). Do not show any "80-99%" figure.
- Keep each product's packaging and loading lines (20 ft / 40 ft) as given.

### Mandatory disclaimer
Show this exact text on every product page, on the Products page, and (shortened to its first sentence) in the footer:

> All product specifications shown on this website are indicative and are not 100% fixed. They may change with time, market availability, and international trade rules, regulations and government policies. Final specifications are confirmed against the approved sample, purchase order and lot-specific Certificate of Analysis.

---

## 4. Pages

```
index.html            Home
about.html            About, founders, vision, mission, approach, why us, philosophy
products.html         All 3 categories and 9 product cards (photo + name + 1 key fact)
products\<slug>.html  9 product pages
contact.html          Enquiry form, phones, email, both addresses
404.html
```

**Home page order** (match the reference):
1. Sticky frosted top bar with the cropped logo, links (Products, About, Contact) and a red "Enquire" pill; scroll progress bar under it.
2. Hero: large logo (not animated), huge headline "Borderless Bond.", one grey sentence from the company description, red "Send enquiry" pill and "See the range ›" link. Soft dot-grid behind.
3. Sea band: moving waves with the sailing container ship (copy it from the reference).
4. Row of three real photos (Coriander Seeds, Mustard Oil, Psyllium Husk), each captioned with its own product name. Desktop: 3 columns. Mobile: swipeable row with scroll-snap.
5. Dark ticker strip scrolling the 9 product names.
6. Three category tiles (light grey, black, cream) like the reference. Each shows its real photo of one product captioned with that same product, the list of its products as links, and "Enquire" and "Get a quote ›".
7. Black "What we believe in: Borderless Bond." tile with the Brand Philosophy text. (No logo in this tile.)
8. About summary naming the founders, linking to About.
9. Vision and Mission, side by side (stack on mobile).
10. Our Business Approach: six cards.
11. Why REVAM EXIM: six items.
12. "How buying works", using only what the documents support: send an enquiry, confirm sample and specification, purchase order, lot-specific Certificate of Analysis and documents on request.
13. "Request a quote" with the form and contact details.
14. Footer: logo is NOT repeated; use text "REVAM EXIM · Borderless Bond", both addresses, phones, email, short disclaimer.

---

## 5. Design: copy the reference

Open `reference-homepage.html` in the browser and read its source. Reproduce its look and effects. Key points:

- **Palette:** white `#FFFFFF`; red `#C20000` (main buttons, key words); golden orange `#F5A800` (secondary buttons, highlights, and text on dark); charcoal `#1D1D1F`; light grey `#F5F5F7`; cream `#FFF6E0`; grey text `#6E6E73` (on white) and `#A1A1A6` / `#D2D2D7` on dark. Darker gold `#B87800` or `#8A6200` for gold text on white so it stays readable.
- **Type:** system font stack only: `-apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", "Helvetica Neue", Arial, sans-serif`. Headlines weight 700 with negative letter-spacing (-0.03em), fluid sizes with `clamp()`. This keeps the site fast on slow networks.
- **Layout:** edge-to-edge tiles with 18px rounded corners, 12px gaps, generous white space, one main action per section, pill buttons (980px radius), ‹ › link arrows.
- **Effects, all CSS-only and light** (no 3D, no video, no libraries):
  - hero text fades up on load, staggered
  - tiles rise and scale in on scroll using `animation-timeline: view()` inside `@supports` (content must be fully visible where unsupported)
  - thin red scroll-progress bar under the nav using `animation-timeline: scroll(root)` inside `@supports`
  - animated waves plus the sailing container ship with gentle rocking (take the SVG and keyframes from the reference; prefer `transform` animation over `left` if you can do it cleanly)
  - dark product ticker (pauses on hover)
  - gold "Bond." shine sweep on the black tile heading
  - tile hover: gold outline ring and soft shadow, photo zooms 3%
  - buttons lift and brighten on hover; link letter-spacing nudge; soft pulse on the WhatsApp button
  - frosted blur nav (`backdrop-filter`) with a solid fallback
- **Do NOT include** floating product-name chips, a moving or floating hero logo, a moving dashed route line or ball. The owner removed those.
- Honour `prefers-reduced-motion: reduce` by turning every animation and transition off (ship parked in the middle of the water, ticker still).

---

## 6. Logo rules (important)

- Use only `basic information\logo .jpeg` (768 x 398). **Never use `logo 2 0.5x.jpeg`.**
- **Maximum two logos on the whole site**, each clearly visible:
  1. **Hero (home page only):** the full logo, about 400px wide on desktop (`min(400px, 78vw)`), not animated.
  2. **Top bar (every page):** the logo with its bottom "BORDERLESS BOND" line removed. Make a cropped copy with Pillow: keep the top ~85.5% of the image height and crop off the bottom tagline strip. Look at the result yourself to confirm the letters of EXIM are intact and no tagline remains. About 54px tall in the bar, 44px on small phones.
- Do not recolour, stretch or redraw the logo. Resize copies only (for example 384w and 768w, never upscaled), saved as optimised files in `result website`. Keep alt text "REVAM EXIM, Borderless Bond" (hero) and "REVAM EXIM" (top bar).
- Product pages and other pages show only the top-bar logo.
- Create a simple favicon from the logo's mark (or a clean red "R" on white if the mark is not legible small).

---

## 7. Mobile and image resolution (required)

The site must work well on phones: 360 x 800, 390 x 844, 412 x 915, tablets 768 x 1024, laptops 1440 x 900.

- Mobile-first CSS, `<meta name="viewport" content="width=device-width, initial-scale=1">`, no horizontal scrolling at any width.
- Top bar on small screens: logo plus a menu button (accessible, keyboard operable, closes on link tap) that opens the links and the Enquire pill.
- Tap targets at least 44px. Body text at least 16px. Tiles, grids and tables become single column; wide spec tables scroll inside their own box rather than the page.
- Hero logo, headline and buttons stay balanced and readable on 360px. Make the sea band shorter (about 110px) and the ship smaller on phones.
- **Images:** the product photos are 1280 x 720 `.webp`. Generate responsive copies at 480, 800 and 1280 px wide (never upscale, WebP quality about 78) into `result website\img\products\`. Use `<img srcset sizes width height>` with real `width` and `height` attributes to avoid layout shift. Hero and above-the-fold images load eagerly (`fetchpriority="high"` for the largest); everything else uses `loading="lazy" decoding="async"`. Choose `sizes` per layout so phones download the 480 or 800 version, not the 1280 one.
- Target: home page under about 600 KB total on first load, no render-blocking requests besides one small CSS file. Inline critical CSS if it helps.

---

## 8. Enquiry form (no server)

There is no backend yet. Build the form on `contact.html` and at the bottom of the home page with fields: name, company, email, destination country, product (dropdown of the 9 products), quantity needed, message. A small piece of vanilla JavaScript builds the message text and offers two buttons: **Send by email** (opens `mailto:revamexim2026@gmail.com` with subject and body filled in) and **Send on WhatsApp** (opens `wa.me/918460602111?text=...`). Validate required fields with clear inline messages. Product pages' "Enquire" buttons open the contact page with that product pre-selected (`contact.html?product=castor-oil`). Say clearly in the README that a server or form service is needed later for direct form submission. Never show a "sent" confirmation for something that was not actually sent.

---

## 9. Quality, SEO and accessibility

- One `<h1>` per page, correct heading order, landmarks (`header`, `nav`, `main`, `footer`), skip link, visible keyboard focus (gold outline), colour contrast at least 4.5:1 for text, `lang="en"`.
- Unique `<title>` and meta description per page (use the real company wording). Open Graph tags with the hero logo. `robots.txt` allowing all. Skip `sitemap.xml` until the domain is known, but mention it in the README.
- Add `Organization` JSON-LD on the home page using only facts above (name, email, telephones, both addresses). Add `Product` JSON-LD only with facts from the specs; no prices, ratings or availability.
- Page text uses the owner's spelling "Dietary Fibre". Use plain, short sentences.

---

## 10. Testing you must do before reporting

1. Run the build, `verify_products.py` and `verify_content.py`; fix every failure.
2. Open the site with Playwright (or similar) and take screenshots at 360, 390, 768 and 1440 px for: home, about, products, one seed page, one oil page, the psyllium page, contact. Look at each screenshot yourself and fix layout problems (clipping, overlap, tiny text, horizontal scroll).
3. Check every internal link and image path resolves; check no external requests are made; check each product page shows its own photo and its own spec values (spot-check all nine by eye).
4. Check the reduced-motion version and that content is fully visible without animations.
5. Report each page's transfer size and the largest images.

---

## 11. Final report (keep it short)

Tell me: where the finished site is (`final website\result website\index.html`), how to preview it (for example `python -m http.server` inside `result website`), what is in `website code`, the page sizes, and a short "Please confirm" list that includes at least:
- that no certifications, awards or statistics are shown because none were provided
- that the enquiry form uses email and WhatsApp until a server is added
- the domain name, for the sitemap and Open Graph URLs
