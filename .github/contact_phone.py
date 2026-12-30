#!/usr/bin/env python3
"""Store contact phone audit/fix for worked RoidNet apps only.
Guard: package must be com.roidnet.* AND in .github/factory_apps.json (worked list).
External/client apps are never touched. Phone is store-contact only, never in-app.
Modes: audit (read-only; Play edits deleted uncommitted) / apply (patch + commit + read-back).
Secrets from CI env only, never printed.
"""
import argparse, base64, json, os, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

PHONE = "+905510185488"  # Turkish store-contact number ONLY; in-app Syrian WhatsApp (Muhammad corrected 2026-12-30)
ASC_KEY_ID = "XNCL6YSP92"
ASC_ISSUER = "b2ce6a35-e81a-49bf-8d70-71266b8ae739"
EXCLUDE = {"com.roidnet.ai.math.solver.tutor.camera.exercise","com.roidnet.currency.syria.usd","com.roidnet.godoctory","com.roidnet.hemma.challenge","com.roidnet.mental.math.battle","com.roidnet.percentagediscount.calculator","com.roidnet.virtualsim.tempnumber.american","com.roidnet.wassel.delivery.order","com.roidnet.wassel.delivery.order.admin"}
EDITABLE = {"PREPARE_FOR_SUBMISSION","DEVELOPER_REJECTED","REJECTED","METADATA_REJECTED","INVALID_BINARY","DEVELOPER_REMOVED_FROM_SALE"}

def http(method,url,headers=None,data=None):
    req=urllib.request.Request(url,data=data,method=method,headers=headers or {})
    try:
        with urllib.request.urlopen(req,timeout=60) as r:
            body=r.read().decode("utf-8","replace")
            try: return r.status,(json.loads(body) if body else {})
            except Exception: return r.status,{"raw":body[:300]}
    except urllib.error.HTTPError as e:
        raw=e.read().decode("utf-8","replace")
        try: return e.code,json.loads(raw)
        except Exception: return e.code,{"raw":raw[:300]}
    except Exception as e:
        return 0,{"error":type(e).__name__}

def worked_apps():
    p=Path(".github/factory_apps.json")
    data=json.loads(p.read_text())
    apps=[]
    for slug,pkg in data.get("apps",[]):
        if pkg.startswith("com.roidnet.") and pkg not in EXCLUDE:
            apps.append((slug,pkg))
    return apps

def play_session():
    raw=os.environ.get("PLAY_SA_JSON") or ""
    if not raw: return None
    try:
        from google.oauth2 import service_account
        from google.auth.transport.requests import AuthorizedSession
        info=json.loads(raw)
        creds=service_account.Credentials.from_service_account_info(info,scopes=["https://www.googleapis.com/auth/androidpublisher"])
        return AuthorizedSession(creds)
    except Exception as e:
        print("play auth failed",type(e).__name__); return None

PB="https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
def play_req(sess,method,url,body=None):
    try:
        r=sess.request(method,url,json=body,timeout=60)
        try: d=r.json() if r.text else {}
        except Exception: d={"raw":r.text[:300]}
        return r.status_code,d
    except Exception as e:
        return 0,{"error":type(e).__name__}

def play_one(sess,slug,pkg,apply):
    out={"slug":slug,"package":pkg}
    st,ed=play_req(sess,"POST",f"{PB}/{pkg}/edits",{})
    if st>=400 or "id" not in ed:
        out.update(exists=False,status=st,error=str(ed)[:200]); return out
    eid=ed["id"]; out["exists"]=True
    st,det=play_req(sess,"GET",f"{PB}/{pkg}/edits/{eid}/details")
    out["details_status"]=st
    out["phone_before"]=det.get("contactPhone") or ""
    out["email"]=det.get("contactEmail") or ""
    out["website"]=det.get("contactWebsite") or ""
    needs = out["phone_before"] != PHONE
    out["needs_fix"]=needs
    if not apply or not needs:
        play_req(sess,"DELETE",f"{PB}/{pkg}/edits/{eid}")
        out["action"]="none" if not needs else "audit-only"
        return out
    # check tracks for draft releases we must not send unintentionally
    st,tr=play_req(sess,"GET",f"{PB}/{pkg}/edits/{eid}/tracks")
    draft=False; track_info=[]
    for t in tr.get("tracks",[]) if isinstance(tr,dict) else []:
        for rel in t.get("releases",[]):
            track_info.append(f"{t.get('track')}:{rel.get('status')}")
            if rel.get("status")=="draft" and t.get("track")=="production": draft=True
    out["tracks"]=track_info
    body=dict(det); body["contactPhone"]=PHONE
    st2,det2=play_req(sess,"PATCH",f"{PB}/{pkg}/edits/{eid}/details",body)
    out["patch_status"]=st2
    if st2>=400:
        out["action"]="patch-failed"; out["error"]=str(det2)[:300]
        play_req(sess,"DELETE",f"{PB}/{pkg}/edits/{eid}"); return out
    not_sent = draft  # do not send a draft release just for a phone number
    st3,com=play_req(sess,"POST",f"{PB}/{pkg}/edits/{eid}:commit?changesNotSentForReview={'true' if not_sent else 'false'}",{})
    # First-release apps already sent for review read as production:draft, but
    # Google rejects changesNotSentForReview for them ("sent automatically").
    # Retry without the parameter: Google auto-sends only this details change;
    # the release itself was already sent (menopausetracker, 2026-12-30).
    if st3==400 and "must not be set" in str(com):
        st3,com=play_req(sess,"POST",f"{PB}/{pkg}/edits/{eid}:commit",{})
        not_sent=False; out["commit_retry"]="auto-sent"
    out["commit_status"]=st3; out["changes_not_sent"]=not_sent
    if st3>=400:
        out["action"]="commit-failed"; out["error"]=str(com)[:300]
        play_req(sess,"DELETE",f"{PB}/{pkg}/edits/{eid}"); return out
    out["action"]="saved-draft-pending-release" if not_sent else "committed-sent"
    # independent read-back in a fresh edit
    st,ed2=play_req(sess,"POST",f"{PB}/{pkg}/edits",{})
    if "id" in ed2:
        st,det3=play_req(sess,"GET",f"{PB}/{pkg}/edits/{ed2['id']}/details")
        out["phone_after"]=det3.get("contactPhone") or ""
        play_req(sess,"DELETE",f"{PB}/{pkg}/edits/{ed2['id']}")
    out["verified"]=out.get("phone_after")==PHONE
    return out

def b64u(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()
def asc_token():
    key=os.environ.get("ASC_KEY_P8") or ""
    if not key: return None
    try:
        from cryptography.hazmat.primitives import hashes,serialization
        from cryptography.hazmat.primitives.asymmetric import ec,utils
        pem=key if "BEGIN" in key else "-----BEGIN PRIVATE KEY-----\n"+key+"\n-----END PRIVATE KEY-----"
        priv=serialization.load_pem_private_key(pem.encode(),None)
        now=int(time.time())
        head=b64u(json.dumps({"alg":"ES256","kid":ASC_KEY_ID,"typ":"JWT"}).encode())
        pay=b64u(json.dumps({"iss":ASC_ISSUER,"iat":now,"exp":now+900,"aud":"appstoreconnect-v1"}).encode())
        der=priv.sign(f"{head}.{pay}".encode(),ec.ECDSA(hashes.SHA256()))
        r,s=utils.decode_dss_signature(der)
        return f"{head}.{pay}.{b64u(r.to_bytes(32,'big')+s.to_bytes(32,'big'))}"
    except Exception:
        return None

def apple_all(apps,apply):
    tok=asc_token()
    if not tok: return {"available":False,"reason":"ASC key absent/invalid","apps":[]}
    H={"Authorization":f"Bearer {tok}","Accept":"application/json","Content-Type":"application/json"}
    base="https://api.appstoreconnect.apple.com/v1"
    by_bundle={}; url=f"{base}/apps?limit=200&fields[apps]=bundleId,name"
    while url:
        st,d=http("GET",url,H)
        if st>=400: return {"available":False,"status":st,"apps":[]}
        for a in d.get("data",[]): by_bundle[a["attributes"].get("bundleId")]=a
        url=(d.get("links") or {}).get("next")
    results=[]
    for slug,pkg in apps:
        app=by_bundle.get(pkg)
        if not app:
            results.append({"slug":slug,"package":pkg,"exists":False}); continue
        aid=app["id"]; rec={"slug":slug,"package":pkg,"exists":True,"app_id":aid}
        st,v=http("GET",f"{base}/apps/{aid}/appStoreVersions?limit=5&fields[appStoreVersions]=versionString,appStoreState",H)
        vers=v.get("data",[]) if isinstance(v,dict) else []
        rec["versions"]=[{"version":x["attributes"].get("versionString"),"state":x["attributes"].get("appStoreState")} for x in vers]
        # editable version preferred, else latest
        target=None
        for x in vers:
            if x["attributes"].get("appStoreState") in EDITABLE: target=x; break
        if target is None and vers: target=vers[0]
        if target:
            vid=target["id"]; rec["target_state"]=target["attributes"].get("appStoreState")
            st,rd=http("GET",f"{base}/appStoreVersions/{vid}/appStoreReviewDetail",H)
            data=rd.get("data") if isinstance(rd,dict) else None
            if data:
                rec["review_detail_id"]=data["id"]
                rec["phone_before"]=data["attributes"].get("contactPhone") or ""
                rec["needs_fix"]=rec["phone_before"]!=PHONE
                if apply and rec["needs_fix"]:
                    if rec["target_state"] in EDITABLE:
                        body={"data":{"type":"appStoreReviewDetails","id":data["id"],"attributes":{"contactPhone":PHONE}}}
                        st2,d2=http("PATCH",f"{base}/appStoreReviewDetails/{data['id']}",H,json.dumps(body).encode())
                        rec["patch_status"]=st2
                        if st2<400:
                            st3,rd3=http("GET",f"{base}/appStoreVersions/{vid}/appStoreReviewDetail",H)
                            rec["phone_after"]=((rd3.get("data") or {}).get("attributes") or {}).get("contactPhone") or ""
                            rec["verified"]=rec["phone_after"]==PHONE
                            rec["action"]="patched-verified" if rec["verified"] else "patched-unverified"
                        else:
                            rec["action"]="patch-failed"; rec["error"]=str(d2)[:200]
                    else:
                        rec["action"]="waits-next-version"
                else:
                    rec["action"]="none" if not rec["needs_fix"] else "audit-only"
            else:
                rec["review_detail"]=None; rec["action"]="no-review-detail"
        results.append(rec)
    return {"available":True,"note":"Apple has no public store-listing phone field; contactPhone checked is App Review contact on the version.","apps":results}

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--mode",choices=["audit","apply"],required=True)
    args=ap.parse_args(); apply=args.mode=="apply"
    apps=worked_apps()
    sess=play_session()
    play=[play_one(sess,s,p,apply) for s,p in apps] if sess else []
    apple=apple_all(apps,apply)
    def cnt(rows,key): return sum(1 for r in rows if r.get(key))
    summary={
      "mode":args.mode,"phone":"+90***","worked_apps":len(apps),
      "play":{"exists":cnt(play,"exists"),"needs_fix":cnt(play,"needs_fix"),
              "empty_before":sum(1 for r in play if r.get("exists") and not r.get("phone_before")),
              "different_before":sum(1 for r in play if r.get("exists") and r.get("phone_before") and r.get("phone_before")!=PHONE),
              "verified":cnt(play,"verified"),
              "actions":{a:sum(1 for r in play if r.get("action")==a) for a in sorted({r.get("action") for r in play if r.get("action")})}},
      "apple":{"exists":cnt(apple.get("apps",[]),"exists"),"needs_fix":cnt(apple.get("apps",[]),"needs_fix"),
               "empty_before":sum(1 for r in apple.get("apps",[]) if r.get("exists") and r.get("review_detail_id") and not r.get("phone_before")),
               "verified":cnt(apple.get("apps",[]),"verified"),
               "actions":{a:sum(1 for r in apple.get("apps",[]) if r.get("action")==a) for a in sorted({r.get("action") for r in apple.get("apps",[]) if r.get("action")})},
               "note":apple.get("note")}}
    out={"summary":summary,"play":play,"apple":apple}
    import re as _re
    _s=json.dumps(out,ensure_ascii=False,indent=1)
    _s=_re.sub(r"\+963\d+","+963***",_s); _s=_re.sub(r"\+90\d{10}","+90***",_s)
    out=json.loads(_s)
    Path("contact-phone-report.json").write_text(json.dumps(out,ensure_ascii=False,indent=1))
    lines=["# Store contact phone "+args.mode,"",json.dumps(summary,ensure_ascii=False,indent=1),"","## Play needing/failed"]
    for r in play:
        if r.get("needs_fix") or "failed" in str(r.get("action")): lines.append(f"- {r['slug']} {r['package']} before={('+963***' if str(r.get('phone_before','')).startswith('+963') else '+90***' if r.get('phone_before') else '')!r} action={r.get('action')} verified={r.get('verified')} tracks={r.get('tracks')} err={r.get('error','')}")
    lines+=["","## Apple needing/failed"]
    for r in apple.get("apps",[]):
        if r.get("needs_fix") or "failed" in str(r.get("action")): lines.append(f"- {r['slug']} {r['package']} state={r.get('target_state')} before={('+963***' if str(r.get('phone_before','')).startswith('+963') else '+90***' if r.get('phone_before') else '')!r} action={r.get('action')} verified={r.get('verified')} err={r.get('error','')}")
    Path("contact-phone-report.md").write_text("\n".join(lines))
    print("\n".join(lines))

if __name__=="__main__": main()
