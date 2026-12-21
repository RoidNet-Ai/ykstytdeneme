#!/usr/bin/env python3
"""Read-only ASC check for 3 apps: versions, review submissions, notes."""
import base64, json, os, sys, time, urllib.error, urllib.request
ASC_KEY_ID="XNCL6YSP92"; ASC_ISSUER="b2ce6a35-e81a-49bf-8d70-71266b8ae739"
BASE="https://api.appstoreconnect.apple.com"
APPS={"freelancecontracts":"com.roidnet.freelancecontracts","dgsprep":"com.roidnet.dgsprep","citizen":"com.roidnet.citizenshiptest"}
def b64u(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()
def token():
    key=os.environ["ASC_KEY_P8"]
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec, utils
    pem=key if "BEGIN" in key else "-----BEGIN PRIVATE KEY-----\n"+key+"\n-----END PRIVATE KEY-----"
    priv=serialization.load_pem_private_key(pem.encode(),None); now=int(time.time())
    head=b64u(json.dumps({"alg":"ES256","kid":ASC_KEY_ID,"typ":"JWT"}).encode())
    pay=b64u(json.dumps({"iss":ASC_ISSUER,"iat":now,"exp":now+900,"aud":"appstoreconnect-v1"}).encode())
    der=priv.sign(f"{head}.{pay}".encode(),ec.ECDSA(hashes.SHA256()))
    r,s=utils.decode_dss_signature(der)
    return f"{head}.{pay}.{b64u(r.to_bytes(32,'big')+s.to_bytes(32,'big'))}"
TOK=token()
def get(path):
    req=urllib.request.Request(BASE+path,headers={"Authorization":f"Bearer {TOK}","Accept":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=60) as resp: return resp.status,json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as e:
        if e.code==429: raise SystemExit("429 RATE LIMIT STOP")
        try: return e.code,json.loads(e.read() or b"{}")
        except Exception: return e.code,{}
for slug,bundle in APPS.items():
    assert bundle.startswith("com.roidnet.")
    st,d=get(f"/v1/apps?filter[bundleId]={bundle}&limit=1")
    if not d.get("data"): print(slug,"NO APP",st); continue
    app=d["data"][0]; aid=app["id"]; at=app["attributes"]
    print(f"\n== {slug} app={aid} name={at.get('name')} bundle={at.get('bundleId')} sku={at.get('sku')}")
    st,d=get(f"/v1/apps/{aid}/appStoreVersions?limit=10&filter[platform]=IOS")
    for v in d.get("data",[]):
        a=v["attributes"]; print(f" version {a.get('versionString')} state={a.get('appStoreState')} release={a.get('releaseType')} created={a.get('createdDate')} id={v['id']}")
        st2,d2=get(f"/v1/appStoreVersions/{v['id']}/appStoreReviewDetail")
        det=(d2.get("data") or {}).get("attributes") or {}
        notes=det.get("notes") or ""
        print(f"   reviewDetail notes_len={len(notes)} contact={det.get('contactFirstName')} demo={det.get('demoAccountName')}")
    st,d=get(f"/v1/apps/{aid}/reviewSubmissions?limit=10&filter[platform]=IOS")
    for s_ in d.get("data",[]):
        a=s_["attributes"]; print(f" submission {s_['id']} state={a.get('state')} submitted={a.get('submittedDate')}")
        st2,d2=get(f"/v1/reviewSubmissions/{s_['id']}/items?limit=50")
        for it in d2.get("data",[]):
            ia=it["attributes"]; print(f"   item state={ia.get('state')} type={it['type']}")
print("\nDONE")
