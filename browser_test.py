"""Reproducible desktop/mobile acceptance on a disposable loopback database."""
from pathlib import Path
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

from playwright.sync_api import sync_playwright, expect
from study import digest
from oracle import reference

out=Path("evidence")
out.mkdir(exist_ok=True)
widths={1920:1080,1366:768,390:844,320:740}
report=[]
def exercise(page,url):
    errors=[]
    page.on("pageerror",lambda err:errors.append(str(err)))
    page.set_default_timeout(20000)
    def click(text):
        page.get_by_role("button",name=text,exact=True).first.click()
    def action(a):
        page.locator('[data-action="'+a+'"]').first.click()
    def shot(name,all_sizes=True):
        for w,h in (widths.items() if all_sizes else [(1366,768)]):
            page.set_viewport_size({"width":w,"height":h})
            page.wait_for_timeout(60)
            metrics=page.evaluate("""() => {
            const bad=[...document.querySelectorAll('button,h1,h2,h3,dt,dd,p,summary,select,label')].filter(el=>el.clientWidth && el.scrollWidth>el.clientWidth+2).map(e=>e.innerText.slice(0,45))
            return {overflow:document.documentElement.scrollWidth-innerWidth, bad,
              reduced:matchMedia('(prefers-reduced-motion:reduce)').matches,
              language:document.documentElement.lang}
            }""")
            report.append(dict(screen=name,width=w,**metrics))
            page.screenshot(path=out/f"{name}-{w}.png",full_page=True,animations="disabled")
            if metrics["overflow"] or metrics["bad"]: print("LAYOUT",report[-1])
        page.set_viewport_size({"width":1366,"height":768})
    pending=[]
    page.route("**/api/session",lambda route:pending.append(route))
    page.goto(url,wait_until="domcontentloaded")
    expect(page.get_by_text("Loading workspace")).to_be_visible()
    page.screenshot(path=out/"loading-1366.png",timeout=20000)
    assert page.locator("#main").inner_text()=="Loading workspace"
    assert pending
    pending[0].continue_()
    page.unroute("**/api/session")
    page.wait_for_selector("#login")
    shot("access")
    click("Dark")
    shot("access-dark")
    click("Light")
    page.reload()
    page.wait_for_selector("#login")
    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.classList.contains('skip')")
    page.keyboard.press("Enter")
    expect(page.locator("#main")).to_be_focused()
    click("เปิดพื้นที่ทำงาน")
    page.wait_for_selector("#profile")
    shot("discover")
    page.locator("#dayslide").focus()
    page.keyboard.press("ArrowRight")
    expect(page.locator("#dayval")).to_contain_text("13")
    action("page4")
    shot("empty",False)
    action("page0")
    page.select_option("[name=goal]","access")
    click("ถัดไป")
    click("ถัดไป")
    expect(page.locator("[name=fit]")).to_have_value("15")
    expect(page.locator("[name=ready]")).to_have_value("50")
    action("back")
    action("back")
    page.select_option("[name=goal]","portfolio")
    page.fill("[name=need]","เลือกโครงการทบทวนหลักฐานสำหรับไตรมาสหน้า")
    click("ถัดไป")
    click("ถัดไป")
    page.locator("[name=days]").focus()
    page.keyboard.press("Enter")
    page.wait_for_selector(".rank")
    expect(page.locator(".rank h3").first).to_contain_text("B.")
    page.reload()
    page.wait_for_selector(".rank")
    expect(page.locator(".rank h3").first).to_contain_text("B.")
    print("PASS saved profile and ranking survived reload")
    action("sourceA")
    expect(page.locator("blockquote")).to_contain_text("rights")
    page.evaluate("window.scrollTo(0,0)")
    shot("evaluate")
    click("Dark")
    shot("evaluate-dark")
    action("page2")
    page.select_option("[name=choice]","B")
    page.select_option("[name=disposition]","Hold")
    page.fill("[name=reason]","รอข้อมูลจากคู่ค้า")
    page.locator("#decision button").click()
    expect(page.locator(".history").first).to_contain_text("Hold")
    action("page1")
    action("edit")
    page.fill("[name=days]","32")
    page.locator("#profile button.primary").click()
    expect(page.locator(".rank h3").first).to_contain_text("A.")
    expect(page.locator(".output")).to_contain_text("B 77.40")
    shot("revision",False)
    print("PASS capacity 12 to 32, B to A")
    action("page2")
    page.fill("[name=reason]","ตรวจความไวของอันดับก่อนตัดสินใจเรื่องสิทธิ์")
    shot("decide")
    click("Light")
    page.locator("#decision button").click()
    page.locator("#plan button").click()
    page.wait_for_selector('[data-action=approve]')
    shot("approval")
    action("approve")
    action("submit")
    page.wait_for_selector('[data-action=retry]')
    shot("failure",False)
    action("retry")
    page.wait_for_selector('main [data-action=page4]')
    shot("mission",False)
    action("page4")
    page.wait_for_selector("#accept")
    page.fill("[name=reason]","ทบทวนสิทธิ์ของโครงการ A ก่อนจัดสรรคน")
    page.locator("#accept button").click()
    page.wait_for_selector("text=Reviewed learning")
    page.reload()
    page.wait_for_selector("text=Reviewed learning")
    expect(page.locator("main")).to_contain_text("47,073")
    shot("dossier")
    click("Dark")
    shot("dossier-dark")
    click("Light")
    with page.expect_download() as info:
        action("export")
    data=json.loads(info.value.path().read_text(encoding="utf8"))
    p=data["plan"]
    assert p["hash"]==digest(p["spec"])==p["approval"]["hash"]
    assert p["resultHash"]==digest(p["result"])
    assert p["result"]["by_day"]==reference()
    assert [r["state"] for r in p["runs"]]==["Failed","Review ready"]
    assert p["runs"][0]["exitCode"]!=0 and p["runs"][1]["exitCode"]==0
    assert len(data["history"])==2 and len(data["learning"])==1
    (out/"dossier.json").write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf8")
    print("PASS failure, retry, review, reload, JSON verified",p["resultHash"])
    click("English")
    expect(page.locator("html")).to_have_attribute("lang","en")
    shot("english",False)
    action("logout")
    page.wait_for_selector("#login")
    page.select_option("[name=account]","reader")
    click("Open workspace")
    action("page2")
    expect(page.locator("#decision button")).to_be_disabled()
    response=page.request.get(url+"api/south-portfolio/state")
    assert response.status==403
    assert page.request.post(url+"api/north-portfolio/plan",headers={"Origin":url.rstrip("/")},data=dict(revision=0,seconds=10)).status==403
    print("PASS read-only account, cross-tenant rejection, no browser errors",errors)
    (out/"layout.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf8")
    assert not errors
    page.emulate_media(reduced_motion="no-preference")
    action("page1")
    assert page.locator("h1").evaluate("e=>e.getAnimations().length")>0
    page.wait_for_timeout(1000)
    assert page.evaluate("document.getAnimations().filter(a=>a.playState==='running').length")==0
    print("PASS motion begins and settles")
    assert all(not m["overflow"] and not m["bad"] and m["reduced"] for m in report)


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pw:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0))
            port=sock.getsockname()[1]
        url=f"http://127.0.0.1:{port}/"
        env=dict(os.environ,DESK_PORT=str(port),DESK_DB=str(Path(tmp)/"case.sqlite"),DESK_DEMO="1",DESK_TEST_FAILURE="1")
        proc=subprocess.Popen([sys.executable,"app.py"],env=env)
        try:
            for _ in range(100):
                try:
                    with urllib.request.urlopen(url,timeout=.5):break
                except OSError:time.sleep(.1)
            browser=pw.chromium.launch(channel=os.getenv("DESK_BROWSER","chrome"))
            print("Chromium",browser.version)
            page=browser.new_page(viewport={"width":1366,"height":768},reduced_motion="reduce")
            try:exercise(page,url)
            except Exception:
                import traceback
                traceback.print_exc()
                print(page.locator("body").inner_text()[:600])
                page.screenshot(path=out/"last-failure.png",full_page=True,timeout=5000)
                raise
            finally:browser.close()
        finally:
            proc.terminate()
            proc.wait()
    print("PASS",len(report),"layout checks")
