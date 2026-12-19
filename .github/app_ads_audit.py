#!/usr/bin/env python3
"""Audit/fix developer-website URLs for app-ads.txt crawling. CI only."""
import base64, json, os, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
SITE="https://roidnet.com"
def http(method,url,headers=None,body=None):
    data=None; h=dict(headers or {})
    if body is not None:
        data=json.dumps(body).encode(); h["Content-Type"]="application/json"
    req=urllib.request.Request(url,data=data,method=method,headers=h)
    try:
        with urllib.request.urlopen(req,timeout=60) as r:
            b=r.read(); return r.status,(json.loads(b) if b else {})
    except urllib.error.HTTPError as e:
        b=e.read()
        try: return e.code,json.loads(b or b"{}")
        except Exception: return e.code,{"raw":b.decode("utf-8","replace")[:300]}
    except Exception as e: return 0,{"err":str(e)[:200]}
def host(u):
    try: return urllib.parse.urlparse(u or "").netloc.lower()
    except Exception: return ""
def ok(u): return host(u) in ("roidnet.com","www.roidnet.com")

# ---- AdMob: apps to confirm ----
body=urllib.parse.urlencode({"client_id":os.environ["ADMOB_CLIENT_ID"],"client_secret":os.environ["ADMOB_CLIENT_SECRET"],"refresh_token":os.environ["ADMOB_REFRESH_TOKEN"],"grant_type":"refresh_token"}).encode()
req=urllib.request.Request("https://oauth2.googleapis.com/token",data=body,method="POST")
tok=json.loads(urllib.request.urlopen(req,timeout=60).read())["access_token"]
H={"Authorization":"Bearer "+tok}
s,d=http("GET","https://admob.googleapis.com/v1/accounts",H)
acc=d["account"][0]["name"]
apps=[]; page=""
while True:
    q="?pageSize=1000"+(("&pageToken="+urllib.parse.quote(page)) if page else "")
    s,d=http("GET",f"https://admob.googleapis.com/v1/{acc}/apps{q}",H)
    apps+=d.get("apps",[]); page=d.get("nextPageToken","")
    if not page: break
from collections import Counter
print("ADMOB total",len(apps),"approvalStates",dict(Counter(a.get("appApprovalState") for a in apps)))
for a in apps:
    if a.get("appApprovalState")!="APPROVED":
        lnk=a.get("linkedAppInfo") or {}; man=a.get("manualAppInfo") or {}
        print("ADMOB_CONFIRM",a.get("appApprovalState"),a.get("platform"),lnk.get("displayName") or man.get("displayName"),lnk.get("appStoreId") or "manual")

# ---- Apple ----
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, utils
key=serialization.load_pem_private_key(os.environ["ASC_KEY_P8"].encode(),None)
def b64(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()
head=b64(json.dumps({"alg":"ES256","kid":"XNCL6YSP92","typ":"JWT"}).encode())
pay=b64(json.dumps({"iss":"b2ce6a35-e81a-49bf-8d70-71266b8ae739","iat":int(time.time()),"exp":int(time.time())+1200,"aud":"appstoreconnect-v1"}).encode())
sig=key.sign(f"{head}.{pay}".encode(),ec.ECDSA(hashes.SHA256()))
r,s_=utils.decode_dss_signature(sig)
AH={"Authorization":"Bearer "+f"{head}.{pay}."+b64(r.to_bytes(32,"big")+s_.to_bytes(32,"big"))}
base="https://api.appstoreconnect.apple.com/v1"
allapps=[]; url=f"{base}/apps?limit=200&fields[apps]=bundleId,name"
while url:
    s,d=http("GET",url,AH); allapps+=d.get("data",[]); url=(d.get("links") or {}).get("next")
print("APPLE total",len(allapps))
for a in allapps:
    if a["attributes"].get("bundleId")=="com.medicalcosmeticskw.commerce":
        s,d=http("GET",f"{base}/apps/{a['id']}/appStoreVersions?limit=1",AH)
        v=d["data"][0]
        s2,d2=http("GET",f"{base}/appStoreVersions/{v['id']}/appStoreVersionLocalizations?limit=50",AH)
        for loc in d2.get("data",[]):
            if "medicalcosmeticskw" not in (loc["attributes"].get("marketingUrl") or ""):
                s3,d3=http("PATCH",f"{base}/appStoreVersionLocalizations/{loc['id']}",AH,{"data":{"type":"appStoreVersionLocalizations","id":loc["id"],"attributes":{"marketingUrl":"https://medicalcosmeticskw.com/en/"}}})
                print("APPLE_RESTORE",loc["attributes"].get("locale"),s3)
EDITABLE={"PREPARE_FOR_SUBMISSION","DEVELOPER_REJECTED","REJECTED","METADATA_REJECTED","INVALID_BINARY"}
for a in allapps:
    aid=a["id"]; bundle=a["attributes"].get("bundleId"); name=a["attributes"].get("name")
    s,d=http("GET",f"{base}/apps/{aid}/appStoreVersions?limit=5&fields[appStoreVersions]=versionString,appStoreState,platform",AH)
    vers=d.get("data",[]) if s==200 else []
    # newest first as returned; inspect first 2 versions
    for v in vers[:2]:
        st=v["attributes"].get("appStoreState"); vs=v["attributes"].get("versionString")
        s2,d2=http("GET",f"{base}/appStoreVersions/{v['id']}/appStoreVersionLocalizations?limit=50&fields[appStoreVersionLocalizations]=locale,marketingUrl,supportUrl",AH)
        for loc in (d2.get("data",[]) if s2==200 else []):
            at=loc["attributes"]; m=at.get("marketingUrl"); sup=at.get("supportUrl")
            if not ok(m):
                print("APPLE_BAD",bundle,name,vs,st,at.get("locale"),"marketing=",m,"support=",sup)
                if bundle=="com.medicalcosmeticskw.commerce":
                    s3,d3=http("PATCH",f"{base}/appStoreVersionLocalizations/{loc['id']}",AH,{"data":{"type":"appStoreVersionLocalizations","id":loc["id"],"attributes":{"marketingUrl":"https://medicalcosmeticskw.com/en/"}}})
                    print("APPLE_RESTORE",bundle,at.get("locale"),s3)
                elif bundle.startswith("com.roidnet.") and "wassel" not in bundle and (st in EDITABLE or st=="READY_FOR_SALE"):
                    s3,d3=http("PATCH",f"{base}/appStoreVersionLocalizations/{loc['id']}",AH,{"data":{"type":"appStoreVersionLocalizations","id":loc["id"],"attributes":{"marketingUrl":SITE}}})
                    print("APPLE_FIX",bundle,at.get("locale"),s3)
        break  # only latest version matters for crawl of live/prep

# ---- Play ----
from google.oauth2 import service_account
from google.auth.transport.requests import Request as GReq
info=json.loads(os.environ["PLAY_SA_JSON"])
creds=service_account.Credentials.from_service_account_info(info,scopes=["https://www.googleapis.com/auth/androidpublisher"])
creds.refresh(GReq()); PH={"Authorization":"Bearer "+creds.token}
pkgs=set()
try:
    data=json.loads(Path(".github/factory_apps.json").read_text())
    pkgs|={p for _,p in data.get("apps",[])}
except Exception as e: print("seedfile",e)
# add admob linked android ids
for a in apps:
    lnk=a.get("linkedAppInfo") or {}
    if a.get("platform")=="ANDROID" and lnk.get("appStoreId"): pkgs.add(lnk["appStoreId"])
print("PLAY pkgs",len(pkgs))
for pkg in sorted(pkgs):
    b=f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{pkg}"
    se,edit=http("POST",b+"/edits",PH,{})
    if se!=200:
        print("PLAY_NOACCESS",pkg,se); continue
    eid=edit["id"]; fixed=[]
    try:
        sd,det=http("GET",f"{b}/edits/{eid}/details",PH)
        cw=(det or {}).get("contactWebsite") if sd==200 else None
        if sd==200 and not ok(cw) and "godoctory" not in pkg:
            print("PLAY_BAD",pkg,"details contactWebsite=",cw,"email=",(det or {}).get("contactEmail"))
            det["contactWebsite"]=SITE
            if not det.get("contactEmail"): det["contactEmail"]="info@roidnet.com"
            sp,dp=http("PUT",f"{b}/edits/{eid}/details",PH,det)
            print("PLAY_FIX",pkg,sp,str(dp)[:250] if sp!=200 else "")
            if sp==200: fixed.append("details")
        if fixed:
            sc,dc=http("POST",f"{b}/edits/{eid}:commit",PH,{})
            print("PLAY_COMMIT",pkg,sc,fixed, str(dc)[:250] if sc!=200 else "")
    finally:
        http("DELETE",f"{b}/edits/{eid}",PH)
print("DONE")
