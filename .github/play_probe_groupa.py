#!/usr/bin/env python3
"""Guarded Play in-review probe for anxietytoolkit + pelvicfloortrainer.
Harmless production release-name format change in a fresh edit, validate,
commit changesNotSentForReview=false + ERROR_IF_IN_REVIEW.
In review -> commit refused, edit deleted, review untouched (proof sent).
Not in review -> commit sends production for review now."""
import json, os
from google.oauth2 import service_account
from google.auth.transport.requests import AuthorizedSession
APPS=[("anxietytoolkit","com.roidnet.anxietytoolkit"),("pelvicfloortrainer","com.roidnet.pelvicfloortrainer")]
PB="https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
info=json.loads(os.environ["PLAY_SA_JSON"])
creds=service_account.Credentials.from_service_account_info(info,scopes=["https://www.googleapis.com/auth/androidpublisher"])
s=AuthorizedSession(creds)
def req(method,url,body=None,params=None):
    r=s.request(method,url,json=body,params=params,timeout=60)
    try: d=r.json() if r.text else {}
    except Exception: d={"raw":r.text[:400]}
    return r.status_code,d,r.text
for slug,pkg in APPS:
    out={"slug":slug,"package":pkg}
    st,ed,_=req("POST",f"{PB}/{pkg}/edits",{})
    eid=ed.get("id"); out["edit_status"]=st
    if not eid:
        out["verdict"]="edit-create-failed"; print("RESULT",json.dumps(out),flush=True); continue
    st,tr,_=req("GET",f"{PB}/{pkg}/edits/{eid}/tracks/production")
    rels=tr.get("releases") or []
    out["production_before"]=[{k:r.get(k) for k in ("status","name","versionCodes")} for r in rels]
    out["release_notes"]=[(n.get("language"),len(n.get("text") or "")) for r in rels for n in r.get("releaseNotes",[])]
    if not rels or rels[0].get("status") not in ("draft",):
        out["verdict"]="not-draft-nothing-done"; req("DELETE",f"{PB}/{pkg}/edits/{eid}")
        print("RESULT",json.dumps(out),flush=True); continue
    if not out["release_notes"] or any(c==0 for _,c in out["release_notes"]):
        out["verdict"]="no-release-notes-not-sent"; req("DELETE",f"{PB}/{pkg}/edits/{eid}")
        print("RESULT",json.dumps(out),flush=True); continue
    # validate current state first
    st,vd,vtext=req("POST",f"{PB}/{pkg}/edits/{eid}:validate",{})
    out["validate_status"]=st
    if st>=400:
        out["verdict"]="validate-failed-not-sent"; out["validate_error"]=vtext[:600]
        req("DELETE",f"{PB}/{pkg}/edits/{eid}"); print("RESULT",json.dumps(out),flush=True); continue
    # harmless name format toggle
    new=[]
    for r in rels:
        rel={k:r[k] for k in ("name","versionCodes","status","releaseNotes","userFraction","inAppUpdatePriority","countryTargeting") if k in r}
        name=rel.get("name") or ""; code=(rel.get("versionCodes") or [""])[0]
        suffix=f" ({code})"
        rel["name"]=name[:-len(suffix)] if name.endswith(suffix) else name+suffix
        new.append(rel)
    out["probe_release_name"]=new[0]["name"]
    st,put,ptext=req("PUT",f"{PB}/{pkg}/edits/{eid}/tracks/production",{"track":"production","releases":new})
    out["track_put_status"]=st
    if st>=400:
        out["verdict"]="track-put-failed"; out["error"]=ptext[:600]; req("DELETE",f"{PB}/{pkg}/edits/{eid}")
        print("RESULT",json.dumps(out),flush=True); continue
    st,vd,vtext=req("POST",f"{PB}/{pkg}/edits/{eid}:validate",{})
    out["validate_before_commit"]=st
    if st>=400:
        out["verdict"]="validate2-failed-not-sent"; out["error"]=vtext[:600]; req("DELETE",f"{PB}/{pkg}/edits/{eid}")
        print("RESULT",json.dumps(out),flush=True); continue
    params={"changesNotSentForReview":"false","changesInReviewBehavior":"ERROR_IF_IN_REVIEW"}
    st,com,ctext=req("POST",f"{PB}/{pkg}/edits/{eid}:commit",{},params=params)
    out["commit_status"]=st; out["commit_params"]=params
    low=ctext.lower()
    if st>=400 and "changesnotsentforreview" in low and "must not be set" in low:
        params2={"changesInReviewBehavior":"ERROR_IF_IN_REVIEW"}
        st,com,ctext=req("POST",f"{PB}/{pkg}/edits/{eid}:commit",{},params=params2)
        out["commit_retry_status"]=st; low=ctext.lower()
    if st<400:
        out["verdict"]="was-not-in-review-sent-now-by-probe"
    elif "in review" in low:
        out["verdict"]="already-in-review-untouched"; out["commit_error"]=ctext[:700]
        req("DELETE",f"{PB}/{pkg}/edits/{eid}")
    else:
        out["verdict"]="commit-failed"; out["commit_error"]=ctext[:700]; req("DELETE",f"{PB}/{pkg}/edits/{eid}")
    # read-back
    st,ed2,_=req("POST",f"{PB}/{pkg}/edits",{})
    if ed2.get("id"):
        st,tr2,_=req("GET",f"{PB}/{pkg}/edits/{ed2['id']}/tracks/production")
        out["production_after"]=[{k:r.get(k) for k in ("status","name","versionCodes")} for r in tr2.get("releases",[])]
        req("DELETE",f"{PB}/{pkg}/edits/{ed2['id']}")
    print("RESULT",json.dumps(out),flush=True)
