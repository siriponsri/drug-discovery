"""Build an allowlisted static release. No runtime configuration or database is copied."""
import json
from pathlib import Path
from app import OBJECTIVES
from study import sources
from oracle import reference

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'dist'
ASSETS = ('desk.js','desk.css','theme.css','illustration.svg','manual.js','manual.css','sandbox.js','calculate.js')

def build():
    files = {'ui/'+name:(ROOT/'ui'/name).read_bytes() for name in ASSETS}
    for src,target in [('index.html','index.html'),('manual.html','manual/index.html')]:
        html=(ROOT/'ui'/src).read_text(encoding='utf8')
        assert '<html lang="th">' in html
        files[target]=html.replace('<html lang="th">','<html lang="th" data-mode="visitor">').encode()
    files['ui/fixtures.json']=json.dumps(dict(sources=sources(),objectives=OBJECTIVES,reference=reference()),ensure_ascii=False).encode()
    files['404.html']=b'<!doctype html><html lang="en"><title>Page unavailable</title><h1>Page unavailable</h1><a href="/">Open Portfolio Desk</a></html>'
    files['_headers']=b"""/*
  Content-Security-Policy: default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; worker-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'
  X-Content-Type-Options: nosniff
  X-Frame-Options: DENY
  Referrer-Policy: no-referrer
  Cross-Origin-Opener-Policy: same-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=()
  Cache-Control: no-cache
"""
    if OUT.resolve()!=OUT or any(p.resolve()!=p or (p.is_file() and p.relative_to(OUT).as_posix() not in files) for p in OUT.rglob('*')):
        raise RuntimeError("Unexpected file or linked path in output directory")
    for name,data in files.items():
        dest=OUT/name
        dest.parent.mkdir(exist_ok=True,parents=True)
        dest.write_bytes(data)
    print('Static release',len(files),'files',sum(map(len,files.values())),'bytes')

if __name__=='__main__':
    build()
