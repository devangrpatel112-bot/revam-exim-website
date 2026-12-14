# Round 2: homepage about the company, and nicer product pages

You are Claude Code, still working in `C:\website 2`. The website is already built in `final website\`. The owner reviewed it and wants the changes below. Do all of them in one go, without stopping for questions. When something is unclear, take the most reasonable reading and mention it in your final report.

## Ground rules

- Edit the **source** in `final website\website code\` (templates in `src\templates\`, `src\css\site.css`, `src\js\site.js`, `build.py`, `data\site.json`). Then rebuild with `python make.py` so `final website\result website\` is regenerated. Never hand-edit `result website`.
- Do not touch `basic information\` or `products photo\`.
- Keep the same design language as the approved reference: white, red `#C20000`, golden orange `#F5A800`, charcoal `#1D1D1F`, light grey `#F5F5F7`, cream `#FFF6E0`, system font stack, 18px rounded tiles, pill buttons.
- Keep all effects **CSS-only and light** (the owner's visitors may be on slow networks). Respect `prefers-reduced-motion`. Keep mobile working at 360, 390, 412, 768 and 1440 px, with no horizontal scrolling.
- Keep the logo rules: only two logos on the site (hero logo on the home page, cropped logo in the top bar), never `logo 2 0.5x.jpeg`.
- Do not invent facts. Use only wording and facts from `company profile.docx` and the products Word file (already in `data\site.json` and `data\products.json`). No certifications, statistics, years, customers or countries.
- Product specifications and the photo-to-product mapping must not change.
- Several tests check the old homepage (photo row, ticker, tiles). Update those checks to match the new requirements below, and keep every test passing. Do not weaken the checks for product pages.

---

## Part A: the homepage is now only about the company

The owner wants the home page to say who REVAM EXIM is and what it stands for. **No individual products on the home page for now.**

### A1. Remove the three product photos under the ship
Delete the row of three photos (Coriander Seeds, Mustard Oil, Psyllium Husk), the "Swipe to see more" hint, the hidden "A look at our products" heading, and the code and CSS that produced them. The home page must no longer request any product image. Only the logo images should load.

### A2. Replace the moving black ticker with one floating line
Remove the black strip that scrolls product names from right to left, including its CSS, markup and the code that builds it.

In its place, put one slim black full-width strip that carries the brand line **BORDERLESS BOND**:
- centred, uppercase, wide letter-spacing, white text, with a thin golden-orange line on each side
- it **floats**: a gentle slow up-and-down movement (about 5px, 5 to 6 seconds, ease-in-out), plus a soft golden shimmer passing across the letters now and then
- no sideways scrolling, no product names
- plain text (not hidden from screen readers), and perfectly still under reduced motion
- the strip is about 64px tall on desktop and 52px on phones

### A3. Three category squares: all three categories, text only
The section after the strip currently shows only two or three uneven tiles with product photos and product-name chips. Replace it with **three equal squares side by side**, one per category, so none is missing:

1. **Agricultural Seeds & Spices** (light grey tile)
2. **Natural & Vegetable Oils** (black tile, white text, gold accents)
3. **Natural Dietary Fibre** (cream tile)

Layout: three columns from 900px wide, one column on phones. Same height in each row, 12px gaps, 18px corners.

**No product photos and no product names in these tiles.** Remove the product-name chips and the product photos. Instead each tile gets a simple line icon drawn as inline SVG (a seed or leaf, an oil drop, an ear of grain or fibre strands), gold or red, which moves softly on hover. Each tile contains:

| Tile | Eyebrow | Headline | Lines under it |
|---|---|---|---|
| Seeds & Spices | Agricultural Seeds & Spices | Flavour that travels. | Whole dried seeds of Indian origin, each with its own indicative specification and grades. Packed in the bag sizes you need, or customised. |
| Oils | Natural & Vegetable Oils | Oils with origin. | Natural and vegetable oils, each with its own technical specification. Supplied for culinary, personal-care and industrial buyers. |
| Fibre | Natural Dietary Fibre | Fibre, simply. | Natural dietary fibre in four grades: 85%, 95%, 98% and 99%. Supplied in bags and drums, loaded by the container. |

Each tile ends with a pill button "Explore the range" linking to `products.html#<category-slug>` and a text link "Enquire ›" linking to `contact.html`. Above the three tiles add a small heading block: eyebrow "What we trade", heading "Three categories from India." Tiles rise and scale in on scroll, and on hover get the gold outline ring and soft shadow used elsewhere on the site.

### A4. Make the page richer, using company facts only
Keep these sections exactly as they are and in this order: the hero (large logo, "Borderless Bond.", company description, "Send enquiry" and "See the range ›", dot grid), the sea band with the sailing ship, the new floating line, then the sections below. Keep the black "What we believe in: Borderless Bond." tile, "Our Vision" and "Our Mission", "Our Business Approach", "Why REVAM EXIM", "How buying works" and the enquiry form unchanged.

Add these company-only sections (all wording from the profile; no new claims):

1. **Statement band** right after the floating line: large centred text "Connecting India's agricultural resources with international markets." and, in grey below it, "REVAM EXIM is an India-based international trading and export venture, operating from Gujarat."
2. **At a glance**: four small cards with a line icon each: *India-based* (an international trading and export venture), *Gujarat* (where we operate from), *Founded by two entrepreneurs* (united by a shared vision), *Global buyers* (importers, distributors, wholesalers, manufacturers and industrial buyers). Cards lift on hover and rise in on scroll.
3. **The founders**: two cards, **Devang Patel** and **Ashish Sharma**, each with a round initials badge (DP, AS) in red and gold, the label "Founder", and one line taken from the profile (for example "United by a shared vision of building a trusted name in international trade."). No photos of people, no invented biographies.

Place them in this order: hero, sea band, floating line, statement band, About us summary (existing), At a glance, Founders, three category squares, belief tile, vision and mission, approach, why us, how buying works, enquiry.

### A5. Check the home page is product-free
Add a test: `index.html` must contain none of the nine product names (Coriander Seeds, Cumin Seeds, Fennel Seeds, Fenugreek Seeds, Castor Oil, Mahua Oil, Mustard Oil, Peanut Oil, Psyllium Husk) and must load no file from `img/products/`. Category names and the generic line "agricultural commodities, spices, seeds and natural oils" are fine.

---

## Part B: product pages should look more attractive

The nine product pages currently look plain (a photo, a facts strip, a long table). Keep every specification value and the photo mapping exactly as they are, and restyle and add effects, all CSS-only, in the same Apple-like style:

1. **Product hero**: a soft cream panel behind the photo and title, with a golden offset frame behind the photo. The photo has a slow gentle zoom on load (about 4% over 8 seconds), floats up and down a few pixels very slowly, and zooms 3% on hover. Heading and buttons fade up in sequence on load. Add a small gold category chip above the title.
2. **Key facts** (origin, botanical name, form, colour): turn them into rounded cards, each with a small line icon, that rise in one after another and lift with a soft shadow on hover.
3. **Sticky quick-jump bar** below the hero with the page's sections as chips (Specification, Grades, Packaging and loading, Documentation if present), so a long page is easy to move around. It stays under the top bar when scrolling, scrolls sideways on phones, and highlights the section in view if you can do it with CSS only; otherwise a plain jump bar is fine.
4. **Section headings** get a short gold underline that draws itself in as the heading scrolls into view.
5. **Specification table**: keep a real table, but add soft zebra rows, a gold left marker and a gentle highlight on the row under the pointer, rounded outer corners, and sticky column labels. On phones it scrolls inside its own box or stacks as label/value pairs, with no page-wide horizontal scrolling.
6. **Grades**: show grades as cards in a row (Premium, Regular and so on for each product), each with a gold top border and a bigger grade name. For Psyllium Husk, the four grades (85%, 95%, 98%, 99%) become four cards that carry their own swell volume and light extraneous matter values. Cards lift on hover.
7. **Packaging, loading and shelf life**: icon cards (a bag or box, a container, a clock), which rise in on scroll.
8. **Mustard Oil**: keep its Typical Quality Parameters table and its Applications, Packaging and Documentation lists; present Applications and Documentation as tidy icon lists or chips.
9. **A decorative wave divider** (reuse the animated wave from the home page, small and slow) just above the black enquiry band, linking the pages to the ship theme.
10. **Enquiry band**: keep it, but add a soft gold pulse on its main button and a subtle gold shimmer along its top edge.
11. **Related products**: replace the plain grey pills with small photo cards (480 px WebP, lazy-loaded) showing the other products in the same category, each with its own photo and name, which lift and zoom the photo on hover. The mapping must still be exact.
12. **On phones only**: a slim sticky bottom bar with "Enquire" (red) and "WhatsApp" buttons so visitors can always reach you; add enough bottom padding so it never covers the footer text or the last buttons.
13. Keep the disclaimer ("Please note") on every product page, word for word, restyled with a soft cream box and a small info icon.

The Products overview page (`products.html`) should get the same polish in a lighter form: category sections with tile headers, product cards that lift and zoom their photo on hover, and scroll-in effects. Keep its disclaimer.

---

## Part C: tests, rebuild, report

1. Update `tests\verify_products.py`, `tests\verify_content.py` and `tests\browser_check.py` for the new home page (no product photos, no ticker, floating strip present, three category tiles, founders present) and the new product page structure. All checks must pass; every spec value must still appear on the right product page; no product page may show another product's photo or data.
2. Rebuild with `python make.py`.
3. Take screenshots at 360, 390, 768 and 1440 px of: home, products, and three product pages (one seed, one oil, Psyllium Husk). **Look at them yourself** and fix clipping, overlap, tiny text, horizontal scroll, or anything that looks broken.
4. Confirm the reduced-motion version still shows all content, and that the home page page-weight went down.
5. Update `README.md` in `website code`.

### Final report (short)
Tell me what changed on the home page and on the product pages, the page sizes before and after, and anything you were unsure about or that I should confirm. Do not repeat the whole task back.
