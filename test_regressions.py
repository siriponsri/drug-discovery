import sqlite3
import time
import threading
import pytest

import app
import store
from test_desk import client, setup, cmd, wait, state, post, PROFILE


def test_cookie_names_across_modes(client,monkeypatch,tmp_path):
    setup(client)
    regular=store.DB
    keyed=client.cookies["desk_keyed"]
    monkeypatch.setattr(store,"DB",tmp_path/"second.sqlite")
    monkeypatch.setattr(app,"DEMO",True)
    store.init(True)
    assert client.post("/api/login",json=dict(account="lead",key="")).status_code==200
    assert client.cookies["desk_keyed"]==keyed and client.cookies["desk_demo"]!=keyed
    assert state(client)["profiles"]==[]
    client.post("/api/logout",json={})
    assert "desk_demo" not in client.cookies and client.cookies["desk_keyed"]==keyed
    monkeypatch.setattr(store,"DB",regular)
    monkeypatch.setattr(app,"DEMO",False)
    assert state(client)["profiles"][0]["need"]==PROFILE["need"]


def test_objective_changes_hypotheses_at_fixed_weights(client):
    setup(client)
    for goal in ["access","capacity"]:
        post(client,"profile",**{**PROFILE,"goal":goal})
    profiles=state(client)["profiles"]
    assert len(profiles)==3
    assert len({str(p["ranking"]) for p in profiles})==1
    for i in range(3):
        assert len({p["hypotheses"][i]["proposal"] for p in profiles})==3
        assert len({p["hypotheses"][i]["action"] for p in profiles})==3
    for p in profiles:
        for h,source in zip(p["hypotheses"],p["evidence"]):
            assert h["evidenceValue"]==source[h["evidenceKey"]]
            assert source["locator"] in h["hypothesis"]


def test_demo_store_isolation(client,monkeypatch,tmp_path):
    setup(client)
    with pytest.raises(RuntimeError):
        store.init(True)
    monkeypatch.setattr(store,"DB",tmp_path/"demo.sqlite")
    store.init(True)
    with pytest.raises(RuntimeError):
        store.init(False)
    assert client.get("/api/north-portfolio/state").status_code==401


def test_late_output(client,monkeypatch):
    setup(client)
    cmd(client,"approve")
    monkeypatch.setattr(store,"expired",lambda start,spec:True)
    cmd(client,"submit")
    p=wait(client,"Failed")
    assert p["runs"][0]["message"]=="Deadline exceeded"
    assert "result" not in p


def test_busy_read(client):
    setup(client)
    with store.tx() as db:
        start=time.monotonic()
        assert not store.cancel_pending("north-portfolio")
        assert time.monotonic()-start<1


def test_transient_busy_and_cancel_during_work(client,monkeypatch):
    setup(client)
    cmd(client,"approve")
    claim=store.claim
    publish=store.publish
    calls=[]
    def busy_once():
        if not calls:
            calls.append("busy")
            raise sqlite3.OperationalError("locked")
        return claim()
    def busy_save(*args):
        if "save" not in calls:
            calls.append("save")
            raise sqlite3.OperationalError("busy")
        return publish(*args)
    ready=threading.Event()
    release=threading.Event()
    original=store.subprocess.Popen
    def hold(*args,**kwargs):
        proc=original(*args,**kwargs)
        ready.set()
        release.wait(3)
        return proc
    monkeypatch.setattr(store,"claim",busy_once)
    monkeypatch.setattr(store,"publish",busy_save)
    monkeypatch.setattr(store.subprocess,"Popen",hold)
    cmd(client,"submit")
    assert ready.wait(5)
    cmd(client,"cancel")
    release.set()
    p=wait(client,"Cancelled")
    assert "result" not in p and len(p["runs"])==1 and calls==["busy","save"]
    cmd(client,"retry")
    assert len(wait(client,"Review ready")["runs"])==2
