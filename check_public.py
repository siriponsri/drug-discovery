"""Exercise a static preview or the published, synthetic-only site using real Chrome."""
import json
import sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
from study import digest, calculate
from oracle import reference

base=(sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:8784').rstrip('/')
live=base.startswith('https://')
out=Path('evidence')/('live' if live else 'preview')
out.mkdir(parents=True,exist_ok=True)
checks=[]
errors=[]
requests=[]
widths={1920:1080,1366:850,390:844,320:740}

def screen(page,label,all_sizes=True):
    for w,h in (widths.items() if all_sizes else [(1366,850)]):
        page.set_viewport_size(dict(width=w,height=h))
        page.wait_for_timeout(100)
        page.evaluate("window.scrollTo(0,0)")
        metrics=page.evaluate("""() => ({overflow:document.documentElement.scrollWidth-innerWidth,
          clipped:[...document.querySelectorAll('button,select,h1,h2,h3,p,summary,a,dd')].filter(x=>x.clientWidth && getComputedStyle(x).clipPath==='none' && x.scrollWidth>x.clientWidth+2).map(x=>x.innerText.slice(0,50))})""")
        header=page.locator('header')
        metrics['headerHeight']=header.bounding_box()['height']
        assert metrics['headerHeight']<=155, (label,w,metrics)
        assert not header.locator('button').evaluate_all('buttons=>buttons.some(b=>b.offsetHeight>54)'), (label,w)
        checks.append(dict(label=label,width=w,**metrics))
        if metrics['overflow'] or metrics['clipped']: print('Check layout',checks[-1])
        page.screenshot(path=out/f'{label}-{w}.png',animations='disabled')
    page.set_viewport_size({'width':1366,'height':850})


def exercise(browser):
    ctx=browser.new_context(reduced_motion='reduce',viewport=dict(width=1366,height=850))
    ctx.on('request',lambda r:requests.append((r.method,r.url)))
    page=ctx.new_page()
    page.set_default_timeout(20000)
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('console',lambda m:errors.append(m.text[:240]) if m.type=='error' else None)
    def click(sel):page.locator(sel).first.click()
    def action(a):click('[data-action="'+a+'"]')
    res=page.goto(base+'/manual/')
    assert res.ok
    if live:
        assert "frame-ancestors 'none'" in res.headers['content-security-policy']
        assert res.headers['x-content-type-options']=='nosniff'
    page.wait_for_selector('#days')
    page.keyboard.press('Tab')
    expect(page.locator('.skip')).to_be_focused()
    assert page.locator('.skip').evaluate("el=>el.clientWidth>50")
    screen(page,'guide-th')
    click('#lang')
    page.locator('#days').focus()
    page.keyboard.press('ArrowRight')
    expect(page.locator('#day')).to_contain_text('13')
    page.locator('#days').fill('32')
    expect(page.locator('#leading')).to_contain_text('A')
    screen(page,'guide')
    click('#next')
    click('[data-pick="A"]')
    expect(page.locator('#lesson')).to_contain_text('Portfolio memo A')
    click('#theme')
    screen(page,'evidence')
    page.keyboard.press('ArrowRight')
    click('[data-choice="Hold"]')
    click('#next')
    assert page.locator('#approve').count()==0
    click('#return')
    click('[data-choice="Research more"]')
    click('#next')
    click('#approve')
    click('#edit')
    expect(page.locator('#run')).to_be_disabled()
    click('#approve')
    click('#run')
    expect(page.locator('#lesson')).to_contain_text('Review ready')
    click('#next')
    expect(page.locator('#lesson')).to_contain_text('47,073')
    screen(page,'tutorial-result',False)
    click('#theme')
    click('#next')
    page.wait_for_selector('#profile')
    assert page.locator('#login').count()==0
    assert page.locator('textarea:not([readonly])').count()==0
    print('PASS guide, keyboard, evidence, Hold, changed-plan refusal, worker')
    screen(page,'workspace')
    click('#lang')
    screen(page,'workspace-th')
    click('#lang')
    click('#profile .primary')
    click('#profile .primary')
    click('#profile .primary')
    page.wait_for_selector('.rank')
    expect(page.locator('.rank h3').first).to_contain_text('B.')
    action('edit')
    page.fill('[name=days]','32')
    click('#profile .primary')
    expect(page.locator('.rank h3').first).to_contain_text('A.')
    screen(page,'comparison',False)
    action('page2')
    page.select_option('#decision [name=reason]',index=1)
    click('#decision .primary')
    click('#plan .primary')
    action('approve')
    # Plan change must invalidate prior approval.
    page.locator('summary').filter(has_text='Revise and renew approval').click()
    page.select_option('[name=seconds]','20')
    click('#plan .primary')
    page.wait_for_selector('[data-action=approve]')
    expect(page.locator('main')).to_contain_text('v2 / Pending approval')
    assert page.locator('[data-action=submit]').count()==0
    action('approve')
    page.wait_for_selector('[data-action=submit]')
    # Give two disposable test tabs a copy of the approved synthetic plan.
    # Pause dispatch only in these tabs so cancellation and reload are deterministic.
    approved=page.evaluate('Object.entries(sessionStorage)')
    for case in ('cancel','reload'):
        probe=ctx.new_page()
        probe.set_default_timeout(15000)
        probe.goto(base)
        probe.evaluate("entries=>entries.forEach(([k,v])=>sessionStorage.setItem(k,v))",approved)
        probe.reload()
        probe.wait_for_selector('[data-action=submit]')
        probe.evaluate("() => {window.Worker=class extends Worker {postMessage() {}}}")
        probe.click('[data-action=submit]')
        expect(probe.locator('main [role=status]')).to_have_text('Running')
        assert probe.evaluate("JSON.parse(sessionStorage.getItem('portfolio-visitor-sandbox-v1')).plans.at(-1).state")=='Running'
        if case=='cancel':
            probe.click('[data-action=cancel]')
            expect(probe.locator('main')).to_contain_text('Worker stopped')
        probe.reload()
        probe.wait_for_selector('[data-action=retry]')
        if case=='reload':
            expect(probe.locator('main')).to_contain_text('Process interrupted')
        probe.click('[data-action=retry]')
        probe.wait_for_selector('main [data-action=page4]')
        attempts=probe.evaluate("JSON.parse(sessionStorage.getItem('portfolio-visitor-sandbox-v1')).plans.at(-1).runs.map(r=>r.state)")
        assert attempts==['Cancelled' if case=='cancel' else 'Failed','Review ready']
        probe.close()
        print('PASS interrupted dispatch',case,'and real retry',attempts)
    action('submit')
    page.wait_for_selector('main [data-action=page4]')
    action('page4')
    page.select_option('#accept [name=reason]',index=1)
    click('#accept .primary')
    page.wait_for_selector('text=Reviewed learning')
    page.reload()
    page.wait_for_selector('text=Reviewed learning')
    screen(page,'report')
    with page.expect_download() as info:action('export')
    data=json.loads(info.value.path().read_text(encoding='utf8'))
    p=data['plan']
    assert p['state']=='Accepted' and len(p['runs'])==1
    assert p['approval']['hash']==p['hash']==digest(p['spec'])
    assert digest(p['result'])==p['resultHash']
    assert p['result']['by_day']==reference()
    assert p['result']==calculate(p['spec']['snapshot'])
    print('PASS real Web Worker, reload and JSON parity',p['resultHash'])
    other=browser.new_page()
    other.goto(base)
    other.wait_for_selector('#profile')
    other.locator('[data-action=page4]').first.click()
    assert other.locator('[data-action=export]').count()==0
    other.close()
    tab=ctx.new_page()
    tab.goto(base)
    tab.wait_for_selector('#profile')
    assert tab.evaluate("sessionStorage.getItem('portfolio-visitor-sandbox-v1')")==None
    tab.close()
    page.reload()
    page.wait_for_selector('text=Reviewed learning')
    page.once('dialog',lambda d:d.accept())
    action('logout')
    page.wait_for_selector('#profile')
    assert page.evaluate("sessionStorage.getItem('portfolio-visitor-sandbox-v1')")==None
    unexpected=[(m,u) for m,u in requests if m!='GET' or urlsplit(u).netloc!=urlsplit(base).netloc or '/api/' in u]
    print('PASS second visitor, new tab and reset. Unexpected requests',unexpected,'errors',errors)
    assert not unexpected and not errors
    (out/'layout.json').write_text(json.dumps(checks,indent=2))
    assert all(not x['overflow'] and not x['clipped'] for x in checks)
    print('PASS',len(checks),'layout checks')
    ctx.close()


with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='chrome')
    print('Chrome',browser.version,base)
    try:
        exercise(browser)
    except Exception:
        for ctx in browser.contexts:
            for page in ctx.pages:
                print(errors,page.locator('body').inner_text()[:650])
                page.screenshot(path=out/'error.png')
        raise
    finally:
        browser.close()
