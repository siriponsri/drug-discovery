import json
import time
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient
import pytest

import app
import store
import study
from oracle import reference

ORIGIN="http://127.0.0.1"
BASE="/api/north-portfolio/"
PROFILE=dict(goal="portfolio",need="Choose review",beneficiary="lead",fact="One team",disputed="Rights scope",unknown="Partner access",days=12,fit=40,ready=30,confirm=True)


@pytest.fixture()
def client(tmp_path,monkeypatch):
    monkeypatch.setattr(store,"DB",tmp_path/"case.sqlite")
    monkeypatch.setattr(app,"DEMO",False)
    monkeypatch.setattr(app,"KEYS",tmp_path/"local.json")
    with TestClient(app.app,base_url=ORIGIN,headers={"origin":ORIGIN}) as c:
        yield c


def login(c,a="lead"):
    key=json.loads(app.KEYS.read_text())[a]
    assert c.post("/api/login",json=dict(account=a,key=key)).status_code==200


def state(c):
    return c.get(BASE+"state").json()


def post(c,path,code=200,**data):
    data.setdefault("revision",state(c)["revision"])
    r=c.post(BASE+path,json=data)
    assert r.status_code==code,(r.text,code)


def cmd(c,a,code=200,p=None,**kw):
    p=p or state(c)["plans"][-1]
    post(c,"command",code,action=a,version=p["version"],hash=p["hash"],**kw)


def setup(c):
    login(c)
    post(c,"profile",**PROFILE)
    post(c,"decision",choice="B",disposition="Go",reason="Initial review")
    post(c,"plan",seconds=10)


def test_session_and_scope(client):
    c=client
    assert c.get(BASE+"state").status_code==401
    assert c.post("/api/login",json={"account":"lead","key":"wrong"}).status_code==403
    setup(c)
    assert c.post(BASE+"plan",json={},headers={"origin":"https://unrelated.invalid"}).status_code==403
    for role in ["other","south"]:
        login(c,role)
        assert c.get(BASE+"state").status_code==403
        assert c.post(BASE+"profile",json=dict(revision=0,**PROFILE)).status_code==403
        assert not c.get("/api/"+app.ACCOUNTS[role][0]+"-"+app.ACCOUNTS[role][1]+"/state").json()["profiles"]
    login(c,"reader")
    assert state(c)["profiles"]
    post(c,"profile",403,**PROFILE)
    cmd(c,"approve",403)
    c.post("/api/logout",json={})
    assert c.get(BASE+"state").status_code==401


def test_policy(client):
    c=client
    setup(c)
    cmd(c,"submit",409)
    post(c,"profile",422,**{**PROFILE,"days":41})
    post(c,"profile",422,**{**PROFILE,"confirm":False})
    post(c,"plan",422,seconds=10,spend=999)
    post(c,"plan",422,seconds=11)
    cmd(c,"approve")
    before=state(c)["plans"][-1]
    post(c,"plan",seconds=20)
    cmd(c,"submit",409,p=before)
    cmd(c,"submit",409)
    cmd(c,"approve")
    post(c,"profile",**{**PROFILE,"days":32})
    cmd(c,"submit",409)
    post(c,"plan",409,seconds=10)
    for disposition in ("Hold","Stop"):
        post(c,"decision",choice="C",disposition=disposition,reason="Evidence gap")
        post(c,"plan",409,seconds=10)
    assert state(c)["profiles"][0]["evidence"]==study.sources()
    assert "20 additional" in state(c)["profiles"][0]["hypotheses"][0]["nextStep"]
    assert "additional" not in state(c)["profiles"][1]["hypotheses"][0]["nextStep"]
    assert [p["ranking"][0]["id"] for p in state(c)["profiles"]]==["B","A"]


def wait(c,status):
    for _ in range(200):
        p=state(c)["plans"][-1]
        if p["state"]==status:
            return p
        time.sleep(.05)
    pytest.fail(str(p["runs"]))


def test_duplicate_approval_and_result(client):
    c=client
    setup(c)
    cmd(c,"approve")
    s=state(c)
    p=s["plans"][-1]
    def send(_):
        return c.post(BASE+"command",json=dict(revision=s["revision"],action="submit",version=1,hash=p["hash"])).status_code
    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(send,range(2)))==[200,409]
    p=wait(c,"Review ready")
    assert len(p["runs"])==1
    assert p["result"]["by_day"]==reference()
    assert p["resultHash"]==study.digest(p["result"])
    cmd(c,"submit",409)
    cmd(c,"retry",409)
    cmd(c,"accept",reason="Revisit rights")
    cmd(c,"accept",409,reason="Duplicate")
    assert len(state(c)["learning"])==1


def test_cancel_and_cap(client):
    c=client
    setup(c)
    cmd(c,"approve")
    for a in ["submit","retry"]:
        cmd(c,a)
        for _ in range(3):
            s=state(c)
            r=c.post(BASE+"command",json=dict(revision=s["revision"],action="cancel",version=1,hash=s["plans"][-1]["hash"]))
            if r.status_code==200:
                break
        assert "result" not in wait(c,"Cancelled")
    cmd(c,"retry",409)
    assert len(state(c)["plans"][-1]["runs"])==2


def test_interruption_and_recovery(client,monkeypatch):
    c=client
    monkeypatch.setattr(store,"claim",lambda:None)
    setup(c)
    cmd(c,"approve")
    cmd(c,"submit")
    store.init()
    assert wait(c,"Failed")["runs"][0]["message"]=="Process interrupted"
    cmd(c,"retry")
    cmd(c,"retry",409)
    store.init()
    cmd(c,"retry",409)


def test_invalid_output_and_ties():
    snap=dict(profile=PROFILE,sources=study.sources())
    result=study.calculate(snap)
    assert result["totals"]==[25236,47073,34176,156]
    assert store.validate(result,snap)
    result["by_day"][0][1]-=1
    result["totals"][1]-=1
    result["totals"][0]+=1
    result["by_day"][0][0]+=1
    assert not store.validate(result,snap)
    assert not store.validate({},snap)
    assert study.compare(study.sources(),dict(days=40,fit=0,ready=0))==[dict(id=i,score=100) for i in "ABC"]
