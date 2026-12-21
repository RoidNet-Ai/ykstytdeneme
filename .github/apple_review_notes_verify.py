#!/usr/bin/env python3
"""Scoped read-only Apple Review Notes verify for worked apps.
Guard: slug in .github/factory_apps.json AND package com.roidnet.*.
Reads latest iOS version + appStoreReviewDetail notes, reports length,
keyword coverage (purpose/audience, access, external services, regional,
IAP unlocks) and a truncated excerpt. Never edits/withdraws/submits.
Secrets from CI env only. Hard stop on 429.
"""
import base64, json, os, re, sys, time, urllib.error, urllib.request
from pathlib import Path
ASC_KEY_ID = "XNCL6YSP92"
ASC_ISSUER = "b2ce6a35-e81a-49bf-8d70-71266b8ae739"
BASE = "https://api.appstoreconnect.apple.com"
def b64u(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()
def token():
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec, utils
    key = os.environ["ASC_KEY_P8"]
    pem = key if "BEGIN" in key else "-----BEGIN PRIVATE KEY-----\n"+key+"\n-----END PRIVATE KEY-----"
    priv = serialization.load_pem_private_key(pem.encode(), None)
    now = int(time.time())
    head = b64u(json.dumps({"alg":"ES256","kid":ASC_KEY_ID,"typ":"JWT"}).encode())
    pay = b64u(json.dumps({"iss":ASC_ISSUER,"iat":now,"exp":now+900,"aud":"appstoreconnect-v1"}).encode())
    der = priv.sign(f"{head}.{pay}".encode(), ec.ECDSA(hashes.SHA256()))
    r,s = utils.decode_dss_signature(der)
    return f"{head}.{pay}.{b64u(r.to_bytes(32,'big')+s.to_bytes(32,'big'))}"
TOK = token()
def call(path):
    req = urllib.request.Request(BASE+path, headers={"Authorization":f"Bearer {TOK}","Accept":"application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return resp.status, json.loads(resp.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        if e.code == 429:
            print("HARD STOP 429 ASC"); sys.exit(2)
        try: return e.code, json.loads(e.read().decode() or "{}")
        except Exception: return e.code, {}
CHECKS = {
 "purpose_audience": r"purpose|audience|designed for|intended for|helps|for users|target",
 "access": r"no account|no login|demo account|sign.in|log.in|access|free tier|without.*account|no registration",
 "external": r"revenuecat|admob|firebase|google|external|third.party|backend|server|api|no external|offline|on.device",
 "regional": r"region|territor|countr|worldwide|all regions|same.*all|no regional|available in",
 "iap_unlocks": r"unlock|subscription|in-app purchase|iap|pro_|lifetime|weekly|monthly|yearly|premium",
}
def main():
    slugs=[x.strip() for x in os.environ.get("SLUGS","").split(",") if x.strip()]
    data=json.loads(Path(".github/factory_apps.json").read_text())
    worked={s:p for s,p in data.get("apps",[]) if p.startswith("com.roidnet.")}
    unknown=[s for s in slugs if s not in worked]
    if unknown:
        print(f"unknown/non-worked slugs refused: {unknown}"); return 1
    st,d=call("/v1/apps?limit=200&fields[apps]=bundleId,name")
    by={ (a.get("attributes") or {}).get("bundleId"):a for a in d.get("data",[])}
    for slug in slugs:
        pkg=worked[slug]; app=by.get(pkg)
        out={"slug":slug,"package":pkg,"exists":bool(app)}
        if app:
            st,d=call(f"/v1/apps/{app['id']}/appStoreVersions?limit=5&filter[platform]=IOS&fields[appStoreVersions]=versionString,appStoreState,releaseType")
            vers=d.get("data",[])
            out["versions"]=[{"version":(v.get("attributes") or {}).get("versionString"),"state":(v.get("attributes") or {}).get("appStoreState"),"release":(v.get("attributes") or {}).get("releaseType")} for v in vers]
            if vers:
                vid=vers[0]["id"]
                st,d=call(f"/v1/appStoreVersions/{vid}/appStoreReviewDetail")
                out["review_detail_status"]=st
                at=((d.get("data") or {}).get("attributes") or {})
                notes=at.get("notes") or ""
                out["notes_len"]=len(notes)
                out["contact"]={"first":bool(at.get("contactFirstName")),"last":bool(at.get("contactLastName")),"email":bool(at.get("contactEmail")),"phone":bool(at.get("contactPhone")),"demo_account_required":at.get("demoAccountRequired")}
                low=notes.lower()
                out["coverage"]={k:bool(re.search(p,low)) for k,p in CHECKS.items()}
                out["excerpt"]=notes[:800]
                sents=re.split(r"(?<=[.!])\s+|\n+",notes)
                out["regional_sents"]=[s.strip()[:220] for s in sents if re.search(r"region|territor|countr|worldwide|same in all|no regional|available in all",s.lower())][:4]
                out["external_sents"]=[s.strip()[:220] for s in sents if re.search(r"revenuecat|admob|external service|third.party|backend",s.lower())][:4]
                out["tail"]=notes[-700:]
        print("ROW",json.dumps(out,ensure_ascii=False),flush=True)
    print("RESULT done"); return 0
if __name__=="__main__":
    raise SystemExit(main())
