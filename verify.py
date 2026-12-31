"""Local build, provenance and screenshot review sheets."""
from pathlib import Path
import compileall
import hashlib
import json
import subprocess
from xml.etree import ElementTree as ET
from playwright.sync_api import sync_playwright

out=Path("evidence")
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

for f in Path('.').glob('*.py'):
    assert compileall.compile_file(f,quiet=1)
for script in Path("ui").glob("*.js"):
    subprocess.run(["node","--check",str(script)],check=True)
ET.parse("ui/illustration.svg")
manifest=json.loads(Path('directions/MANIFEST.json').read_text())['files'] if Path('directions/MANIFEST.json').exists() else []
for item in manifest:
    p=Path("directions")/item["path"]
    assert sha(p)==item["sha256"] and p.stat().st_size==item["bytes"]
if manifest: assert len(manifest)==16
print('PASS build syntax. Local planning entries checked',len(manifest))
files=sorted([p for d in (Path("."),Path("ui")) for p in d.iterdir() if p.suffix in [".py",".svg",".css",".html",".js",".txt"]])
(out/"source.json").write_text(json.dumps({str(f):sha(f) for f in files},indent=2))

def lum(value):
    rgb=[int(value[i:i+2],16)/255 for i in (0,2,4)]
    return sum(w*(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4) for w,v in zip((.2126,.7152,.0722),rgb))
def check(a,b):
    x,y=sorted((lum(a),lum(b)))
    ratio=(y+.05)/(x+.05)
    print(a,b,round(ratio,2))
    assert ratio>=4.5
for ink,soft,link,bg,panel,tint,primary in [
    ("202637","4a556a","46529c","f8f9fb","ffffff","e9ecfb","515eaa"),
    ("eef2fa","bcc8db","bdc6ff","11161e","1c2634","2c3653","aebaff")]:
    for fg in (ink,soft,link):
        for surface in (bg,panel,tint):
            check(fg,surface)
    check(primary,panel)
for fg in ("cad2e3","d7b29c","f8f9fc","ccd4e4"):
    check(fg,"141c29")
print("PASS 24 text token pairs")
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel="chrome")
    page=browser.new_page(viewport={"width":1500,"height":800})
    for group,names in [("desktop",["access","discover","evaluate","decide","approval","dossier"]),
                       ("mobile",["access","discover","evaluate","decide","approval","dossier"]),
                       ("dark",["access-dark","evaluate-dark","dossier-dark"]),
                       ("states",["loading","failure","mission","empty","english"])]:
        widths={"desktop":[1920,1366],"mobile":[390,320],"dark":[1920,1366,390,320],"states":[1366]}[group]
        n=6 if group!="states" else 5
        items=[f"{name}-{w}" for w in widths for name in names]
        html='<style>body{margin:0;display:grid;grid-template-columns:repeat('+str(n)+',1fr);background:#ccc;gap:5px;font:16px Arial}img{width:100%;max-height:680px;object-fit:contain;object-position:top}</style>'+''.join(f'<div>{k}<img src="{k}.png"></div>' for k in items)
        index=out/"review.html"
        index.write_text(html)
        page.goto(index.resolve().as_uri())
        assert page.evaluate("Array.from(document.images).every(i=>i.naturalWidth>0)")
        page.screenshot(path=out/(group+".png"),full_page=True)
    browser.close()
print("PASS review sheets")
