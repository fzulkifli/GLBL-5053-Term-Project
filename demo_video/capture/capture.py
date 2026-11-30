"""Capture real screenshots of the running app for the demo video.

AI-generated (Claude Code, Claude Opus 5.5), 2026-11-28. Needs the app running on port 8620 and Playwright
(in a separate venv; uses the system Chrome). Usage: python capture/capture.py public/shots
Note: step 5 clicks "Explain this result", which calls the LLM (cached; costs only on a cache miss).
"""
import json, sys
from playwright.sync_api import sync_playwright

OUT = sys.argv[1]
URL = "http://localhost:8620"
W, H = 1600, 900
HIDE = '[data-testid="stToolbar"],[data-testid="stDecoration"],[data-testid="stStatusWidget"]{visibility:hidden !important}'
boxes = {}

def settle(pg, ms=1500):
    pg.wait_for_timeout(300)
    try:
        pg.wait_for_selector('[data-testid="stStatusWidget"] :text("Running")', state="detached", timeout=60000)
    except Exception:
        pass
    pg.wait_for_timeout(ms)

def shot(pg, name, keep_focus=False, **targets):
    pg.add_style_tag(content=HIDE)
    if not keep_focus:
        pg.evaluate("document.activeElement && document.activeElement.blur()")
        pg.mouse.move(W - 8, H // 2)
    pg.screenshot(path=f"{OUT}/{name}.png")
    bx = {}
    for k, loc in targets.items():
        try:
            b = loc.bounding_box(timeout=3000)
        except Exception:
            b = None
        if b:
            bx[k] = {kk: round(v / W if kk in ("x", "width") else v / H, 4) for kk, v in b.items()}
    boxes[name] = bx
    print("shot", name, bx)

def scroll_to(pg, loc, offset=90):
    loc.scroll_into_view_if_needed()
    pg.evaluate("""([el, off]) => { const r = el.getBoundingClientRect();
        const sc = document.querySelector('[data-testid="stMain"]') ;
        (sc && sc.scrollHeight > sc.clientHeight ? sc : window).scrollBy(0, r.top - off); }""", [loc.element_handle(), offset])
    pg.wait_for_timeout(700)

def open_combo(pg, box):
    box.locator("input").click()
    try:
        pg.locator('[role="option"]').first.wait_for(state="visible", timeout=3000)
    except Exception:
        pg.keyboard.press("ArrowDown")
        pg.locator('[role="option"]').first.wait_for(state="visible", timeout=5000)
    pg.wait_for_timeout(600)

def select(pg, label_text, option_text, scope=None):
    root = scope or pg
    box = root.locator('[data-testid="stSelectbox"]').filter(has_text=label_text).first
    open_combo(pg, box)
    pg.locator('[role="option"]').filter(has_text=option_text).first.click()
    settle(pg)

def main_top(pg):
    pg.evaluate("""() => { const sc = document.querySelector('[data-testid="stMain"]'); if (sc) sc.scrollTo(0,0); window.scrollTo(0,0); }""")
    pg.wait_for_timeout(500)

with sync_playwright() as p:
    headed = "--headed" in sys.argv
    b = p.chromium.launch(channel="chrome", headless=not headed)
    pg = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=2)
    pg.goto(URL, wait_until="networkidle")
    pg.wait_for_selector('[data-testid="stMetric"]', timeout=90000)
    settle(pg, 2500)
    side = pg.locator('[data-testid="stSidebar"]')
    card = pg.locator('[data-testid="stVerticalBlock"]').filter(has=pg.locator('[data-testid="stMetric"]')).filter(has=pg.locator('[data-testid="stAlert"]')).last

    # 1. overview
    shot(pg, "s01_overview", title=pg.locator("h1").first, sidebar=side)
    # 2. persona dropdown open
    side.locator('[data-testid="stSelectbox"]').first.locator('button[aria-label="Open"]').click()
    pg.wait_for_timeout(700)
    shot(pg, "s02_persona", keep_focus=True, persona=side.locator('[data-testid="stSelectbox"]').first, menu=pg.locator('[role="listbox"]').first)
    pg.keyboard.press("Escape"); pg.wait_for_timeout(500)
    # 3. sidebar: where and when + priorities
    where = side.locator('[data-testid="stExpander"]').filter(has_text="Where and when").first
    side_sc = side.locator('[data-testid="stSidebarContent"]')
    pg.evaluate("([el, sc]) => { sc.scrollTop = el.offsetTop - 20; }", [where.element_handle(), side_sc.element_handle()])
    pg.wait_for_timeout(700)
    shot(pg, "s03_where", where=where, sidebar=side)
    pg.evaluate("(sc) => { sc.scrollTop = 0; }", side_sc.element_handle())
    # 4. recommendation card
    scroll_to(pg, card, 60)
    shot(pg, "s04_reco", card=card)
    btn = pg.get_by_role("button", name="Explain this result")
    if btn.count():
        btn.click()
        pg.wait_for_selector(':text("Tools called:")', timeout=180000)
        pg.wait_for_timeout(1500)
        scroll_to(pg, card, 30)
        shot(pg, "s04b_explain", card=card)
    # 5. More / FAQ
    main_top(pg)
    more = pg.locator('[data-testid="stExpander"]').filter(has_text="More: about this launch").first
    more.locator("summary").first.click(); pg.wait_for_timeout(1000)
    faq = more.locator('[data-testid="stExpander"]').filter(has_text="How reliable is the discount?").first
    faq.locator("summary").first.click(); pg.wait_for_timeout(800)
    scroll_to(pg, more.locator("summary").first, 40)
    shot(pg, "s05_more", more=more)
    scroll_to(pg, faq, 200)
    shot(pg, "s06_faq", faq=faq)
    more.locator("summary").first.click(); pg.wait_for_timeout(800)
    # 6. Compare tab
    tabs = pg.locator('[data-testid="stTabs"]').first
    scroll_to(pg, tabs, 20)
    pg.wait_for_selector('[data-testid="stVegaLiteChart"] canvas, [data-testid="stVegaLiteChart"] svg', timeout=30000)
    pg.wait_for_timeout(1500)
    shot(pg, "s07_compare_chart", chart=pg.locator('[data-testid="stVegaLiteChart"]').first)
    passh = pg.locator("h3").filter(has_text="Meets your must-haves").first
    scroll_to(pg, passh, 40)
    pg.wait_for_timeout(1000)
    shot(pg, "s08_compare_tables", pass_tbl=pg.locator('[data-testid="stDataFrame"]').first)
    # 7. Details tab
    scroll_to(pg, tabs, 20)
    tabs.locator('[role="tab"]').filter(has_text="Details").click(); settle(pg)
    first = pg.locator('[data-testid="stTabs"] [data-testid="stExpander"]').filter(has_text="1. ").first
    first.locator("summary").first.click(); pg.wait_for_timeout(1000)
    scroll_to(pg, tabs, 20)
    shot(pg, "s09_details", exp=first)
    # 8. 3D map
    tabs.locator('[role="tab"]').filter(has_text="3D map").click(); settle(pg)
    pg.wait_for_selector('[data-testid="stDeckGlJsonChart"]', timeout=60000)
    pg.wait_for_timeout(12000)
    scroll_to(pg, tabs, 20)
    pg.wait_for_timeout(4000)
    shot(pg, "s10_map_both", map=pg.locator('[data-testid="stDeckGlJsonChart"]').first)
    seg = pg.locator('[data-testid="stButtonGroup"]').first
    seg.locator("button").nth(2).click(); settle(pg); pg.wait_for_timeout(12000)
    shot(pg, "s11_map_sembawang", map=pg.locator('[data-testid="stDeckGlJsonChart"]').first)
    seg.locator("button").nth(1).click(); settle(pg); pg.wait_for_timeout(12000)
    shot(pg, "s12_map_bayshore", map=pg.locator('[data-testid="stDeckGlJsonChart"]').first)
    tabs.locator('[role="tab"]').filter(has_text="Compare options").click(); settle(pg)
    # 9. change an input: lease must-have to 80 years
    main_top(pg)
    lease = side.locator('[data-testid="stSelectbox"]').filter(has_text="How much lease must be left?").first
    pg.evaluate("([el, sc]) => { sc.scrollTop = el.offsetTop - 200; }", [lease.element_handle(), side_sc.element_handle()])
    pg.wait_for_timeout(500)
    open_combo(pg, lease)
    shot(pg, "s13_lease_menu", keep_focus=True, lease=lease, menu=pg.locator('[role="listbox"]').first)
    pg.locator('[role="option"]').filter(has_text="At least 80 years").first.click(); settle(pg, 2500)
    scroll_to(pg, card, 60)
    shot(pg, "s14_lease80_reco", card=card, lease=lease)
    # 10. switch to P2
    pg.evaluate("(sc) => { sc.scrollTop = 0; }", side_sc.element_handle())
    select(pg, "Persona", "P2"); settle(pg, 3000)
    scroll_to(pg, card, 60)
    shot(pg, "s15_p2_reco", card=card, sidebar=side)
    scroll_to(pg, tabs, 20); pg.wait_for_timeout(1500)
    shot(pg, "s16_p2_compare", chart=pg.locator('[data-testid="stVegaLiteChart"]').first)
    b.close()

json.dump(boxes, open(f"{OUT}/boxes.json", "w"), indent=1)
