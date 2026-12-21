#!/usr/bin/env python3
"""Fill Apple Review Notes for dgsprep + citizen (in review), read back."""
import base64, json, os, time, urllib.error, urllib.request
ASC_KEY_ID="XNCL6YSP92"; ASC_ISSUER="b2ce6a35-e81a-49bf-8d70-71266b8ae739"
BASE="https://api.appstoreconnect.apple.com"
NOTES={
"bbdc1178-2f8f-4971-ae13-95721991a04b": """DGS Prep: Dikey Gecis is a study app for students in Turkiye preparing for the DGS (vertical transfer) exam. It offers original practice questions and lessons by subject, mock exams, progress tracking and explanations in simple language. No account or login is needed; all features are accessible immediately after launch from the home screen. A generous free tier is open without payment: part of every subject is free, and watching a rewarded ad unlocks more questions. Paid content is clearly locked with a lock icon; tapping it opens the paywall. Subscriptions (weekly, monthly, yearly, yearly discount offer) and lifetime purchases all unlock the same Pro entitlement: full access to all questions, lessons and mock exams, and removal of all ads. Prices are shown in the paywall from StoreKit. External services: RevenueCat for subscription management, Google AdMob for non-personalized ads. No user-generated content, no social features, no regulated industry, no protected third-party material; all questions are original. Functionality is identical in all regions; only store pricing is localized. Contact: info@roidnet.com.""",
"31c86419-3e5d-4213-9440-1558b90bd33b": """US Citizenship Test Prep 2027 helps applicants prepare for the United States naturalization civics test. It offers original practice questions based on the official USCIS civics topics (American government, history, geography, symbols and holidays), study lessons, mock tests and progress tracking in simple language. No account or login is needed; all features are accessible immediately after launch from the home screen. A generous free tier is open without payment: part of every topic is free, and watching a rewarded ad unlocks more questions. Paid content is clearly locked with a lock icon; tapping it opens the paywall. Subscriptions (weekly, monthly, yearly, yearly discount offer) and lifetime purchases all unlock the same Pro entitlement: full access to all questions, lessons and mock tests, and removal of all ads. Prices are shown in the paywall from StoreKit. External services: RevenueCat for subscription management, Google AdMob for non-personalized ads. The app is an independent study aid, not affiliated with USCIS or any government agency, and contains no official exam material; all questions are original. No user-generated content, no social features, no regulated industry. Functionality is identical in all regions; only store pricing is localized. Contact: info@roidnet.com.""",
}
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
def call(method,path,body=None):
    data=json.dumps(body).encode() if body else None
    req=urllib.request.Request(BASE+path,data=data,method=method,headers={"Authorization":f"Bearer {TOK}","Accept":"application/json","Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=60) as resp: return resp.status,json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as e:
        if e.code==429: raise SystemExit("429 STOP")
        try: return e.code,json.loads(e.read() or b"{}")
        except Exception: return e.code,{}
for vid,notes in NOTES.items():
    st,d=call("GET",f"/v1/appStoreVersions/{vid}/appStoreReviewDetail")
    det=d.get("data") or {}; did=det.get("id"); old=(det.get("attributes") or {}).get("notes") or ""
    print(vid,"detail",did,"old_len",len(old))
    if not did: continue
    st,d=call("PATCH",f"/v1/appStoreReviewDetails/{did}",{"data":{"type":"appStoreReviewDetails","id":did,"attributes":{"notes":notes}}})
    print(" patch",st, (d.get("errors") or [{}])[0].get("code") if st>=400 else "ok")
    st,d=call("GET",f"/v1/appStoreVersions/{vid}/appStoreReviewDetail")
    new=((d.get("data") or {}).get("attributes") or {}).get("notes") or ""
    print(" readback_len",len(new),"match",new==notes)
print("DONE")
