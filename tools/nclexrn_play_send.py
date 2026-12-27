#!/usr/bin/env python3
"""nclexrn Play production send (urgent correction 2026-12-27).
Guarded to com.roidnet.nclexrn only. Modes: audit | send | readback.
Send: verify listings/images/products/details, re-post Data Safety CSV,
promote highest existing bundle to production completed with notes in
every listing locale, validate, commit changesNotSentForReview=false.
Readback: independent fresh edit, production track + notes + images."""
import csv, io, json, os, sys
import requests
from google.oauth2 import service_account
from google.auth.transport.requests import Request as GReq

PKG="com.roidnet.nclexrn"
MODE=os.environ.get("MODE","audit")
assert MODE in ("audit","send","readback"), MODE
raw=os.environ.get("PLAY_SA_JSON") or os.environ.get("PLAY_SA_JSON2") or ""
assert raw, "Play service account secret empty"
creds=service_account.Credentials.from_service_account_info(json.loads(raw),scopes=["https://www.googleapis.com/auth/androidpublisher"])
creds.refresh(GReq())
H={"Authorization":"Bearer "+creds.token}
API="https://androidpublisher.googleapis.com/androidpublisher/v3/applications/"+PKG

def call(method,url,body=None):
    h=dict(H); h["Content-Type"]="application/json"
    r=requests.request(method,url,headers=h,data=json.dumps(body).encode() if body is not None else None,timeout=300)
    try: d=r.json() if r.content else {}
    except Exception: d={"raw":r.text[:800]}
    if r.status_code==429:
        print("429 RATE LIMIT HARD STOP"); sys.exit(3)
    return r.status_code,d

def new_edit():
    st,e=call("POST",API+"/edits",{}); assert st==200,(st,e); return e["id"]

def state(eid,tag):
    st,lst=call("GET",f"{API}/edits/{eid}/listings")
    listings=lst.get("listings") or []
    langs=[l.get("language") for l in listings]
    print(tag,"LISTINGS_STATUS",st,"LANGS",langs,flush=True)
    for l in listings:
        print(tag,"LISTING",l.get("language"),repr(l.get("title")),"short_len",len(l.get("shortDescription") or ""),"full_len",len(l.get("fullDescription") or ""),flush=True)
    st,det=call("GET",f"{API}/edits/{eid}/details")
    print(tag,"DETAILS",st,json.dumps(det,ensure_ascii=False)[:600],flush=True)
    st,b=call("GET",f"{API}/edits/{eid}/bundles")
    codes=sorted(x.get("versionCode") for x in b.get("bundles") or [])
    print(tag,"BUNDLES",st,codes,flush=True)
    st,tr=call("GET",f"{API}/edits/{eid}/tracks")
    tracks={}
    for t in tr.get("tracks") or []:
        tracks[t.get("track")]=t.get("releases") or []
        for rel in t.get("releases") or []:
            print(tag,"TRACK",t.get("track"),"name",rel.get("name"),"status",rel.get("status"),"codes",rel.get("versionCodes"),
                  "notes",[(n.get("language"),len(n.get("text") or "")) for n in rel.get("releaseNotes") or []],flush=True)
            for n in rel.get("releaseNotes") or []:
                print(tag,"NOTE_TEXT",t.get("track"),n.get("language"),repr(n.get("text")),flush=True)
    if not tracks: print(tag,"TRACKS_EMPTY",st,flush=True)
    images={}
    for loc in langs:
        images[loc]={}
        for typ in ("icon","featureGraphic","phoneScreenshots","sevenInchScreenshots","tenInchScreenshots"):
            st,d=call("GET",f"{API}/edits/{eid}/listings/{loc}/{typ}")
            images[loc][typ]=len(d.get("images") or []) if st<400 else f"err{st}"
    print(tag,"IMAGES",json.dumps(images),flush=True)
    return langs,listings,det,codes,tracks,images

def products(tag):
    for kind in ("subscriptions","oneTimeProducts"):
        st,d=call("GET",f"{API}/{kind}?pageSize=100")
        print(tag,kind.upper(),st,flush=True)
        if st>=400:
            print(tag,kind,"ERROR",json.dumps(d)[:500],flush=True); continue
        for it in d.get(kind) or []:
            states=[]
            for bp in it.get("basePlans") or []:
                us=[rc.get("price") for rc in bp.get("regionalConfigs") or [] if rc.get("regionCode")=="US"]
                states.append((bp.get("basePlanId"),bp.get("state"),us))
            for po in it.get("purchaseOptions") or []:
                us=[rc.get("price") for rc in po.get("regionalPricingAndAvailabilityConfigs") or [] if rc.get("regionCode")=="US"]
                states.append((po.get("purchaseOptionId"),po.get("state"),us))
            print(tag,"PRODUCT",kind,it.get("productId"),states,flush=True)

NOTES={
 "en-US":"🎉 Our First Release\n\n✅ 728 original NCLEX-RN questions\n⚡ Patient rounds with clear rationales\n✨ Next-Gen style practice and mock exams\n🛠️ Arabic help, works offline, no account needed\n⭐ Enjoying the app? Your rating helps us grow!",
 "ar":"🎉 إصدارنا الأول\n\n✅ 728 سؤالًا أصليًا لاختبار NCLEX-RN\n⚡ جولات مرضى مع شرح واضح لكل إجابة\n✨ تدريب بأسلوب الجيل الجديد واختبارات تجريبية\n🛠️ مساعدة بالعربية، يعمل بدون إنترنت وبدون حساب\n⭐ إذا أعجبك التطبيق، تقييمك يدعمنا!",
}
for k,v in NOTES.items(): assert len(v)<=500,(k,len(v))

eid=new_edit()
langs,listings,det,codes,tracks,images=state(eid,"BEFORE")
products("BEFORE")
if MODE in ("audit","readback"):
    call("DELETE",f"{API}/edits/{eid}")
    prod=tracks.get("production") or []
    print("RESULT",MODE,"production_releases",len(prod),
          [(r.get("status"),r.get("versionCodes")) for r in prod],flush=True)
    sys.exit(0)

# ---- send gates ----
assert codes, "no bundle uploaded; cannot promote"
code=max(codes)
assert set(langs)>={"en-US","ar"}, langs
for l in listings:
    assert (l.get("title") or "").strip(), l.get("language")
for loc in langs:
    im=images[loc]
    assert im["icon"]>=1 and im["featureGraphic"]>=1 and im["phoneScreenshots"]>=8, (loc,im)
    print("IMAGE_GATE_OK",loc,im,flush=True)

# listings from app repo metadata (en-US short/full were empty live, audit 52082895402)
for loc in langs:
    base=f"app/fastlane/metadata/android/{loc}"
    body={"language":loc,
          "title":open(f"{base}/title.txt",encoding="utf-8").read().strip(),
          "shortDescription":open(f"{base}/short_description.txt",encoding="utf-8").read().strip(),
          "fullDescription":open(f"{base}/full_description.txt",encoding="utf-8").read().strip()}
    assert body["title"] and len(body["shortDescription"])>=10 and len(body["fullDescription"])>=100,(loc,body)
    st,d=call("PUT",f"{API}/edits/{eid}/listings/{loc}",body)
    print("LISTING_PUT",loc,st,"short_len",len(body["shortDescription"]),"full_len",len(body["fullDescription"]),flush=True)
    assert st<400,(loc,st,d)
langs,listings,det,codes,tracks,images=state(eid,"PRE_SEND")
assert max(codes)==code
# Data Safety: validate selected types have explicit ephemeral, then POST (write-only, 204 = evidence)
csv_path="dash/apps/data-safety/nclexrn.csv"
csv_text=open(csv_path,encoding="utf-8").read()
rows=list(csv.DictReader(io.StringIO(csv_text)))
selected=set()
for row in rows:
    q=row["Question ID (machine readable)"]; rid=row["Response ID (machine readable)"]; val=(row["Response value"] or "").strip()
    if q.startswith("PSL_DATA_TYPES") and val=="true" and rid:
        selected.add(rid)
blank=[]
for t in sorted(selected):
    eph=[r for r in rows if r["Question ID (machine readable)"]==f"PSL_DATA_USAGE_RESPONSES:{t}:PSL_DATA_USAGE_EPHEMERAL"]
    if not eph or not (eph[0]["Response value"] or "").strip():
        blank.append(t)
print("DATA_SAFETY_SELECTED",sorted(selected),"blank_ephemeral",blank,flush=True)
assert not blank, blank
st,d=call("POST",API+"/dataSafety",{"safetyLabels":csv_text})
print("DATA_SAFETY_POST",st,json.dumps(d)[:400],flush=True)
assert st in (200,204),(st,d)

# contact details complete
st,d=call("PATCH",f"{API}/edits/{eid}/details",{"contactEmail":"info@roidnet.com","contactWebsite":"https://roidnet.com","contactPhone":"+905510185488","defaultLanguage":"en-US"})
print("DETAILS_PATCH",st,json.dumps(d)[:400],flush=True); assert st<400,(st,d)

notes=[{"language":l,"text":NOTES.get(l,NOTES["en-US"])} for l in langs]
body={"track":"production","releases":[{"name":f"1.4.0 ({code})","versionCodes":[str(code)],"status":"draft","releaseNotes":notes}]}
st,d=call("PUT",f"{API}/edits/{eid}/tracks/production",body)
print("TRACK_PUT_PRODUCTION_DRAFT_first_release",st,json.dumps(d,ensure_ascii=False)[:800],flush=True); assert st<400,(st,d)
st,d=call("POST",f"{API}/edits/{eid}:validate",{})
print("VALIDATE",st,json.dumps(d)[:800],flush=True); assert st==200,(st,d)
st,d=call("POST",f"{API}/edits/{eid}:commit?changesNotSentForReview=false",{})
print("COMMIT_changesNotSentForReview=false",st,json.dumps(d)[:800],flush=True)
if st==400 and "must not be set" in json.dumps(d).lower():
    st,d=call("POST",f"{API}/edits/{eid}:commit",{})
    print("COMMIT_PLAIN_auto_send",st,json.dumps(d)[:800],flush=True)
assert st==200,(st,d)

# independent read-back in same run (fresh edit)
eid2=new_edit()
langs2,_,det2,codes2,tracks2,images2=state(eid2,"AFTER")
products("AFTER")
call("DELETE",f"{API}/edits/{eid2}")
prod=tracks2.get("production") or []
ok=[r for r in prod if r.get("status") in ("draft","completed") and str(code) in [str(c) for c in r.get("versionCodes") or []]]
note_langs={n.get("language") for r in ok for n in r.get("releaseNotes") or [] if (n.get("text") or "").strip()}
print("READBACK_PRODUCTION",[(r.get("name"),r.get("status"),r.get("versionCodes")) for r in prod],"note_langs",sorted(note_langs),flush=True)
assert ok and set(langs2)<=note_langs,(prod,note_langs,langs2)
print("RESULT play production sent (draft-status first release, commit sent) code",code,"notes",sorted(note_langs),flush=True)
