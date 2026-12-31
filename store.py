"""Single-host serialized project updates and worker lifecycle."""
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import threading
import time
import uuid
from oracle import reference
from study import VERSION, compare, digest, sources

ROOT = Path(__file__).resolve().parent
DB = Path(os.getenv("DESK_DB", ROOT/".local"/"desk.sqlite"))
ACTIVE = {"Queued","Running","Cancel requested"}


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def event(s,actor,action,**meta):
    s["events"].append(dict(at=now(), actor=actor, action=action, **meta))


@contextmanager
def tx():
    db = sqlite3.connect(DB,timeout=8)
    try:
        with db:
            db.execute("BEGIN IMMEDIATE")
            yield db
    finally:
        db.close()


def load(db, key):
    row=db.execute("SELECT body FROM projects WHERE id=?", (key,)).fetchone()
    if row:
        return json.loads(row[0])
    return dict(revision=0, profiles=[], decisions=[], plans=[], events=[], learning=[])


def save(db,key,s):
    s["revision"]+=1
    db.execute("INSERT OR REPLACE INTO projects VALUES (?,?)",(key,json.dumps(s)))


def init(demo=False):
    DB.parent.mkdir(parents=True,exist_ok=True)
    with tx() as db:
        mode="demo" if demo else "keyed"
        existing=db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        if demo and existing and ("workspace_mode",) not in existing:
            raise RuntimeError("Demo needs a dedicated new database")
        db.execute("CREATE TABLE IF NOT EXISTS workspace_mode(kind TEXT PRIMARY KEY)")
        recorded=db.execute("SELECT kind FROM workspace_mode").fetchone()
        if recorded and recorded[0]!=mode:
            raise RuntimeError("Database mode mismatch")
        if not recorded:
            db.execute("INSERT INTO workspace_mode VALUES (?)",(mode,))
        db.execute("CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY,body TEXT NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,account TEXT,expires INTEGER)")
        for key,body in db.execute("SELECT id,body FROM projects").fetchall():
            s=json.loads(body)
            if s["plans"] and s["plans"][-1]["state"] in ACTIVE:
                p=s["plans"][-1]
                finish(s,p,"Cancelled" if p["state"]=="Cancel requested" else "Failed","Process interrupted")
                save(db,key,s)


def finish(s,p,state,reason):
    run=p["runs"][-1]
    run.update(state=state,ended=now(),message=reason)
    p["state"]=state
    event(s,"Worker",state,plan=p["version"],run=run["id"],reason=reason)


def validate(data,snap):
    assert_keys={"baseline","totals","sweep","scenarios","by_day"}
    if not isinstance(data,dict) or set(data)!=assert_keys:
        return False
    days=data["by_day"]
    return (data["scenarios"]==106641 and len(days)==41
        and all(len(x)==4 and all(type(i)==int and i>=0 for i in x) and sum(x)==2601 for x in days)
        and days==reference()
        and data["totals"]==list(map(sum,zip(*days)))
        and data["baseline"]==compare(snap["sources"],snap["profile"])
        and data["sweep"]==[compare(snap["sources"],{**snap["profile"],"days":d}) for d in range(41)])


def claim():
    with tx() as db:
        for key,body in db.execute("SELECT id,body FROM projects ORDER BY id"):
            s=json.loads(body)
            if not s["plans"]:
                continue
            p=s["plans"][-1]
            if p["state"]=="Cancel requested":
                finish(s,p,"Cancelled","Stopped before dispatch")
                save(db,key,s)
                continue
            if p["state"]!="Queued":
                continue
            spec=p["spec"]
            if (p["approval"]["hash"]!=digest(spec) or spec["tool"]!=VERSION
                or spec["snapshot"]["sources"]!=sources() or spec["limit"]!=106641
                or spec["seconds"] not in (10,20) or spec["spend"]!=0):
                finish(s,p,"Failed","Input or authorization mismatch")
                save(db,key,s)
                continue
            run=p["runs"][-1]
            p["state"]="Running"
            run.update(state="Running",started=now(),python=sys.version.split()[0])
            event(s,"Worker","Running",plan=p["version"],run=run["id"])
            save(db,key,s)
            return key,run["id"],spec


def expired(start,spec):
    return time.monotonic()-start>=spec["seconds"]


def cancel_pending(key):
    db=sqlite3.connect(DB,timeout=0)
    try:
        return load(db,key)["plans"][-1]["state"]=="Cancel requested"
    except sqlite3.OperationalError:
        return False
    finally:
        db.close()


def execute(job,stop,fail_first=False):
    key,rid,spec=job
    proc=None
    start=time.monotonic()
    state,reason="Failed","Worker error"
    result=None
    try:
        proc=subprocess.Popen([sys.executable,"-I",str(ROOT/"study.py")],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
            env={k:os.environ[k] for k in ("SYSTEMROOT","WINDIR","TEMP","TMP") if k in os.environ})
        minimal={k:spec["snapshot"]["profile"][k] for k in ("days","fit","ready")}
        payload=json.dumps(dict(tool=VERSION,snapshot=dict(profile=minimal,sources=sources()))).encode()
        if fail_first:
            payload=b"{}"
        while True:
            try:
                out,_=proc.communicate(payload, timeout=.05)
                if expired(start,spec):
                    reason="Deadline exceeded"
                elif proc.returncode==0 and len(out)<=50000:
                    result=json.loads(out)
                    if validate(result,spec["snapshot"]):
                        state,reason="Review ready","Output checks passed"
                    else:
                        reason="Invalid artifact"
                break
            except subprocess.TimeoutExpired:
                payload=None
                cancelled=cancel_pending(key)
                if cancelled or stop.is_set() or time.monotonic()-start>spec["seconds"]:
                    reason="Stopped" if cancelled else "Interrupted or timed out"
                    break
    except (OSError,ValueError,TypeError,KeyError):
        reason="Worker or output error"
    finally:
        if proc and proc.poll() is None:
            proc.kill()
            proc.communicate()
    while True:
        try:
            publish(key,rid,spec,start,state,reason,result,proc)
            break
        except sqlite3.OperationalError:
            if stop.wait(.08):
                break


def publish(key,rid,spec,start,state,reason,result,proc):
    with tx() as db:
        s=load(db,key)
        p=s["plans"][-1]
        if p["runs"][-1]["id"]!=rid or p["state"] not in ACTIVE:
            return
        if expired(start,spec):
            state,reason="Failed","Deadline exceeded"
        if p["state"]=="Cancel requested":
            state,reason="Cancelled","Worker stopped"
        if state=="Review ready":
            p.update(result=result,resultHash=digest(result))
        p["runs"][-1].update(elapsedMs=round(1000*(time.monotonic()-start)),exitCode=proc.returncode if proc else None)
        finish(s,p,state,reason)
        save(db,key,s)


def work(stop,fail_once=False):
    while not stop.wait(.18):
        try:
            job=claim()
        except sqlite3.OperationalError:
            continue
        if job:
            execute(job,stop,fail_once)
            fail_once=False
