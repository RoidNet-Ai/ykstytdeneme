#!/usr/bin/env python3
"""Audit/send pending Play changes for worked apps only.
Guard: .github/factory_apps.json, com.roidnet.*, exclude client-suspected.
audit: create edit, read tracks, validate, delete edit. No commit.
send:  create edit, drop empty draft releases (no versionCodes) from
       production when a completed release exists, validate, commit with
       changesNotSentForReview=false, read back tracks in a fresh edit.
Secrets from CI env only, never printed. 429 = hard stop.
"""
import argparse, json, os, sys
from pathlib import Path
EXCLUDE={"ttccoatings","wassel.delivery.order","wassel.delivery.order.admin"}
PB="https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
def worked(only):
    data=json.loads(Path(".github/factory_apps.json").read_text())
    apps=[(s,p) for s,p in data.get("apps",[]) if p.startswith("com.roidnet.") and s not in EXCLUDE]
    if only: apps=[a for a in apps if a[0] in only]
    return apps
def session():
    from google.oauth2 import service_account
    from google.auth.transport.requests import AuthorizedSession
    info=json.loads(os.environ["PLAY_SA_JSON"])
    creds=service_account.Credentials.from_service_account_info(info,scopes=["https://www.googleapis.com/auth/androidpublisher"])
    return AuthorizedSession(creds)
def req(s,m,url,body=None):
    try:
        r=s.request(m,url,json=body,timeout=60)
        try: d=r.json() if r.text else {}
        except Exception: d={"raw":r.text[:400]}
        if r.status_code==429:
            print("HARD STOP 429 Play",flush=True); os._exit(2)
        return r.status_code,d
    except Exception as e:
        return 0,{"error":type(e).__name__}
def err(d):
    e=d.get("error",{}) if isinstance(d,dict) else {}
    if isinstance(e,dict): return str(e.get("message") or e)[:300]
    return str(d)[:300]
def tracks(s,pkg,eid):
    st,tr=req(s,"GET",f"{PB}/{pkg}/edits/{eid}/tracks")
    out={}
    for t in tr.get("tracks",[]) if isinstance(tr,dict) else []:
        out[t.get("track")]=[{"status":r.get("status"),"name":r.get("name"),"versionCodes":r.get("versionCodes") or [],"notes":sorted(x.get("language") for x in r.get("releaseNotes",[])),"releaseNotes":r.get("releaseNotes",[])} for r in t.get("releases",[])]
    return st,out
def one(s,slug,pkg,mode):
    o={"slug":slug,"package":pkg}
    st,ed=req(s,"POST",f"{PB}/{pkg}/edits",{})
    if st>=400 or "id" not in ed:
        o.update(exists=False,status=st,error=err(ed)); return o
    eid=ed["id"]; o["exists"]=True
    st,tr=tracks(s,pkg,eid); o["tracks"]=tr
    prod=tr.get("production",[])
    o["prod"]=[f"{r['status']}:{r['name']}:{','.join(map(str,r['versionCodes']))}" for r in prod]
    if mode=="send":
        completed=[r for r in prod if r["status"] in ("completed","inProgress","halted")]
        empty_drafts=[r for r in prod if r["status"]=="draft" and not r["versionCodes"]]
        drafts=[r for r in prod if r["status"]=="draft" and r["versionCodes"]]
        if drafts:
            # promote newest draft to completed, drop older completed + empty drafts
            d=max(drafts,key=lambda r:max(int(c) for c in r["versionCodes"]))
            rel={"status":"completed","name":d["name"],"versionCodes":[str(c) for c in d["versionCodes"]],"releaseNotes":d.get("releaseNotes",[])}
            st2,d2=req(s,"PUT",f"{PB}/{pkg}/edits/{eid}/tracks/production",{"track":"production","releases":[rel]})
            o["promote_draft"]={"status":st2,"error":err(d2) if st2>=400 else "","release":rel}
        elif completed and empty_drafts:
            keep=[r for r in prod if not (r["status"]=="draft" and not r["versionCodes"])]
            body={"track":"production","releases":[{"status":r["status"],"name":r["name"],"versionCodes":[str(c) for c in r["versionCodes"]],"releaseNotes":r.get("releaseNotes",[])} for r in keep]}
            st2,d2=req(s,"PUT",f"{PB}/{pkg}/edits/{eid}/tracks/production",body)
            o["drop_empty_draft"]={"status":st2,"error":err(d2) if st2>=400 else ""}
    st,vd=req(s,"POST",f"{PB}/{pkg}/edits/{eid}:validate",{})
    o["validate"]=st
    if st>=400: o["validate_error"]=err(vd)
    if mode=="send" and st<400:
        st,cd=req(s,"POST",f"{PB}/{pkg}/edits/{eid}:commit?changesNotSentForReview=false",{})
        o["commit"]=st
        if st>=400:
            o["commit_error"]=err(cd); req(s,"DELETE",f"{PB}/{pkg}/edits/{eid}")
        else:
            st2,ed2=req(s,"POST",f"{PB}/{pkg}/edits",{})
            if st2<400 and "id" in ed2:
                _,tr2=tracks(s,pkg,ed2["id"])
                o["readback_prod"]=[f"{r['status']}:{r['name']}:{','.join(map(str,r['versionCodes']))}" for r in tr2.get("production",[])]
                req(s,"DELETE",f"{PB}/{pkg}/edits/{ed2['id']}")
    else:
        req(s,"DELETE",f"{PB}/{pkg}/edits/{eid}")
    return o
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--mode",choices=["audit","send"],default="audit")
    ap.add_argument("--slugs",default="")
    a=ap.parse_args()
    only={x.strip() for x in a.slugs.split(",") if x.strip()}
    s=session(); results=[]
    for slug,pkg in worked(only):
        r=one(s,slug,pkg,a.mode); results.append(r)
        print(json.dumps(r,ensure_ascii=False),flush=True)
    ex=[r for r in results if r.get("exists")]
    print("SUMMARY",json.dumps({
        "total":len(results),"exists":len(ex),
        "validate_ok":sum(1 for r in ex if r.get("validate",999)<400),
        "validate_fail":[r["slug"] for r in ex if r.get("validate",0)>=400],
        "commit_ok":sum(1 for r in ex if r.get("commit",999)<400),
        "commit_fail":[r["slug"] for r in ex if r.get("commit",0)>=400],
        "draft_prod":[r["slug"] for r in ex if any(x.startswith("draft") for x in r.get("prod",[]))],
        "empty_prod":[r["slug"] for r in ex if not r.get("prod")],
    },ensure_ascii=False),flush=True)
if __name__=="__main__": main()
