"""Open the built site in a real browser (Playwright + installed Chrome/Edge) and check it.

  * screenshots of key pages at 360, 390, 412, 768 and 1440 px  -> tests/screenshots/
  * no horizontal scrolling, every image loads, no failed requests, no external requests
  * tap targets >= 44 px and body text >= 16 px (reported)
  * mobile menu opens, closes on link tap and on Escape
  * enquiry form: product pre-selected from ?product=, inline errors, message built, no fake "sent"
  * reduced motion: nothing animates, ship parked mid-water, all content visible
  * file:// opening works (double-click on index.html)
  * transfer size of every page on first load

Needs:  pip install playwright   (uses the installed Chrome, or Edge; no browser download)
Run:    python tests/browser_check.py
"""
import functools
import http.server
import json
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import OUT_DIR  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

SHOTS = Path(__file__).resolve().parent / "screenshots"
VIEWPORTS = [(360, 800), (390, 844), (412, 915), (768, 1024), (1440, 900)]
PAGES = ["index.html", "about.html", "products.html", "products/cumin-seeds.html", "products/mustard-oil.html",
         "products/castor-oil.html", "products/psyllium-husk.html", "contact.html"]
ALL_PAGES = sorted(p.relative_to(OUT_DIR).as_posix() for p in OUT_DIR.rglob("*.html"))

problems, notes = [], []


def serve():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    handler = functools.partial(Quiet, directory=str(OUT_DIR))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/"


SCROLL_ALL = """async () => {
  for (let y = 0; y < document.body.scrollHeight; y += 400) { window.scrollTo(0, y); await new Promise(r => setTimeout(r, 40)); }
  window.scrollTo(0, 0);
  await Promise.all([...document.images].map(i => i.complete ? 0 : new Promise(r => { i.onload = i.onerror = r; })));
}"""

AUDIT = """() => {
  const out = {overflow: document.documentElement.scrollWidth - window.innerWidth, smallTargets: [], smallText: [], broken: []};
  const vis = el => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && !el.closest('[aria-hidden="true"]') && !el.closest('.sr-only'); };
  for (const el of document.querySelectorAll('a[href], button, input, select, textarea')) {
    if (!vis(el) || el.classList.contains('skip')) continue;
    const r = el.getBoundingClientRect();
    if (r.height < 43.5 || r.width < 24) out.smallTargets.push(`${el.tagName} "${(el.textContent||el.name||'').trim().slice(0,30)}" ${Math.round(r.width)}x${Math.round(r.height)}`);
  }
  for (const el of document.querySelectorAll('p, li, td, th, dd, label, address, figcaption, span, a')) {
    if (!vis(el) || !el.childNodes.length) continue;
    const own = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    if (!own) continue;
    const fs = parseFloat(getComputedStyle(el).fontSize);
    if (fs < 15.5) out.smallText.push(`${el.tagName}.${el.className} ${fs}px "${el.textContent.trim().slice(0,30)}"`);
  }
  for (const img of document.images) if (!img.naturalWidth) out.broken.push(img.getAttribute('src'));
  out.chosen = [...document.images].map(i => (i.currentSrc||'').split('/').pop());
  return out;
}"""


def main():
    SHOTS.mkdir(exist_ok=True)
    srv, base = serve()
    with sync_playwright() as pw:
        browser = None
        for channel in ("chrome", "msedge", None):
            try:
                browser = pw.chromium.launch(channel=channel) if channel else pw.chromium.launch()
                break
            except Exception:
                continue
        if browser is None:
            sys.exit("No Chromium browser found")

        # ---------- every page, every viewport
        sizes = {}
        for w, h in VIEWPORTS:
            ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1)
            page = ctx.new_page()
            external, failed = [], []
            page.on("request", lambda r: external.append(r.url) if not (r.url.startswith(base) or r.url.startswith("data:")) else None)
            page.on("response", lambda r: failed.append(f"{r.status} {r.url}") if r.status >= 400 else None)
            seen = []
            page.on("request", lambda r: seen.append(r.url))
            for rel in ALL_PAGES:
                seen.clear()
                page.goto(base + rel, wait_until="load")
                page.evaluate(SCROLL_ALL)
                if rel == "index.html" and any("/img/products/" in u for u in seen):
                    problems.append(f"index.html @{w}: requests a product image {[u for u in seen if '/img/products/' in u]}")
                a = page.evaluate(AUDIT)
                tag = f"{rel} @{w}"
                if a["overflow"] > 0:
                    problems.append(f"{tag}: horizontal scroll {a['overflow']}px")
                if a["broken"]:
                    problems.append(f"{tag}: images not loaded {a['broken']}")
                if a["smallTargets"]:
                    notes.append(f"{tag}: small tap targets {a['smallTargets'][:6]}")
                if a["smallText"] and w == 390:
                    notes.append(f"{tag}: text under 16px {a['smallText'][:6]}")
                if rel in PAGES:
                    # full-page captures do not scroll, so show scroll-reveal tiles in their final state
                    page.add_style_tag(content=".rev{animation:none!important}")
                    page.screenshot(path=str(SHOTS / f"{rel.replace('/', '_')[:-5]}_{w}.png"), full_page=True)
                if rel == "index.html" and w in (360, 390, 1440):
                    notes.append(f"{tag}: images chosen {a['chosen']}")
            if external:
                problems.append(f"@{w}: external requests {sorted(set(external))}")
            if failed:
                problems.append(f"@{w}: failed requests {sorted(set(failed))}")
            ctx.close()

        # ---------- transfer size: fresh context (empty cache) for every page
        for w, h, dpr in ((390, 844, 3), (1440, 900, 1)):
            for rel in ALL_PAGES:
                ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=dpr)
                page = ctx.new_page()
                got = []
                page.on("response", lambda r: got.append(r))
                page.goto(base + rel, wait_until="load")
                page.wait_for_timeout(300)
                total, files = 0, []
                for r in got:
                    try:
                        n = len(r.body())
                    except Exception:
                        n = 0
                    total += n
                    files.append((r.url.split("/")[-1], n))
                sizes.setdefault(rel, {})[f"{w}@{dpr}x"] = {"total": total, "files": files}
                ctx.close()

        # ---------- home: floating strip + category squares
        for w, h in ((360, 800), (390, 844), (1440, 900)):
            ctx = browser.new_context(viewport={"width": w, "height": h})
            page = ctx.new_page()
            page.goto(base + "index.html")
            r = page.evaluate("""() => {
              const b = document.querySelector('.bline'), p = b.querySelector('p');
              const sq = [...document.querySelectorAll('.sq')].map(e => { const r = e.getBoundingClientRect(); return [Math.round(r.top + scrollY), Math.round(r.height), Math.round(r.width)]; });
              return {h: Math.round(b.getBoundingClientRect().height), anim: getComputedStyle(p).animationName, sq, fits: p.scrollWidth <= b.clientWidth && p.getBoundingClientRect().height < 30};
            }""")
            want = 64 if w >= 760 else 52
            if not r["fits"]:
                problems.append(f"home @{w}: strip text does not fit on one line")
            if r["h"] != want or "fxfloat" not in r["anim"]:
                problems.append(f"home @{w}: strip height {r['h']} (want {want}) animation {r['anim']}")
            tops = {t for t, _, _ in r["sq"]}
            heights = {hh for _, hh, _ in r["sq"]}
            if len(r["sq"]) != 3 or (w >= 900 and (len(tops) != 1 or len(heights) != 1)) or (w < 900 and len(tops) != 3):
                problems.append(f"home @{w}: category squares layout {r['sq']}")
            notes.append(f"home @{w}: strip {r['h']}px, squares {r['sq']}")
            ctx.close()

        # ---------- product page: sticky jump bar, sticky table labels, mobile bottom bar
        for w, h in ((390, 844), (768, 1024), (1440, 900)):
            ctx = browser.new_context(viewport={"width": w, "height": h})
            page = ctx.new_page()
            page.goto(base + "products/mustard-oil.html")
            page.evaluate("document.querySelector('#quality table tbody tr:last-child').scrollIntoView({block:'end'})")
            page.wait_for_timeout(150)
            r = page.evaluate("""() => {
              const hb = document.querySelector('.site-header').getBoundingClientRect().bottom;
              const j = document.querySelector('.jump').getBoundingClientRect();
              const th = document.querySelector('#quality thead th').getBoundingClientRect();
              return {hb, jt: j.top, jb: j.bottom, th: th.top};
            }""")
            if abs(r["jt"] - r["hb"]) > 1.5 or abs(r["th"] - r["jb"]) > 1.5:
                problems.append(f"sticky @{w}: header bottom {r['hb']}, jump bar {r['jt']}-{r['jb']}, table labels at {r['th']}")
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            page.wait_for_timeout(150)
            r = page.evaluate("""() => {
              const bar = document.querySelector('.mbar'), vis = getComputedStyle(bar).display !== 'none';
              const last = [...document.querySelectorAll('.foot-links a')].pop().getBoundingClientRect();
              return {vis, barTop: vis ? bar.getBoundingClientRect().top : innerHeight, lastBottom: last.bottom};
            }""")
            if (w < 760) != r["vis"]:
                problems.append(f"mobile bar @{w}: visible={r['vis']}")
            if r["lastBottom"] > r["barTop"]:
                problems.append(f"mobile bar @{w}: covers the footer ({r['lastBottom']} > {r['barTop']})")
            ctx.close()

        # ---------- mobile menu
        ctx = browser.new_context(viewport={"width": 390, "height": 844})
        page = ctx.new_page()
        page.goto(base + "products/peanut-oil.html")
        nav = page.locator("#site-nav")
        btn = page.locator(".menu-btn")
        if nav.is_visible():
            problems.append("menu: links visible before opening on mobile")
        btn.focus()
        page.keyboard.press("Enter")
        if not nav.is_visible() or btn.get_attribute("aria-expanded") != "true":
            problems.append("menu: does not open with keyboard")
        page.screenshot(path=str(SHOTS / "menu_open_390.png"))
        page.keyboard.press("Escape")
        if nav.is_visible():
            problems.append("menu: Escape does not close")
        btn.click()
        page.locator("#site-nav a", has_text="About").click()
        page.wait_for_load_state()
        if not page.url.endswith("about.html"):
            problems.append("menu: About link did not navigate")
        ctx.close()

        # ---------- enquiry form
        ctx = browser.new_context(viewport={"width": 390, "height": 844})
        page = ctx.new_page()
        page.add_init_script("window.__opened=[]; window.open=function(u){window.__opened.push(u); return {};};")
        page.goto(base + "contact.html?product=castor-oil")
        if page.locator("#f-product").input_value() != "castor-oil":
            problems.append("form: product not pre-selected from ?product=castor-oil")
        page.locator("button[data-via=whatsapp]").click()
        errs = page.locator(".err:not(:empty)").count()
        if errs < 4:
            problems.append(f"form: expected inline errors for empty required fields, got {errs}")
        page.screenshot(path=str(SHOTS / "form_errors_390.png"), full_page=False)
        page.fill("#f-name", "Test Buyer")
        page.fill("#f-email", "buyer@example.com")
        page.fill("#f-country", "Germany")
        page.fill("#f-qty", "One 20 ft container")
        page.locator("button[data-via=whatsapp]").click()
        opened = page.evaluate("window.__opened")
        status = page.locator(".form-status").inner_text()
        if not opened or "wa.me/918460602111?text=" not in opened[0] or "Castor%20Oil" not in opened[0]:
            problems.append(f"form: WhatsApp link wrong {opened}")
        if "sent" in status.lower() and "send" not in status.lower():
            problems.append(f"form: misleading status '{status}'")
        notes.append(f"form: WhatsApp URL {opened[0][:120]}...")
        notes.append(f"form: status shown: {status}")
        ctx.close()

        # ---------- reduced motion
        for w, h in ((390, 844), (1440, 900)):
            ctx = browser.new_context(viewport={"width": w, "height": h}, reduced_motion="reduce")
            page = ctx.new_page()
            page.goto(base + "index.html")
            r = page.evaluate("""() => {
              const track = document.querySelector('.ship-track'), ship = document.querySelector('.ship'), sea = document.querySelector('.sea');
              const anim = [...document.querySelectorAll('*')].filter(e => getComputedStyle(e).animationName !== 'none').length;
              const s = ship.getBoundingClientRect(), b = sea.getBoundingClientRect();
              const hidden = [...document.querySelectorAll('.rev, .hero > *')].filter(e => getComputedStyle(e).opacity !== '1').length;
              return {anim, shipCentre: Math.round(s.left + s.width/2 - (b.left + b.width/2)), hidden};
            }""")
            if r["anim"]:
                problems.append(f"reduced motion @{w}: {r['anim']} elements still animated")
            if abs(r["shipCentre"]) > 2:
                problems.append(f"reduced motion @{w}: ship not centred (off by {r['shipCentre']}px)")
            if r["hidden"]:
                problems.append(f"reduced motion @{w}: {r['hidden']} elements not fully visible")
            page.screenshot(path=str(SHOTS / f"reduced_motion_index_{w}.png"), full_page=True)
            page.goto(base + "products/psyllium-husk.html")
            r = page.evaluate("""() => ({anim: [...document.querySelectorAll('*')].filter(e => getComputedStyle(e).animationName !== 'none').length,
              hidden: [...document.querySelectorAll('.rev, .pd-info > *, .facts > div')].filter(e => getComputedStyle(e).opacity !== '1').length,
              frame: getComputedStyle(document.querySelector('.pd-photo'), '::before').borderTopColor})""")
            if r["anim"] or r["hidden"]:
                problems.append(f"reduced motion product @{w}: {r}")
            page.screenshot(path=str(SHOTS / f"reduced_motion_psyllium_{w}.png"), full_page=True)
            ctx.close()

        # ---------- browsers without scroll-driven animations: content must be visible
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        page.goto(base + "index.html")
        page.evaluate(SCROLL_ALL)
        page.wait_for_timeout(1200)
        hidden = page.evaluate("[...document.querySelectorAll('.rev')].filter(e => { const r = e.getBoundingClientRect(); return r.top > 0 && r.bottom < innerHeight && parseFloat(getComputedStyle(e).opacity) < 0.99; }).length")
        if hidden:
            problems.append(f"{hidden} .rev elements in view are not fully visible")
        n_rev = page.locator(".rev").count()
        not_shown = []
        for i in range(n_rev):
            el = page.locator(".rev").nth(i)
            el.evaluate("e => e.scrollIntoView({block: 'center'})")
            page.wait_for_timeout(80)
            op = float(el.evaluate("e => getComputedStyle(e).opacity"))
            if op < 0.99:
                not_shown.append((i, op))
        if not_shown:
            problems.append(f"scroll reveal: elements not fully shown when scrolled into view {not_shown}")
        notes.append(f"scroll reveal: {n_rev} elements checked, all reach full opacity in view" if not not_shown else "scroll reveal problem")
        ctx.close()

        # ---------- file:// (double-click)
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        for rel in ("index.html", "products/mahua-oil.html"):
            page.goto((OUT_DIR / rel).as_uri())
            page.evaluate(SCROLL_ALL)
            r = page.evaluate("() => ({css: getComputedStyle(document.querySelector('.site-header')).position, broken: [...document.images].filter(i => !i.naturalWidth).length})")
            if r["css"] != "sticky" or r["broken"]:
                problems.append(f"file:// {rel}: css={r['css']} broken images={r['broken']}")
        page.goto((OUT_DIR / "products/mahua-oil.html").as_uri())
        page.locator(".pd-info .pill").click()
        page.wait_for_load_state()
        if page.locator("#f-product").input_value() != "mahua-oil":
            problems.append("file://: Enquire button did not pre-select Mahua Oil")
        ctx.close()
        browser.close()
    srv.shutdown()

    print("\nTRANSFER SIZE ON FIRST LOAD (before scrolling; KB)")
    print(f"{'page':<32}{'390px @3x':>11}{'1440px @1x':>12}")
    for rel, d in sizes.items():
        print(f"{rel:<32}{d['390@3x']['total']/1024:>11.1f}{d['1440@1x']['total']/1024:>12.1f}")
    print("home @390/3x files:", [f for f in sizes["index.html"]["390@3x"]["files"]])
    print("home @1440/1x files:", [f for f in sizes["index.html"]["1440@1x"]["files"]])
    (SHOTS / "sizes.json").write_text(json.dumps(sizes, indent=1))
    print("\nNOTES")
    for n in notes:
        print(" -", n)
    print("\nPROBLEMS" if problems else "\nNO PROBLEMS FOUND")
    for p in problems:
        print(" -", p)
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
