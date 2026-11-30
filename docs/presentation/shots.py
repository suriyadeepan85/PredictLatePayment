import subprocess, time, sys
from playwright.sync_api import sync_playwright

APP = "/home/claude/predictlatepayment"
OUT = "/home/claude/deck/shots3/"
srv = subprocess.Popen(["streamlit", "run", "app/streamlit_app.py", "--server.port", "8611", "--server.headless", "true",
                        "--browser.gatherUsageStats", "false"], cwd=APP, env={**__import__("os").environ, "APP_PASSWORD": "local-shots-only"}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(15)


def settle(pg, t=2.5):
    pg.wait_for_timeout(int(t * 1000))
    try:
        pg.wait_for_selector("[data-testid='stStatusWidget']", state="detached", timeout=20000)
    except Exception:
        pass
    pg.wait_for_timeout(800)


def go(pg, label):
    pg.locator("[data-testid='stSidebar'] label").filter(has_text=label).first.click()
    settle(pg)


try:
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        pg = b.new_page(viewport={"width": 1440, "height": 2400}, device_scale_factor=1.5)
        pg.goto("http://localhost:8611"); settle(pg, 6); pg.screenshot(path=OUT + "dbg.png")
        pg.locator("input[type=password]").fill("local-shots-only"); pg.get_by_role("button", name="Enter").click(); settle(pg, 3)
        pg.screenshot(path=OUT + "00_lock.png")
        pg.get_by_role("button", name="Lock").click(); settle(pg)
        pg.screenshot(path=OUT + "01_start.png")
        go(pg, "Today's run")
        btn = pg.get_by_role("button").filter(has_text="Run today")
        if btn.count(): btn.first.click(); settle(pg, 4); pg.wait_for_function("!document.body.innerText.includes('Scoring the')", timeout=120000); settle(pg, 2)
        pg.screenshot(path=OUT + "02_today.png"); pg.screenshot(path=OUT + "02_today_full.png", full_page=True)
        go(pg, "Invoices")
        pg.screenshot(path=OUT + "03_invoices.png")
        pg.screenshot(path=OUT + "03_invoices_full.png", full_page=True)
        go(pg, "Evidence and charts")
        pg.screenshot(path=OUT + "04_evidence.png"); pg.screenshot(path=OUT + "04_evidence_full.png", full_page=True)
        go(pg, "Trust and limits")
        pg.screenshot(path=OUT + "05_trust.png")
        pg.get_by_role("button", name="Switch dataset").click(); settle(pg)
        pg.screenshot(path=OUT + "dbg_switch.png")
        lab = pg.locator("[data-testid='stSidebar'] label").filter(has_text="10-day")
        if lab.count(): lab.first.click(); settle(pg, 1)
        if pg.get_by_role("button", name="Lock").count(): pg.get_by_role("button", name="Lock").click(); settle(pg)
        go(pg, "Today's run")
        btn = pg.get_by_role("button").filter(has_text="Run today")
        if btn.count(): btn.first.click(); settle(pg, 4); pg.wait_for_function("!document.body.innerText.includes('Scoring the')", timeout=120000); settle(pg, 2)
        go(pg, "Invoices")
        pg.screenshot(path=OUT + "06_ibm_invoices.png")
        pg.screenshot(path=OUT + "06_ibm_invoices_full.png", full_page=True)
        b.close()
finally:
    srv.terminate()
