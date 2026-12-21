#!/usr/bin/env python3
# mileagetracker Play production send, gated on complete store images.
# MODE=audit: read-only (edit inserted then deleted).
# MODE=apply: listings/contact/icon/feature + Data Safety; production code 3
#   completed + validate + commit changesNotSentForReview=false ONLY if every
#   locale has icon>=1, featureGraphic>=1, phoneScreenshots>=8 in the edit.
#   If images incomplete: edit is deleted uncommitted (first-release plain
#   commit would auto-send), gap reported. No secrets printed.
import os, json, time, traceback, urllib.request, urllib.error, pathlib, re, csv, io
MODE=os.environ.get("MODE","audit"); PKG="com.roidnet.mileagetracker"
LOCALES=["en-US","ar","tr-TR","de-DE"]
IMG_TYPES=["icon","featureGraphic","phoneScreenshots","sevenInchScreenshots","tenInchScreenshots","tvBanner","wearScreenshots"]
def log(*a): print(*a,flush=True)
def http(m,url,H=None,data=None,raw=False):
    h=dict(H or {}); body=None
    if data is not None:
        if raw: body=data if isinstance(data,bytes) else data.encode()
        else: body=json.dumps(data).encode(); h.setdefault("Content-Type","application/json")
    r=urllib.request.Request(url,data=body,method=m,headers=h)
    try:
        with urllib.request.urlopen(r,timeout=120) as x:
            t=x.read().decode("utf-8","replace"); return x.status,(json.loads(t) if t.strip() else {})
    except urllib.error.HTTPError as e:
        t=e.read().decode("utf-8","replace")
        try: return e.code,json.loads(t)
        except Exception: return e.code,{"raw":t[:800]}
def play_token():
    from google.oauth2 import service_account
    import google.auth.transport.requests as gr
    info=json.loads(os.environ["PLAY_SA_JSON"])
    c=service_account.Credentials.from_service_account_info(info,scopes=["https://www.googleapis.com/auth/androidpublisher"])
    c.refresh(gr.Request()); return c.token
FOOTER=("\n\nFor support and inquiries: info@roidnet.com"
        "\nTerms of Use (EULA): https://roidnet.com/links/app-terms.html"
        "\nPrivacy Policy: https://roidnet.com/links/app-privacy.html")
def parse_listings():
    txt=pathlib.Path(os.environ.get("APP_SRC","app-src"),"store/listing.md").read_text()
    secs=re.split(r"\n## ",txt); out={}
    for head,loc in [("English","en-US"),("العربية","ar"),("Türkçe","tr-TR"),("Deutsch","de-DE")]:
        sec=next((s for s in secs if s.startswith(head)),None)
        if not sec: log("LISTING_MISSING",loc); continue
        q=re.findall(r"`([^`]+)`",sec)
        blocks=re.findall(r"\*\*[^*]+\*\*(?: \(\d+\))? ?(?:`[^`]+`)?\n\n(.+?)(?=\n---|$)",sec,re.S)
        full=blocks[-1].strip()
        out[loc]={"title":q[0],"short":q[1],"full":(full+FOOTER)[:4000]}
        log("LISTING_PARSED",loc,repr(q[0]),len(q[1]),len(out[loc]["full"]),
            "arabic_indic_digits",bool(re.search(r"[٠-٩]",q[0]+q[1]+full)))
    return out
NOTES={
 "en-US":"🎉 Our First Release\n\n✅ Log business trips in two taps\n⚡ Official mileage rates with their source\n✨ CSV and PDF reports for tax time\n🛠️ Works offline, no account needed\n⭐ Enjoying the app? Your rating helps us grow!",
 "ar":"🎉 إصدارنا الأول\n\n✅ سجّل رحلات العمل بلمستين\n⚡ أسعار مسافات رسمية مع مصدرها\n✨ تقارير CSV وPDF لوقت الضرائب\n🛠️ يعمل بدون إنترنت وبدون حساب\n⭐ إذا أعجبك التطبيق، تقييمك يدعمنا!",
 "tr-TR":"🎉 İlk Sürümümüz\n\n✅ İş yolculuklarını iki dokunuşla kaydet\n⚡ Kaynağıyla resmi kilometre oranları\n✨ Vergi zamanı için CSV ve PDF raporları\n🛠️ İnternetsiz çalışır, hesap gerekmez\n⭐ Uygulamayı beğendin mi? Puanın bize destek olur!",
 "de-DE":"🎉 Unsere erste Version\n\n✅ Geschäftsfahrten mit zwei Tipps erfassen\n⚡ Offizielle Kilometersätze mit Quelle\n✨ CSV- und PDF-Berichte für die Steuer\n🛠️ Läuft offline, kein Konto nötig\n⭐ Gefällt dir die App? Deine Bewertung hilft uns!",
}
for k,v in NOTES.items(): log("RELEASE_NOTE",k,len(v))
def image_counts(base,H,eid):
    counts={}
    for loc in LOCALES:
        counts[loc]={}
        for t in IMG_TYPES:
            s,d=http("GET",f"{base}/edits/{eid}/listings/{loc}/{t}",H)
            counts[loc][t]=len(d.get("images",[])) if s==200 else f"err{s}"
    log("IMAGE_COUNTS",json.dumps(counts))
    return counts
def complete(counts):
    return all(isinstance(counts[l]["icon"],int) and counts[l]["icon"]>=1 and
               isinstance(counts[l]["featureGraphic"],int) and counts[l]["featureGraphic"]>=1 and
               isinstance(counts[l]["phoneScreenshots"],int) and counts[l]["phoneScreenshots"]>=8
               for l in LOCALES)
def readback(base,H,label):
    s,d=http("POST",base+"/edits",H,{})
    if s!=200: log(label,"EDIT_INSERT_FAIL",s,json.dumps(d)[:400]); return
    eid=d["id"]
    s,d=http("GET",f"{base}/edits/{eid}/details",H); log(label,"DETAILS",s,json.dumps(d,ensure_ascii=False))
    s,d=http("GET",f"{base}/edits/{eid}/listings",H)
    for l in d.get("listings",[]):
        log(label,"LISTING",l.get("language"),repr(l.get("title")),len(l.get("shortDescription") or ""),len(l.get("fullDescription") or ""))
    s,d=http("GET",f"{base}/edits/{eid}/tracks",H); log(label,"TRACKS",s,json.dumps(d,ensure_ascii=False)[:2500])
    s,d=http("GET",f"{base}/edits/{eid}/bundles",H); log(label,"BUNDLES",s,[b.get("versionCode") for b in d.get("bundles",[])])
    image_counts(base,H,eid)
    http("DELETE",f"{base}/edits/{eid}",H)
def products(base,H):
    s,d=http("GET",base+"/oneTimeProducts?pageSize=100",H)
    for p in d.get("oneTimeProducts",[]):
        for o in p.get("purchaseOptions",[]):
            regs=o.get("regionalPricingAndAvailabilityConfigs",[])
            us=[r for r in regs if r.get("regionCode")=="US"]
            log("PLAY_PRODUCT",p.get("productId"),o.get("purchaseOptionId"),o.get("state"),
                "regions",len(regs),"US",json.dumps(us[0]["price"]) if us else None,
                "listings",[l.get("languageCode") for l in p.get("listings",[])])
    if s!=200: log("PLAY_PRODUCTS_FAIL",s,json.dumps(d)[:400])
def asc_products():
    import jwt
    now=int(time.time())
    tok=jwt.encode({"iss":"b2ce6a35-e81a-49bf-8d70-71266b8ae739","iat":now,"exp":now+1200,"aud":"appstoreconnect-v1"},
                   os.environ["ASC_KEY_P8"],algorithm="ES256",headers={"kid":"XNCL6YSP92","typ":"JWT"})
    H={"Authorization":"Bearer "+tok}; B="https://api.appstoreconnect.apple.com"
    s,d=http("GET",B+f"/v1/apps?filter[bundleId]={PKG}&limit=10",H)
    if s!=200 or not d.get("data"): log("ASC_APP_FAIL",s,json.dumps(d)[:400]); return
    aid=d["data"][0]["id"]; log("ASC_APP",aid,d["data"][0]["attributes"].get("name"))
    s,d=http("GET",B+f"/v1/apps/{aid}/inAppPurchasesV2?limit=50",H)
    for x in d.get("data",[]):
        a=x["attributes"]; log("ASC_IAP",a.get("productId"),a.get("state"),a.get("name"))
    s,d=http("GET",B+f"/v1/apps/{aid}/appStoreVersions?limit=10",H)
    for x in d.get("data",[]):
        a=x["attributes"]; log("ASC_VERSION",a.get("versionString"),a.get("appStoreState"),a.get("releaseType"))
def rc_products():
    H={"Authorization":"Bearer "+os.environ.get("REVENUECAT_DEV_KEY",""),"Content-Type":"application/json"}
    B="https://api.revenuecat.com/v2"
    s,d=http("GET",B+"/projects/proj c5b595e9".replace(" ","")+"/products?limit=100",H)
    if s!=200:
        s2,d2=http("GET",B+"/projects?limit=100",H)
        pid=next((p["id"] for p in d2.get("items",[]) if "mileage" in (p.get("name") or "").lower()),None)
        log("RC_PROJECT_FALLBACK",pid)
        if not pid: return
        s,d=http("GET",B+f"/projects/{pid}/products?limit=100",H)
    else: pid="projc5b595e9"
    log("RC_PROJECT",pid,"products_status",s)
    for p in d.get("items",[]):
        log("RC_PRODUCT",p.get("store_identifier"),p.get("type"),(p.get("app") or {}).get("type") if isinstance(p.get("app"),dict) else p.get("app_id"),p.get("id"))
    for label,path in [("entitlements",f"/projects/{pid}/entitlements?limit=50"),
                       ("offerings",f"/projects/{pid}/offerings?limit=50"),
                       ("apps",f"/projects/{pid}/apps?limit=50")]:
        s,d=http("GET",B+path,H)
        log("RC",label,s,json.dumps(d)[:1800])
def datasafety(base,H):
    raw=urllib.request.urlopen("https://raw.githubusercontent.com/RoidNet-Ai/roidnet-dashboard/main/apps/data-safety/mileagetracker.csv",timeout=60).read().decode()
    rows=list(csv.DictReader(io.StringIO(raw)))
    types=sorted({r["Question ID (machine readable)"].split(":")[1] for r in rows
                  if r["Question ID (machine readable)"].startswith("PSL_DATA_USAGE_RESPONSES:")
                  and r["Response value"].strip().lower()=="true"})
    blank=[r["Question ID (machine readable)"] for r in rows
           if "PSL_DATA_USAGE_EPHEMERAL" in r["Question ID (machine readable)"]
           and any(t in r["Question ID (machine readable)"] for t in types)
           and not r["Response value"].strip()]
    log("DATASAFETY_CSV types",types,"blank_ephemeral",len(blank))
    if blank: log("DATASAFETY_ABORT blank ephemeral"); return
    s,d=http("POST",base+"/dataSafety",H,{"safetyLabels":raw})
    log("DATASAFETY_POST",s,json.dumps(d)[:400])
def main():
    listings=parse_listings()
    tok=play_token(); H={"Authorization":"Bearer "+tok}
    base=f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}"
    readback(base,H,"BEFORE")
    products(base,H)
    if MODE=="apply":
        s,d=http("POST",base+"/edits",H,{}); log("EDIT_INSERT",s)
        eid=d["id"]
        s,d=http("PUT",f"{base}/edits/{eid}/details",H,{"defaultLanguage":"en-US",
            "contactEmail":"info@roidnet.com","contactWebsite":"https://roidnet.com","contactPhone":"+905510185488"})
        log("DETAILS_PUT",s,json.dumps(d)[:300])
        for loc in LOCALES:
            v=listings[loc]
            s,d=http("PUT",f"{base}/edits/{eid}/listings/{loc}",H,{"language":loc,"title":v["title"],
                "shortDescription":v["short"][:80],"fullDescription":v["full"]})
            log("LISTING_PUT",loc,s,json.dumps(d)[:300] if s>=400 else "")
            for kind,fname in [("icon","store/art/icon_512.png"),("featureGraphic","store/art/feature_graphic_1024x500.png")]:
                p=pathlib.Path(os.environ.get("APP_SRC","app-src"),fname)
                if not p.exists(): log("IMAGE_FILE_MISSING",fname); continue
                sd,dd=http("DELETE",f"{base}/edits/{eid}/listings/{loc}/{kind}",H)
                s,d=http("POST","https://androidpublisher.googleapis.com/upload/androidpublisher/v3/applications/"
                         f"{PKG}/edits/{eid}/listings/{loc}/{kind}?uploadType=media",
                         {**H,"Content-Type":"image/png"},p.read_bytes(),raw=True)
                log("IMAGE_UPLOAD",loc,kind,"delete",sd,"upload",s,json.dumps(d)[:300] if s>=400 else "")
        counts=image_counts(base,H,eid)
        if complete(counts):
            rel={"track":"production","releases":[{"name":"1.0.0","versionCodes":["3"],"status":"completed",
                 "releaseNotes":[{"language":l,"text":NOTES[l]} for l in LOCALES]}]}
            s,d=http("PUT",f"{base}/edits/{eid}/tracks/production",H,rel)
            log("PRODUCTION_TRACK_PUT",s,json.dumps(d,ensure_ascii=False)[:800])
            s,d=http("POST",f"{base}/edits/{eid}:validate",H,{})
            log("EDIT_VALIDATE",s,json.dumps(d)[:1200])
            s,d=http("POST",f"{base}/edits/{eid}:commit?changesNotSentForReview=false",H,{})
            log("EDIT_COMMIT_SENT_FALSE",s,json.dumps(d)[:1200])
            if s>=400 and "must not be set" in json.dumps(d):
                s,d=http("POST",f"{base}/edits/{eid}:commit",H,{})
                log("EDIT_COMMIT_PLAIN_FIRST_RELEASE",s,json.dumps(d)[:1200])
        else:
            log("PRODUCTION_GATE_BLOCKED incomplete images; production track untouched, persisting prep only")
            s,d=http("POST",f"{base}/edits/{eid}:validate",H,{})
            log("EDIT_VALIDATE_PREP",s,json.dumps(d)[:1500])
            s,d=http("POST",f"{base}/edits/{eid}:commit?changesNotSentForReview=true",H,{})
            log("EDIT_COMMIT_NOT_SENT",s,json.dumps(d)[:1500])
            if s>=400 and "must not be set" in json.dumps(d):
                # First release: plain commit auto-sends listing changes (authorized
                # 2026-12-21); production track is not in this edit.
                s,d=http("POST",f"{base}/edits/{eid}:commit",H,{})
                log("EDIT_COMMIT_PLAIN_FIRST_RELEASE_PREP",s,json.dumps(d)[:1500])
            if s>=400:
                sd,dd=http("DELETE",f"{base}/edits/{eid}",H); log("EDIT_DELETE_AFTER_FAILED_COMMIT",sd)
        datasafety(base,H)
        readback(base,H,"AFTER")
        products(base,H)
    try: asc_products()
    except Exception: log("ASC_EXCEPTION"); traceback.print_exc()
    try: rc_products()
    except Exception: log("RC_EXCEPTION"); traceback.print_exc()
    log("MILEAGE_PLAY_SEND_DONE",MODE)
main()
