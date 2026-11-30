"""Record one continuous take of the running app, with a visible mouse cursor, for the demo video.

AI-generated (Claude Code, Claude Opus 5.5), 2026-11-28, at the user's request ("a continuous one-take
kind of video with a mouse clicking through the different pages").

How: Playwright drives the real app in the system Chrome (real mouse moves, clicks and wheel scrolls).
A visible (headed) Chrome window is used because only then does Chrome's screencast (CDP Page.startScreencast) keep the 2x pixel density; it saves every painted frame with its timestamp; ffmpeg then
turns the frames into a constant 30 fps MP4. A small injected <div> draws the cursor and click ripples,
because screencasts do not include the OS pointer. Nothing in the app is changed or mocked.

Needs: the app on port 8620 (`.venv/bin/streamlit run app.py --server.port 8620 --server.headless true`),
Playwright in a separate venv. Usage: python capture/record_take.py <frames_dir> <steps_json>
Note: "Explain this result" calls the LLM (cached; costs only on a cache miss).
"""
import base64, json, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

FRAMES = Path(sys.argv[1]); FRAMES.mkdir(parents=True, exist_ok=True)
STEPS = Path(sys.argv[2])
URL = "http://localhost:8620"
Z = 1                      # scale for pixel constants (kept at 1; layout is 1440x810 CSS px)
VW, VH, DSF = 1440, 810, 2  # headed Chrome: screencast frames come at 2880x1620 (headless ignores the 2x scale)

INIT = r"""
(() => {
  const css = '[data-testid="stToolbar"],[data-testid="stDecoration"],[data-testid="stStatusWidget"]{visibility:hidden !important}'
    + '#demo-cursor{position:fixed;left:0;top:0;z-index:2147483647;pointer-events:none;transform:translate(-200px,-200px);will-change:transform}'
    + '#demo-cursor svg{transition:transform 90ms ease-out;transform-origin:4px 2px;filter:drop-shadow(0 2px 3px rgba(0,0,0,.35))}'
    + '#demo-cursor.down svg{transform:scale(.82)}'
    + '.demo-ripple{position:fixed;z-index:2147483646;pointer-events:none;width:44px;height:44px;margin:-22px 0 0 -22px;border-radius:50%;'
    + 'border:3px solid #fb923c;background:rgba(251,146,60,.18);animation:demoRipple 520ms ease-out forwards}'
    + '@keyframes demoRipple{from{transform:scale(.3);opacity:1}to{transform:scale(1.5);opacity:0}}';
  let x = -200, y = -200;
  const add = () => {
    if (!document.body || document.getElementById('demo-cursor')) return;
    const s = document.createElement('style'); s.textContent = css; document.head.appendChild(s);
    const c = document.createElement('div'); c.id = 'demo-cursor';
    c.innerHTML = '<svg width="30" height="30" viewBox="0 0 24 24"><path d="M4 2 L4 19.5 L8.6 15.4 L11.8 22 L15 20.5 L11.9 14 L18.6 14 Z" fill="#1b1b1b" stroke="#fff" stroke-width="1.5" stroke-linejoin="round"/></svg>';
    document.body.appendChild(c);
    c.style.transform = `translate(${x - 4}px, ${y - 2}px)`;
  };
  document.addEventListener('mousemove', e => { x = e.clientX; y = e.clientY;
    const c = document.getElementById('demo-cursor'); if (c) c.style.transform = `translate(${x - 4}px, ${y - 2}px)`; }, true);
  document.addEventListener('mousedown', e => {
    const c = document.getElementById('demo-cursor'); if (c) c.classList.add('down');
    const r = document.createElement('div'); r.className = 'demo-ripple'; r.style.left = e.clientX + 'px'; r.style.top = e.clientY + 'px';
    document.body.appendChild(r); setTimeout(() => r.remove(), 600); }, true);
  document.addEventListener('mouseup', () => { const c = document.getElementById('demo-cursor'); if (c) c.classList.remove('down'); }, true);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', add); else add();
  setInterval(add, 500);
})();
"""

steps, cams = [], []
t0 = None
pos = [VW * 0.72, VH * 0.62]


def now():
    return time.time() - t0


def caption(title, body=""):
    steps.append({"t": round(now(), 3), "title": title, "body": body})
    print(f"{now():6.1f}s  {title}")


def cam(cx, cy, s):
    cams.append({"t": round(now(), 3), "cx": cx, "cy": cy, "s": s})


def ease(t):
    return 4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def move_to(pg, x, y, dur=0.75):
    sx, sy = pos
    n = max(8, int(dur * 60))
    for i in range(1, n + 1):
        k = ease(i / n)
        pg.mouse.move(sx + (x - sx) * k, sy + (y - sy) * k)
        pg.wait_for_timeout(16)
    pos[:] = [x, y]


def center(loc, fx=0.5, fy=0.5):
    b = loc.bounding_box()
    return b["x"] + b["width"] * fx, b["y"] + b["height"] * fy


def click(pg, loc, fx=0.5, fy=0.5, dur=0.75, settle=900):
    x, y = center(loc, fx, fy)
    move_to(pg, x, y, dur)
    pg.wait_for_timeout(180)
    pg.mouse.down(); pg.wait_for_timeout(90); pg.mouse.up()
    pg.wait_for_timeout(settle)


def open_combo(pg, box, dur=0.7):
    """Click a select box; if its menu does not open (a React Aria quirk), press ArrowDown as a keyboard user would."""
    click(pg, box.locator("input"), 0.5, 0.5, dur, 200)
    try:
        pg.locator('[role="option"]').first.wait_for(state="visible", timeout=1500)
    except Exception:
        pg.keyboard.press("ArrowDown")
        pg.locator('[role="option"]').first.wait_for(state="visible", timeout=5000)
    pg.wait_for_timeout(500)


def wheel(pg, dy, dur=1.0):
    n = max(6, int(dur * 60))
    done = 0
    for i in range(1, n + 1):
        target = dy * ease(i / n)
        pg.mouse.wheel(0, target - done)
        done = target
        pg.wait_for_timeout(16)
    settle_scroll(pg)


def settle_scroll(pg):
    """Wait until smooth scrolling has finished (main area and sidebar positions stop changing)."""
    js = """() => [document.querySelector('[data-testid="stMain"]')?.scrollTop,
                   document.querySelector('[data-testid="stSidebarContent"]')?.scrollTop].join(',')"""
    last, same = None, 0
    for _ in range(60):
        v = pg.evaluate(js)
        same = same + 1 if v == last else 0
        if same >= 3:
            break
        last = v
        pg.wait_for_timeout(50)
    pg.wait_for_timeout(150)


def scroll_main_to(pg, loc, offset=70, dur=1.1):
    """Wheel-scroll the main area so `loc` sits `offset` px below the top (corrects up to twice)."""
    if pos[0] < 300 * Z or not (140 * Z < pos[1] < VH - 80 * Z):
        move_to(pg, max(pos[0], VW * 0.5), min(max(pos[1], VH * 0.4), VH * 0.7), 0.5)
    for i in range(3):
        top = loc.bounding_box()["y"]
        if abs(top - offset * Z) < 6 * Z:
            break
        wheel(pg, top - offset * Z, dur if i == 0 else 0.35)


def scroll_side_to(pg, loc, y_target, dur=1.0):
    """Wheel-scroll the sidebar so `loc` sits at `y_target`; the mouse rests in the sidebar's empty left gutter."""
    if pos[0] > 30 * Z:
        move_to(pg, 14 * Z, min(max(pos[1], VH * 0.35), VH * 0.7), 0.6)
    js = "() => document.querySelector('[data-testid=\"stSidebarContent\"]').scrollTop"
    for i in range(4):
        dy = loc.bounding_box()["y"] - y_target
        if abs(dy) < 6 * Z:
            break
        before = pg.evaluate(js)
        wheel(pg, dy, dur if i == 0 else 0.4)
        if pg.evaluate(js) == before:   # wheel did not reach the sidebar: scroll it smoothly instead
            pg.evaluate("(d) => document.querySelector('[data-testid=\"stSidebarContent\"]').scrollBy({top: d, behavior: 'smooth'})", dy)
            settle_scroll(pg)


def idle(pg, ms):
    pg.wait_for_timeout(ms)


def wait_rerun(pg, ms=1200):
    pg.wait_for_timeout(300)
    try:
        pg.wait_for_function("!document.querySelector('[data-testid=\"stStatusWidget\"]')?.innerText?.includes('Running')", timeout=60000)
    except Exception:
        pass
    pg.wait_for_timeout(ms)


with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=False, args=[
        "--disable-backgrounding-occluded-windows", "--disable-renderer-backgrounding", "--disable-background-timer-throttling"])
    ctx = browser.new_context(viewport={"width": VW, "height": VH}, device_scale_factor=DSF)
    ctx.add_init_script(INIT)

    # warm-up pass in the same browser context: fills Streamlit's caches and the map-tile HTTP cache
    w = ctx.new_page()
    w.goto(URL, wait_until="networkidle"); w.wait_for_selector('[data-testid="stMetric"]', timeout=120000)
    w.locator('[role="tab"]').filter(has_text="3D map").click(); w.wait_for_selector('[data-testid="stDeckGlJsonChart"]', timeout=90000)
    w.wait_for_timeout(8000)
    for i in (2, 1, 0):
        w.locator('[data-testid="stButtonGroup"] button').nth(i).click(); w.wait_for_timeout(6000)
    w.close()

    pg = ctx.new_page()
    pg.goto(URL, wait_until="networkidle")
    pg.wait_for_selector('[data-testid="stMetric"]', timeout=120000)
    pg.wait_for_timeout(2500)
    pg.evaluate("""() => { for (const sel of ['[data-testid="stMain"]', '[data-testid="stSidebarContent"]']) {
        const el = document.querySelector(sel); if (el) el.scrollTo(0, 0); } window.scrollTo(0, 0); }""")
    pg.mouse.move(*pos)
    pg.wait_for_timeout(800)

    cdp = ctx.new_cdp_session(pg)
    frames = []

    def on_frame(params):
        i = len(frames)
        (FRAMES / f"f{i:05d}.jpg").write_bytes(base64.b64decode(params["data"]))
        frames.append(params["metadata"]["timestamp"])
        cdp.send("Page.screencastFrameAck", {"sessionId": params["sessionId"]})

    cdp.on("Page.screencastFrame", on_frame)
    t0 = time.time()
    cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92, "maxWidth": VW * DSF, "maxHeight": VH * DSF, "everyNthFrame": 1})

    side = pg.locator('[data-testid="stSidebar"]')
    card = pg.locator('[data-testid="stVerticalBlock"]').filter(has=pg.locator('[data-testid="stMetric"]')).filter(has=pg.locator('[data-testid="stAlert"]')).last
    tabs = pg.locator('[data-testid="stTabs"]').first

    # 1. overview
    cam(0.5, 0.5, 1.0)
    caption("One page: your household on the left, the answer on the right",
            "Runs locally with Streamlit. Built on HDB's resale records and the November 2026 BTO launch.")
    idle(pg, 2500)
    move_to(pg, VW * 0.45, VH * 0.42, 1.0); idle(pg, 1200)

    # 2. persona
    persona = side.locator('[data-testid="stSelectbox"]').first
    caption("Start from a persona", "Two illustrative households: P1, a long-term BTO buyer, and P2, a budget-focused resale buyer.")
    cam(0.2, 0.3, 1.6)
    open_combo(pg, persona, 1.0)
    opts = pg.locator('[role="option"]')
    move_to(pg, *center(opts.nth(1)), 0.5); idle(pg, 900)
    click(pg, opts.nth(0), dur=0.45, settle=700)   # keep P1 for now

    # 3. inputs: scroll the sidebar to the must-haves
    caption("Change any input and set your must-haves",
            "Income, savings, flat size, town, when you need to move in, and how much lease must be left.")
    cam(0.2, 0.45, 1.45)
    lease = side.locator('[data-testid="stSelectbox"]').filter(has_text="How much lease must be left?").first
    scroll_side_to(pg, lease, VH * 0.5, 1.3)
    move_to(pg, *center(lease.locator("input"), 0.6, 0.5), 0.7); idle(pg, 1300)
    scroll_side_to(pg, persona, 110 * Z, 1.0)

    # 4. recommendation card
    caption("One clear recommendation",
            "For P1: Sembawang BTO, the only option meeting every must-have. About $403,000; $50,750 cash needed.")
    scroll_main_to(pg, card, 60, 1.1)
    cam(0.59, 0.26, 1.25)
    for fx in (0.13, 0.36, 0.6, 0.85):
        move_to(pg, *center(card, fx, 0.42), 0.45); idle(pg, 350)
    idle(pg, 1200)

    # 5. explain
    btn = pg.get_by_role("button", name="Explain this result")
    caption("Ask the AI to explain the result",
            "Claude Haiku 4.5 (via OpenRouter) calls the same tools and only explains; a guardrail checks every number.")
    click(pg, btn, dur=0.6, settle=300)
    pg.wait_for_selector(':text("Tools called:")', timeout=180000)
    idle(pg, 600)
    cam(0.59, 0.5, 1.22)
    move_to(pg, VW * 0.9, VH * 0.55, 0.8)
    wheel(pg, 230 * Z, 1.0)
    idle(pg, 4200)

    # 6. compare tab
    caption("Compare options: why each one scored as it did",
            "Bars add up to each option's score. Grey options fail a must-have, so they rank below the rest.")
    scroll_main_to(pg, tabs, 90, 1.3)
    chart = pg.locator('[data-testid="stVegaLiteChart"]').first
    cam(0.59, 0.5, 1.2)
    move_to(pg, *center(chart, 0.42, 0.12), 0.8); idle(pg, 1800)
    move_to(pg, *center(chart, 0.62, 0.3), 0.6); idle(pg, 1500)
    caption("Every failed must-have comes with a reason",
            "Followed by links to the official HDB and CPF tools for checking your own eligibility and loan.")
    passh = pg.locator("h3").filter(has_text="Meets your must-haves").first
    scroll_main_to(pg, passh, 40, 1.2)
    cam(0.59, 0.4, 1.2)
    move_to(pg, VW * 0.55, VH * 0.36, 0.7); idle(pg, 3000)

    # 7. details tab
    caption("Details: the full working for each option",
            "Price basis, number of comparable sales, confidence, grants, loan and monthly payment.")
    wheel(pg, -(VH * 0.9), 1.0)
    scroll_main_to(pg, tabs, 90, 0.6)
    cam(0.59, 0.4, 1.2)
    click(pg, tabs.locator('[role="tab"]').filter(has_text="Details"), dur=0.7, settle=200)
    wait_rerun(pg, 600)
    first = pg.locator('[data-testid="stTabs"] [data-testid="stExpander"]').filter(has_text="1. ").first
    click(pg, first.locator("summary").first, 0.15, 0.5, 0.7, 600)
    move_to(pg, VW * 0.62, VH * 0.5, 1.2); idle(pg, 3500)

    # 8. 3D map
    caption("3D map: where each price estimate comes from",
            "Both BTO sites in context. The map is for display only; it does not change any score.")
    cam(0.59, 0.4, 1.12)
    click(pg, tabs.locator('[role="tab"]').filter(has_text="3D map"), dur=0.7, settle=200)
    pg.wait_for_selector('[data-testid="stDeckGlJsonChart"]', timeout=90000)
    wait_rerun(pg, 2500)
    mp = pg.locator('[data-testid="stDeckGlJsonChart"]').first
    scroll_main_to(pg, tabs, 90, 0.9)
    cam(0.59, 0.55, 1.15)
    idle(pg, 2200)
    seg = pg.locator('[data-testid="stButtonGroup"] button')
    caption("Orange blocks are the resales behind the BTO price",
            "Sembawang Anchor: 236 resales in 69 blocks set the 4-room estimate.")
    click(pg, seg.nth(2), dur=0.7, settle=200)
    wait_rerun(pg, 3500)
    x, y = center(mp, 0.55, 0.55)
    move_to(pg, x, y, 0.6)
    pg.mouse.down()
    move_to(pg, x - 110 * Z, y - 40 * Z, 1.0)
    pg.mouse.up(); idle(pg, 1500)
    caption("Orange blocks are the resales behind the BTO price",
            "Bayshore Oasis: 52 resales in 7 blocks on nearby streets set the 4-room estimate.")
    click(pg, seg.nth(1), dur=0.7, settle=200)
    wait_rerun(pg, 4200)

    # 9. what-if: lease must-have to 80 years
    caption("What if P1 accepts an older flat?", "Relax the lease must-have from 95 years to 80 years.")
    click(pg, tabs.locator('[role="tab"]').filter(has_text="Compare options"), dur=0.7, settle=200)
    wait_rerun(pg, 500)
    scroll_main_to(pg, card, 60, 1.1)
    cam(0.42, 0.45, 1.05)
    scroll_side_to(pg, lease, VH * 0.45, 1.0)
    open_combo(pg, lease, 0.6)
    click(pg, pg.locator('[role="option"]').filter(has_text="At least 80 years").first, dur=0.6, settle=200)
    caption("The ranking updates at once", "Three options now pass, and buying resale in Sembawang now ranks first.")
    wait_rerun(pg, 600)
    move_to(pg, *center(card, 0.3, 0.12), 1.0); idle(pg, 3500)

    # 10. P2
    caption("Now try a different household", "Switch the persona to P2, the budget-focused resale buyer.")
    scroll_side_to(pg, persona, 110 * Z, 0.9)
    open_combo(pg, persona, 0.6)
    click(pg, pg.locator('[role="option"]').filter(has_text="P2").first, dur=0.5, settle=200)
    wait_rerun(pg, 300)
    caption("A different household, a different answer",
            "P2 gets Bedok resale now, with a warning that the short lease limits CPF use.")
    move_to(pg, *center(card, 0.3, 0.12), 1.0); idle(pg, 1200)
    warn = card.locator('[data-testid="stAlert"]').last
    move_to(pg, *center(warn, 0.2, 0.5), 0.7); idle(pg, 2800)

    # 11. More / FAQ
    caption("More: launch notes, an FAQ, and sensitivity",
            "Held out one launch at a time, the price estimate fell inside HDB's range for 47 of 54 4-room projects.")
    cam(0.59, 0.45, 1.15)
    move_to(pg, VW * 0.62, VH * 0.5, 0.5)
    wheel(pg, -1400 * Z, 1.2)
    more = pg.locator('[data-testid="stExpander"]').filter(has_text="More: about this launch").first
    click(pg, more.locator("summary").first, 0.3, 0.5, 0.8, 900)
    faq = more.locator('[data-testid="stExpander"]').filter(has_text="How reliable is the discount?").first
    scroll_main_to(pg, faq, 260, 1.4)
    click(pg, faq.locator("summary").first, 0.25, 0.5, 0.7, 700)
    move_to(pg, *center(faq, 0.55, 0.75), 0.9); idle(pg, 4500)
    caption("", "")
    idle(pg, 400)

    cdp.send("Page.stopScreencast")
    pg.wait_for_timeout(500)
    end = time.time()
    browser.close()

frame_t = [ts - t0 for ts in frames]
STEPS.write_text(json.dumps({"captions": steps, "camera": cams, "frames": frame_t, "end": end - t0}, indent=1))
print(f"{len(frames)} frames, {end - t0:.1f}s")
