"""Loopback research workspace. Run one instance per database."""
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal
import hashlib
import json
import os
import secrets
import threading
import time
import uuid

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

import store
from store import ROOT, ACTIVE, tx, load, save, event, now
from study import sources, compare, digest, VERSION

ACCOUNTS={"lead":("north","portfolio","Lead"),"reader":("north","portfolio","Reader"),
          "south":("south","portfolio","Lead"),"other":("north","archive","Lead")}
KEYS=Path(os.getenv("LOCALAPPDATA",Path.home()))/"PortfolioDesk"/"access.json"
DEMO=os.getenv("DESK_DEMO")=="1"


@asynccontextmanager
async def lifespan(app):
    if DEMO and ("DESK_DB" not in os.environ or store.DB.resolve()==(ROOT/".local"/"desk.sqlite").resolve()):
        raise RuntimeError("Set a separate disposable DESK_DB for demo mode")
    store.init(DEMO)
    if not DEMO and not KEYS.exists():
        KEYS.parent.mkdir(exist_ok=True,parents=True)
        with KEYS.open("x") as f:
            json.dump({a:secrets.token_urlsafe(32) for a in ACCOUNTS},f,indent=2)
    stop=threading.Event()
    worker=threading.Thread(target=store.work,args=(stop,DEMO and os.getenv("DESK_TEST_FAILURE")=="1"),daemon=True)
    worker.start()
    try:
        yield
    finally:
        stop.set()
        worker.join(25)


app=FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1","localhost"])


@app.middleware("http")
async def guard(req:Request,call_next):
    if req.method=="POST":
        if (req.headers.get("origin")!=str(req.base_url).rstrip("/")
            or req.headers.get("content-type","").split(";")[0]!="application/json"):
            return JSONResponse({"detail":"Origin or content type denied"},403)
        length=req.headers.get("content-length","")
        if not length.isdecimal() or len(length)>5 or int(length)>12000:
            return JSONResponse({"detail":"Invalid size"},413)
    res=await call_next(req)
    res.headers.update({"Cache-Control":"no-store","X-Content-Type-Options":"nosniff",
      "Content-Security-Policy":"default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
      "Referrer-Policy":"no-referrer"})
    return res


@app.exception_handler(RequestValidationError)
async def invalid(req,exc):
    return JSONResponse({"detail":"Check the required fields and ranges"},422)


class Input(BaseModel):
    model_config=ConfigDict(strict=True,extra="forbid",str_strip_whitespace=True)


class Login(Input):
    account:Literal["lead","reader","other","south"]
    key:str=Field(max_length=100)


class Change(Input):
    revision:int=Field(ge=0)


OBJECTIVES={
    "portfolio": [
        ("Extend the existing portfolio", "Compare the proposed extension against the current mandate", "fit"),
        ("Review a partner opportunity", "Evaluate partner records as an alternative to internal development", "readiness"),
        ("Revisit an archived candidate", "Check whether earlier work can answer the brief within capacity", "days")],
    "access": [
        ("Resolve conflicting rights accounts", "Map the two incompatible accounts before relying on the extension", "coverage"),
        ("Request a partner data agreement", "Ask the partner for documented access to the indexed files", "readiness"),
        ("Trace missing ownership records", "Identify archive custodians who can substantiate missing periods", "coverage")],
    "capacity": [
        ("Phase the extension review", "Separate a short feasibility screen from the full extension review", "days"),
        ("Share the partner review", "Identify records the partner could check before handoff", "days"),
        ("Start with the archive", "Use the shortest initial screen to reserve time for unresolved cases", "days")]
}


class Profile(Change):
    goal:Literal["portfolio","access","capacity"]
    need:str=Field(min_length=3,max_length=300)
    beneficiary:str=Field(min_length=2,max_length=120)
    fact:str=Field(min_length=2,max_length=300)
    disputed:str=Field(min_length=2,max_length=300)
    unknown:str=Field(min_length=2,max_length=300)
    days:int=Field(ge=0,le=40)
    fit:int=Field(ge=0,le=50)
    ready:int=Field(ge=0,le=50)
    confirm:bool


class Note(Change):
    reason:str=Field(min_length=3,max_length=600)


class Decision(Note):
    choice:Literal["A","B","C"]
    disposition:Literal["Go","Research more","Hold","Stop"]


class Plan(Change):
    seconds:int=Field(ge=10,le=20)


class Command(Change):
    version:int=Field(gt=0)
    hash:str=Field(pattern=r"^[a-f0-9]{64}$")
    action:Literal["approve","submit","cancel","retry","accept","revise"]
    reason:str=Field(default="",max_length=600)


def require(condition,msg="Action not available",status=409):
    if not condition:
        raise HTTPException(status,msg)


def cookie_name():
    return "desk_demo" if DEMO else "desk_keyed"


def token(req):
    return hashlib.sha256(req.cookies.get(cookie_name(),"").encode()).hexdigest()


def identity(db,req):
    user=db.execute("SELECT account FROM sessions WHERE token=? AND expires>?",(token(req),time.time())).fetchone()
    require(user,"Sign in to continue",401)
    org,project,role=ACCOUNTS[user[0]]
    return dict(actor=user[0],scope=org+"-"+project,role=role)


@app.get("/api/session")
def session(req:Request):
    with tx() as db:
        try:
            return identity(db,req)
        except HTTPException:
            return dict(demo=DEMO)


@app.post("/api/login")
def login(x:Login,req:Request,res:Response):
    if not DEMO:
        require(secrets.compare_digest(x.key.encode(),json.loads(KEYS.read_text())[x.account].encode()),"Invalid access key",403)
    raw=secrets.token_urlsafe(32)
    with tx() as db:
        db.execute("DELETE FROM sessions WHERE expires<=? OR token=?",(time.time(),token(req)))
        db.execute("INSERT INTO sessions VALUES (?,?,?)",(hashlib.sha256(raw.encode()).hexdigest(),x.account,time.time()+28800))
    res.set_cookie(cookie_name(),raw,httponly=True,samesite="strict",max_age=28800)
    return {"ok":True}


@app.post("/api/logout")
def logout(req:Request,res:Response):
    with tx() as db:
        db.execute("DELETE FROM sessions WHERE token=?",(token(req),))
    res.delete_cookie(cookie_name())
    return {"ok":True}


def context(db,req,scope,change=None):
    who=identity(db,req)
    require(who["scope"]==scope,"Project denied",403)
    s=load(db,scope)
    if change:
        require(who["role"]=="Lead","Read only",403)
        require(s["revision"]==change.revision,"Record changed. Reload and check the latest version.")
    return who["actor"],s


@app.get("/api/{scope}/state")
def state(scope:str,req:Request):
    with tx() as db:
        _,s=context(db,req,scope)
    return dict(**s,sources=s["profiles"][-1]["evidence"] if s["profiles"] else sources(),tool=VERSION)


def idle(s):
    if s["plans"]:
        p=s["plans"][-1]
        require(p["state"] not in ACTIVE,"Wait for the worker to stop")
        if p["state"] in ("Pending approval","Approved","Failed","Cancelled","Review ready"):
            p["state"]="Superseded"
            event(s,"System","Superseded",plan=p["version"])


def commit(db,scope,s):
    save(db,scope,s)
    return {"revision":s["revision"]}


@app.post("/api/{scope}/profile")
def profile(scope:str,x:Profile,req:Request):
    with tx() as db:
        actor,s=context(db,req,scope,x)
        require(x.confirm,"Confirmation required",422)
        idle(s)
        p=x.model_dump(exclude={"revision","confirm"})
        p.update(version=len(s["profiles"])+1,actor=actor,at=now())
        rows=sources()
        options=[]
        for row in rows:
            gap=max(0,row["days"]-p["days"])
            title,action,criterion=OBJECTIVES[p["goal"]][len(options)]
            options.append(dict(id=row["id"],objective=p["need"],beneficiary=p["beneficiary"],
                proposal=title,action=action,evidenceKey=criterion,evidenceValue=row[criterion],
                hypothesis=f'{action} for {p["beneficiary"]}. Check {criterion} ({row[criterion]}) in {row["locator"]}.',
                constraint=p["disputed"] if row["id"]=="A" else p["unknown"] if row["id"]=="B" else p["fact"],
                nextStep=(f"Find {gap} additional analyst days. " if gap else "")+row["gap"]))
        s["profiles"].append(dict(**p,ranking=compare(rows,p),evidence=rows,hypotheses=options))
        event(s,actor,"Profile confirmed",profile=p["version"])
        return commit(db,scope,s)


@app.post("/api/{scope}/decision")
def decision(scope:str,x:Decision,req:Request):
    with tx() as db:
        actor,s=context(db,req,scope,x)
        require(s["profiles"])
        idle(s)
        require(s["profiles"][-1]["evidence"]==sources(),"Confirm the updated evidence first")
        d=dict(**x.model_dump(exclude={"revision"}),version=len(s["decisions"])+1,
               profile=s["profiles"][-1]["version"],actor=actor,at=now(),sources=sources())
        s["decisions"].append(d)
        event(s,actor,x.disposition,decision=d["version"],choice=x.choice)
        return commit(db,scope,s)


@app.post("/api/{scope}/plan")
def plan(scope:str,x:Plan,req:Request):
    with tx() as db:
        actor,s=context(db,req,scope,x)
        require(x.seconds in (10,20),"Unsupported time limit",422)
        require(s["decisions"])
        d=s["decisions"][-1]
        p=s["profiles"][-1]
        require(d["profile"]==p["version"] and d["disposition"] in ("Go","Research more"))
        require(d["sources"]==sources(),"Revisit the evidence")
        idle(s)
        version=len(s["plans"])+1
        spec=dict(version=version,scope=scope,snapshot=dict(profile=p,decision=d,sources=d["sources"]),
            tool=VERSION,objective="Check rank sensitivity to capacity and priorities",
            steps=[dict(type="validate",depends=[]),dict(type="enumerate",depends=["validate"]),
                   dict(type="verify",depends=["enumerate"])],limit=106641,seconds=x.seconds,spend=0,
            attempts=2,permissions=["Local calculation","Save project result"],artifact="Rank counts and fixed-weight day sweep",
            stop="Cancel, time limit, changed input or invalid output",acceptance="41 rows of 2601 cases and a matching baseline")
        s["plans"].append(dict(version=version,spec=spec,hash=digest(spec),state="Pending approval",
                              actor=actor,created=now(),runs=[]))
        event(s,actor,"Plan saved",plan=version)
        return commit(db,scope,s)


@app.post("/api/{scope}/command")
def command(scope:str,x:Command,req:Request):
    with tx() as db:
        actor,s=context(db,req,scope,x)
        require(s["plans"])
        p=s["plans"][-1]
        require(x.version==p["version"] and x.hash==p["hash"]==digest(p["spec"]),"Plan changed")
        a=x.action
        st=p["state"]
        if a=="approve":
            require(st=="Pending approval")
            p.update(approval=dict(hash=x.hash,actor=actor,at=now()),state="Approved")
        elif a=="revise":
            require(st in ("Pending approval","Approved","Review ready") and len(x.reason)>=3)
            p.update(state="Revision required",reason=x.reason)
        elif a in ("submit","retry"):
            require(st=="Approved" if a=="submit" else st in ("Failed","Cancelled"))
            require(p["approval"]["hash"]==x.hash and len(p["runs"])<p["spec"]["attempts"])
            p["runs"].append(dict(id=uuid.uuid4().hex,queued=now(),actor=actor,state="Queued"))
            p["state"]="Queued"
        elif a=="cancel":
            require(st in ("Queued","Running"))
            p["state"]="Cancel requested"
        elif a=="accept":
            require(st=="Review ready" and len(x.reason)>=3 and digest(p["result"])==p["resultHash"])
            p["state"]="Accepted"
            s["learning"].append(dict(plan=x.version,actor=actor,at=now(),note=x.reason,resultHash=p["resultHash"]))
        event(s,actor,p["state"],plan=x.version)
        return commit(db,scope,s)


@app.get("/")
def index():
    return FileResponse(ROOT/"ui"/"index.html")


@app.get("/manual/")
def manual():
    return FileResponse(ROOT/"ui"/"manual.html")


@app.get("/ui/fixtures.json")
def fixtures():
    from oracle import reference
    return dict(sources=sources(), objectives=OBJECTIVES, reference=reference())


@app.get("/ui/{asset}")
def resource(asset:str):
    require(asset in ("desk.js","desk.css","theme.css","illustration.svg","manual.js","manual.css","calculate.js"),"Not found",404)
    return FileResponse(ROOT/"ui"/asset)


if __name__=="__main__":
    import uvicorn
    uvicorn.run(app,host="127.0.0.1",port=int(os.getenv("DESK_PORT","8765")),access_log=False)
