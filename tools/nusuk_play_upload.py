
"""Guarded Play production upload for nusuk.hajj.omra 2.0.5+1057 only.
Muhammad order 2026-12-26: upload. Downloads AAB from nusuk GitHub release,
uploads to Play, production release with notes, explicit send, read-back."""
import json, os, sys, urllib.error, urllib.parse, urllib.request
from google.oauth2 import service_account
from google.auth.transport.requests import Request as GReq
PKG="com.roidnet.nusuk.hajj.omra"; CODE=int(os.environ.get("CODE","1058")); TAG=os.environ.get("TAG","v2.0.6-1058"); VERSION=os.environ.get("VERSION","2.0.6")
MODE=sys.argv[1] if len(sys.argv)>1 else "state"
creds=service_account.Credentials.from_service_account_info(json.loads(os.environ["PLAY_SA_JSON"]),
    scopes=["https://www.googleapis.com/auth/androidpublisher"])
creds.refresh(GReq()); H={"Authorization":"Bearer "+creds.token,"Content-Type":"application/json"}
API="https://androidpublisher.googleapis.com/androidpublisher/v3/applications/"+urllib.parse.quote(PKG)
UP="https://androidpublisher.googleapis.com/upload/androidpublisher/v3/applications/"+urllib.parse.quote(PKG)
def call(method,url,body=None,headers=None,data=None):
    r=urllib.request.Request(url,method=method,headers=headers or H,
        data=data if data is not None else (json.dumps(body).encode() if body is not None else None))
    try:
        with urllib.request.urlopen(r,timeout=300) as resp:
            raw=resp.read(); return resp.status,(json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        return e.code,{"error":e.read().decode("utf-8","replace")[:800]}
def readback(tag):
    st,ed=call("POST",API+"/edits",{}); print(tag,"EDIT",st); eid=ed["id"]
    st,tr=call("GET",f"{API}/edits/{eid}/tracks")
    for t in tr.get("tracks") or []:
        for rel in t.get("releases") or []:
            print(tag,"TRACK",t.get("track"),rel.get("status"),rel.get("name"),rel.get("versionCodes"),
                  "notes",[(n.get("language"),len(n.get("text") or "")) for n in rel.get("releaseNotes") or []])
    st,ls=call("GET",f"{API}/edits/{eid}/listings")
    langs=[]
    for l in ls.get("listings") or []:
        langs.append(l.get("language")); print(tag,"LISTING",l.get("language"),"|",l.get("title"))
    st,det=call("GET",f"{API}/edits/{eid}/details"); print(tag,"DETAILS",st,det)
    for lang in langs:
        for typ in ["icon","featureGraphic","phoneScreenshots","sevenInchScreenshots","tenInchScreenshots"]:
            st,im=call("GET",f"{API}/edits/{eid}/listings/{lang}/{typ}")
            print(tag,"IMAGES",lang,typ,len(im.get("images") or []))
    st,bd=call("GET",f"{API}/edits/{eid}/bundles")
    print(tag,"BUNDLES",[b.get("versionCode") for b in bd.get("bundles") or []])
    call("DELETE",f"{API}/edits/{eid}")
    return langs
if MODE=="state":
    readback("STATE"); sys.exit(0)
assert MODE=="apply"
# download AAB asset from GitHub release (public repo)
gh={"Accept":"application/vnd.github+json","User-Agent":"nusuk-upload"}
r=urllib.request.Request(f"https://api.github.com/repos/RoidNet-Projects/nusuk.hajj.omra/releases/tags/{TAG}",headers=gh)
with urllib.request.urlopen(r,timeout=60) as resp: rel=json.loads(resp.read())
assets=[a for a in rel.get("assets") or [] if a["name"].endswith(".aab")]
print("RELEASE_ASSETS",[(a["name"],a["size"]) for a in assets]); assert assets,"no AAB asset"
a=assets[0]
r=urllib.request.Request(a["browser_download_url"],headers={"User-Agent":"nusuk-upload"})
with urllib.request.urlopen(r,timeout=600) as resp: aab=resp.read()
print("AAB_BYTES",len(aab)); assert len(aab)==a["size"]
langs=readback("BEFORE")
st,ed=call("POST",API+"/edits",{}); print("EDIT",st); assert st==200,ed; eid=ed["id"]
st,up=call("POST",f"{UP}/edits/{eid}/bundles?uploadType=media",headers={**H,"Content-Type":"application/octet-stream"},data=aab)
print("UPLOAD_BUNDLE",st,up); assert st==200 and up.get("versionCode")==CODE,up
notes={"ar":"🕋 إصلاح شاشة البداية\n✨ تحسين تحميل الإعلانات وإضافة دعاء اختياري\n🔧 تحسينات وإصلاحات عامة",
       "en-US":"🕋 Splash screen fix\n✨ Ad loading improvements and an optional rewarded dua\n🔧 General improvements and fixes"}
rn=[{"language":l,"text":notes.get(l,notes["en-US"])} for l in (langs or ["ar"])]
body={"track":"production","releases":[{"name":VERSION,"versionCodes":[str(CODE)],"status":"completed","releaseNotes":rn}]}
st,tr=call("PUT",f"{API}/edits/{eid}/tracks/production",body); print("TRACK_PUT",st,tr if st!=200 else "ok"); assert st==200,tr
st,v=call("POST",f"{API}/edits/{eid}:validate",{}); print("VALIDATE",st,v if st!=200 else ""); assert st==200,v
st,c=call("POST",f"{API}/edits/{eid}:commit?changesNotSentForReview=false",{})
print("COMMIT_SEND",st,c if st!=200 else c.get("id"))
if st!=200:
    st,c=call("POST",f"{API}/edits/{eid}:commit",{}); print("COMMIT_PLAIN",st,c if st!=200 else c.get("id"))
assert st==200,c
readback("AFTER")
print("PLAY_UPLOAD_DONE")
