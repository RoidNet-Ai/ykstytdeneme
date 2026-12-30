#!/usr/bin/env python3
"""phonewallpaper disable_ads listing mention (omar2-audit #37).
Modes: inspect | apply | verify
Play: if disable_ads one-time product is ACTIVE and a listing fullDescription
does not mention removing ads, insert one simple localized sentence before the
privacy/terms block, validate, commit changesNotSentForReview=false (explicit
send), fresh-edit read-back. Refuses if a production draft exists.
Apple: never withdraws/disturbs WAITING_FOR_REVIEW/IN_REVIEW. Edits description
only on an editable version; if none, prints APPLE_BLOCKED_IN_REVIEW and the
prepared text applies to the next editable version. If Apple has no
disable_ads IAP, the Apple sentence says Premium removes ads (no one-time
claim for a product Apple does not sell).
RevenueCat: read-only linking check. No prices are changed anywhere.
"""
import base64, json, os, sys, time, urllib.error, urllib.parse, urllib.request
PKG="com.roidnet.phonewallpaper"
MODE=os.environ.get("MODE","inspect")
assert MODE in ("inspect","apply","verify"),MODE
ASC_KEY_ID=os.environ.get("ASC_KEY_ID","XNCL6YSP92")
ASC_ISSUER_ID=os.environ.get("ASC_ISSUER_ID","b2ce6a35-e81a-49bf-8d70-71266b8ae739")
PRIV="https://roidnet.com/links/app-privacy.html"; TERMS="https://roidnet.com/links/app-terms.html"
# One simple sentence per Play locale. No price wording. Latin digits only.
SENT={
"en-US":"Remove Ads is a one-time purchase that removes ads. It does not open Premium wallpapers.",
"ar":"إزالة الإعلانات عملية شراء مرة واحدة تزيل الإعلانات. وهي لا تفتح الخلفيات المميزة.",
"tr-TR":"Reklamları Kaldır, reklamları kaldıran tek seferlik bir satın almadır. Premium duvar kağıtlarını açmaz.",
"de-DE":"Werbung entfernen ist ein einmaliger Kauf, der Werbung entfernt. Er schaltet keine Premium-Wallpaper frei.",
"fr-FR":"Supprimer les publicités est un achat unique qui supprime les publicités. Il n'ouvre pas les fonds Premium.",
"es-ES":"Quitar anuncios es una compra única que quita los anuncios. No abre los fondos Premium.",
"es-419":"Quitar anuncios es una compra única que quita los anuncios. No abre los fondos Premium.",
"pt-BR":"Remover anúncios é uma compra única que remove os anúncios. Não abre os papéis de parede Premium.",
"it-IT":"Rimuovi annunci è un acquisto unico che rimuove gli annunci. Non apre gli sfondi Premium.",
"nl-NL":"Advertenties verwijderen is een eenmalige aankoop die advertenties verwijdert. Het opent geen Premium-achtergronden.",
"ru-RU":"Удаление рекламы — это разовая покупка, которая убирает рекламу. Она не открывает Premium-обои.",
"uk":"Видалення реклами — це разова покупка, яка прибирає рекламу. Вона не відкриває Premium-шпалери.",
"pl-PL":"Usuń reklamy to jednorazowy zakup, który usuwa reklamy. Nie otwiera tapet Premium.",
"cs-CZ":"Odebrat reklamy je jednorázový nákup, který odebere reklamy. Neotevře Premium tapety.",
"sk":"Odstrániť reklamy je jednorazový nákup, ktorý odstráni reklamy. Neotvorí Premium tapety.",
"hu-HU":"A Hirdetések eltávolítása egyszeri vásárlás, amely eltávolítja a hirdetéseket. Nem nyitja meg a Premium háttérképeket.",
"ro":"Elimină reclamele este o achiziție unică ce elimină reclamele. Nu deschide tapetele Premium.",
"da-DK":"Fjern annoncer er et engangskøb, der fjerner annoncer. Det åbner ikke Premium-tapeter.",
"fi-FI":"Mainosten poisto on kertaluonteinen osto, joka poistaa mainokset. Se ei avaa Premium-taustakuvia.",
"sv-SE":"Ta bort annonser är ett engångsköp som tar bort annonser. Det öppnar inte Premium-bakgrundsbilder.",
"no-NO":"Fjern annonser er et engangskjøp som fjerner annonser. Det åpner ikke Premium-bakgrunner.",
"id":"Hapus Iklan adalah pembelian satu kali yang menghapus iklan. Ini tidak membuka wallpaper Premium.",
"vi":"Xóa quảng cáo là một lần mua duy nhất giúp xóa quảng cáo. Nó không mở hình nền Premium.",
"th":"ลบโฆษณาเป็นการซื้อครั้งเดียวที่ลบโฆษณา ไม่ได้เปิดวอลเปเปอร์ Premium",
"hi-IN":"विज्ञापन हटाएँ एक बार की खरीद है जो विज्ञापन हटाती है। यह Premium वॉलपेपर नहीं खोलती।",
"ja-JP":"広告を削除は、広告を削除する1回限りの購入です。Premium壁紙は開きません。",
"ko-KR":"광고 제거는 광고를 제거하는 일회성 구매입니다. Premium 배경화면은 열리지 않습니다.",
"zh-CN":"移除广告是一次性购买，可移除广告。它不会打开 Premium 壁纸。",
"iw-IL":"הסרת פרסומות היא רכישה חד-פעמית שמסירה פרסומות. היא לא פותחת רקעי Premium.",
}
APPLE_SENT={
"en":"Remove Ads is a one-time purchase that removes ads. It does not open Premium wallpapers.",
"ar":"إزالة الإعلانات عملية شراء مرة واحدة تزيل الإعلانات. وهي لا تفتح الخلفيات المميزة.",
}
APPLE_PREMIUM_SENT={
"en":"Premium also removes ads while your subscription is active.",
"ar":"الاشتراك المميز يزيل الإعلانات أيضًا طوال مدة الاشتراك.",
}
ADS_WORDS=["remove ads","removes ads","ads removed","disable_ads","إزالة الإعلانات","يزيل الإعلانات","بلا إعلانات","reklamları kaldır","werbung entfernen","supprimer les publicités","quitar anuncios","remover anúncios","rimuovi annunci","advertenties verwijderen","удаление рекламы","видалення реклами","usuń reklamy","odebrat reklamy","odstrániť reklamy","hirdetések eltávolítása","elimină reclamele","fjern annoncer","mainosten poisto","ta bort annonser","hapus iklan","xóa quảng cáo","ลบโฆษณา","विज्ञापन हटाएँ","広告を削除","광고 제거","移除广告","הסרת פרסומות"]
def mentions_ads(text):
    t=(text or "").lower(); return any(w in t for w in ADS_WORDS)
def b64u(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()
def http(method,url,token,body=None):
    req=urllib.request.Request(url,data=json.dumps(body).encode() if body is not None else None,method=method,headers={"Authorization":f"Bearer {token}","Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=180) as r:
            p=r.read().decode(); return r.status,json.loads(p or "{}")
    except urllib.error.HTTPError as e:
        p=e.read().decode(errors="replace")
        if e.code==429: print("HARD_STOP_429",url.split("?")[0]); os._exit(2)
        try: return e.code,json.loads(p)
        except Exception: return e.code,{"raw":p[:800]}
# ---------- Play ----------
def play_token():
    for n in ("GOOGLE_PLAY_SERVICE_ACCOUNT_JSON","FIREBASE_SA_JSON"):
        raw=os.environ.get(n,"").strip()
        if not raw: continue
        try: sa=json.loads(raw)
        except Exception: sa=json.loads(base64.b64decode(raw))
        now=int(time.time())
        h=b64u(json.dumps({"alg":"RS256","typ":"JWT"}).encode())
        c=b64u(json.dumps({"iss":sa["client_email"],"scope":"https://www.googleapis.com/auth/androidpublisher","aud":"https://oauth2.googleapis.com/token","iat":now,"exp":now+3600}).encode())
        from cryptography.hazmat.primitives import hashes,serialization
        from cryptography.hazmat.primitives.asymmetric import padding
        k=serialization.load_pem_private_key(sa["private_key"].replace("\\n","\n").encode(),password=None)
        sig=k.sign(f"{h}.{c}".encode(),padding.PKCS1v15(),hashes.SHA256())
        body=urllib.parse.urlencode({"grant_type":"urn:ietf:params:oauth:grant-type:jwt-bearer","assertion":f"{h}.{c}.{b64u(sig)}"}).encode()
        with urllib.request.urlopen(urllib.request.Request("https://oauth2.googleapis.com/token",data=body,method="POST"),timeout=60) as r:
            print("PLAY_SA_FROM",n); return json.loads(r.read())["access_token"]
    raise SystemExit("no Play SA secret")
PT=play_token(); PB=f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}"
def money_fmt(m):
    if not m: return None
    return f"{m.get('currencyCode')} {float(m.get('units',0))+m.get('nanos',0)/1e9:.2f}"
def play_products(tag):
    out={}
    st,d=http("GET",f"{PB}/subscriptions?pageSize=50",PT); print(tag,"PLAY_SUBS",st)
    for s in d.get("subscriptions",[]):
        out[s["productId"]]=s
        for bp in s.get("basePlans",[]):
            pick={c["regionCode"]:money_fmt(c.get("price")) for c in bp.get("regionalConfigs",[]) if c["regionCode"] in ("US","TR","SA")}
            print(tag,"PLAY_SUB",s["productId"],bp.get("basePlanId"),bp.get("state"),"regions",len(bp.get("regionalConfigs",[])),pick,"listings",[(l.get("languageCode"),l.get("title")) for l in s.get("listings",[])])
    st,d=http("GET",f"{PB}/oneTimeProducts?pageSize=50",PT); print(tag,"PLAY_ONETIME",st)
    for s in d.get("oneTimeProducts",[]):
        out[s["productId"]]=s
        print(tag,"PLAY_OTP_LISTINGS",s["productId"],json.dumps(s.get("listings",[]),ensure_ascii=False)[:1200])
        for po in s.get("purchaseOptions",[]):
            cfgs=po.get("regionalPricingAndAvailabilityConfigs",[])
            pick={c["regionCode"]:money_fmt(c.get("price")) for c in cfgs if c["regionCode"] in ("US","TR","SA")}
            print(tag,"PLAY_OTP",s["productId"],po.get("purchaseOptionId"),po.get("state"),"regions",len(cfgs),pick)
    return out
def play_listings(tag):
    st,ed=http("POST",f"{PB}/edits",PT,{}); assert st==200,ed; eid=ed["id"]
    try:
        st,det=http("GET",f"{PB}/edits/{eid}/details",PT)
        print(tag,"PLAY_DETAILS",st,"defaultLanguage",det.get("defaultLanguage"),"contactEmail",det.get("contactEmail"),"contactWebsite",det.get("contactWebsite"),"contactPhone_present",bool(det.get("contactPhone")))
        st,ls=http("GET",f"{PB}/edits/{eid}/listings",PT); assert st==200,ls
        listings=ls.get("listings",[])
        print(tag,"PLAY_LISTINGS_COUNT",len(listings))
        for l in listings:
            full=l.get("fullDescription") or ""
            print(tag,"PLAY_LISTING",l["language"],"title",repr(l.get("title")),"shortlen",len(l.get("shortDescription") or ""),"fulllen",len(full),"mentions_ads",mentions_ads(full),"sent_present",SENT.get(l["language"],"") in full if l["language"] in SENT else "no_map","privacy",PRIV in full,"terms",TERMS in full)
            if l["language"] in ("en-US","ar"):
                print(tag,"PLAY_FULL",l["language"],repr(full))
        st,tr=http("GET",f"{PB}/edits/{eid}/tracks/production",PT)
        rels=[(r.get("name"),r.get("status"),r.get("versionCodes")) for r in tr.get("releases",[])]
        print(tag,"PLAY_PRODUCTION",st,rels)
        return listings,rels
    finally:
        http("DELETE",f"{PB}/edits/{eid}",PT)
def insert_sentence(full,sent):
    if sent in full: return full
    idx=full.find(PRIV)
    if idx>0:
        start=full.rfind("\n\n",0,idx)
        if start>0:
            return full[:start]+"\n\n"+sent+full[start:]
    return full.rstrip()+"\n\n"+sent
def play_apply(prods):
    otp=prods.get("disable_ads"); assert otp,"disable_ads missing on Play"
    states=[po.get("state") for po in otp.get("purchaseOptions",[])]
    assert "ACTIVE" in states,f"disable_ads not ACTIVE {states}"
    listings,rels=play_listings("BEFORE")
    assert not any(s=="draft" for _,s,_ in rels),f"production draft exists {rels}"
    missing=[l["language"] for l in listings if l["language"] not in SENT]
    assert not missing,f"no sentence mapped for {missing}"
    todo=[l for l in listings if SENT[l["language"]] not in (l.get("fullDescription") or "")]
    print("PLAY_TODO",[l["language"] for l in todo])
    if not todo:
        print("PLAY_ALREADY_OK"); return
    st,ed=http("POST",f"{PB}/edits",PT,{}); assert st==200,ed; eid=ed["id"]
    print("PLAY_EDIT",eid)
    for l in todo:
        lang=l["language"]; new_full=insert_sentence(l.get("fullDescription") or "",SENT[lang])
        assert len(new_full)<=4000,(lang,len(new_full))
        assert PRIV in new_full and TERMS in new_full,lang
        assert not any("\u0660"<=ch<="\u0669" or "\u06f0"<=ch<="\u06f9" for ch in new_full),lang
        body={"language":lang,"title":l.get("title"),"shortDescription":l.get("shortDescription"),"fullDescription":new_full}
        if l.get("video"): body["video"]=l["video"]
        st,r=http("PUT",f"{PB}/edits/{eid}/listings/{lang}",PT,body)
        print("PLAY_PUT",lang,st,"fulllen",len(new_full))
        assert st==200,(lang,r)
        assert r.get("title")==l.get("title"),lang
    st,r=http("POST",f"{PB}/edits/{eid}:validate",PT,{})
    print("PLAY_VALIDATE",st,json.dumps(r)[:400] if st!=200 else ""); assert st==200,r
    st,r=http("POST",f"{PB}/edits/{eid}:commit?changesNotSentForReview=false",PT,{})
    print("PLAY_COMMIT_SEND",st,json.dumps(r)[:400]); assert st==200,r
# ---------- Apple ----------
def asc_token():
    key=os.environ.get("ASC_KEY_P8","").strip()
    if "BEGIN" not in key: key="-----BEGIN PRIVATE KEY-----\n"+key+"\n-----END PRIVATE KEY-----\n"
    now=int(time.time())
    h=b64u(json.dumps({"alg":"ES256","kid":ASC_KEY_ID,"typ":"JWT"}).encode())
    c=b64u(json.dumps({"iss":ASC_ISSUER_ID,"iat":now,"exp":now+1200,"aud":"appstoreconnect-v1"}).encode())
    from cryptography.hazmat.primitives import hashes,serialization
    from cryptography.hazmat.primitives.asymmetric import ec,utils
    priv=serialization.load_pem_private_key(key.encode(),password=None)
    der=priv.sign(f"{h}.{c}".encode(),ec.ECDSA(hashes.SHA256()))
    r,s=utils.decode_dss_signature(der); sig=r.to_bytes(32,"big")+s.to_bytes(32,"big")
    return f"{h}.{c}.{b64u(sig)}"
AT=asc_token(); AB="https://api.appstoreconnect.apple.com"
def aget_all(path):
    out,url=[],AB+path
    while url:
        st,d=http("GET",url,AT)
        if st>=400: print("ASC_GET_FAILED",st,url.split("?")[0],json.dumps(d)[:400]); break
        out+=d.get("data",[]); url=(d.get("links") or {}).get("next")
    return out
EDITABLE={"PREPARE_FOR_SUBMISSION","DEVELOPER_REJECTED","REJECTED","METADATA_REJECTED"}
def apple_state(tag):
    apps=aget_all(f"/v1/apps?filter[bundleId]={PKG}&limit=5")
    print(tag,"ASC_APPS",[(a["id"],a["attributes"].get("name"),a["attributes"].get("bundleId"),a["attributes"].get("primaryLocale")) for a in apps])
    assert len(apps)==1 and apps[0]["attributes"].get("bundleId")==PKG
    aid=apps[0]["id"]
    versions=aget_all(f"/v1/apps/{aid}/appStoreVersions?limit=20&filter[platform]=IOS")
    ver_locs={}
    for v in versions:
        a=v["attributes"]; locs=aget_all(f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations?limit=50")
        ver_locs[v["id"]]=locs
        print(tag,"ASC_VERSION",v["id"],a.get("versionString"),a.get("appStoreState"),a.get("releaseType"))
        for l in locs:
            la=l["attributes"]; desc=la.get("description") or ""
            print(tag,"ASC_LOC",a.get("versionString"),la.get("locale"),"desclen",len(desc),"mentions_ads",mentions_ads(desc),"privacy",PRIV in desc,"terms",TERMS in desc,"promo",repr(la.get("promotionalText"))[:160])
            if (la.get("locale") or "").startswith(("en","ar")):
                print(tag,"ASC_DESC",la.get("locale"),repr(desc))
    # IAPs (non-consumable etc.)
    iaps=aget_all(f"/v1/apps/{aid}/inAppPurchasesV2?limit=50")
    print(tag,"ASC_IAPS",[(i["attributes"].get("productId"),i["attributes"].get("name"),i["attributes"].get("state"),i["attributes"].get("inAppPurchaseType")) for i in iaps])
    for i in iaps:
        locs=aget_all(f"/v2/inAppPurchases/{i['id']}/inAppPurchaseLocalizations?limit=50")
        print(tag,"ASC_IAP_LOCS",i["attributes"].get("productId"),[(l["attributes"].get("locale"),l["attributes"].get("name"),l["attributes"].get("description")) for l in locs])
        st,d=http("GET",f"{AB}/v2/inAppPurchases/{i['id']}/iapPriceSchedule?include=manualPrices,automaticPrices&limit=5",AT)
        print(tag,"ASC_IAP_PRICE_SCHEDULE",i["attributes"].get("productId"),st,json.dumps(d)[:600])
    groups=aget_all(f"/v1/apps/{aid}/subscriptionGroups?limit=20")
    for g in groups:
        subs=aget_all(f"/v1/subscriptionGroups/{g['id']}/subscriptions?limit=50")
        for s in subs:
            a=s["attributes"]
            print(tag,"ASC_SUB",a.get("productId"),a.get("state"),a.get("subscriptionPeriod"))
    return aid,versions,ver_locs,iaps
def apple_apply(aid,versions,ver_locs,iaps):
    has_disable=any(i["attributes"].get("productId")=="disable_ads" for i in iaps)
    print("APPLE_HAS_DISABLE_ADS",has_disable)
    editable=[v for v in versions if v["attributes"].get("appStoreState") in EDITABLE]
    in_review=[v for v in versions if v["attributes"].get("appStoreState") in ("WAITING_FOR_REVIEW","IN_REVIEW")]
    print("APPLE_EDITABLE",[(v["attributes"].get("versionString"),v["attributes"].get("appStoreState")) for v in editable])
    print("APPLE_IN_REVIEW",[(v["attributes"].get("versionString"),v["attributes"].get("appStoreState")) for v in in_review])
    if not editable:
        print("APPLE_BLOCKED_NO_EDITABLE prepared text applies next editable version; not disturbing in-review")
        return False
    sent_map=APPLE_SENT if has_disable else APPLE_PREMIUM_SENT
    changed=0
    for v in editable:
        for l in ver_locs[v["id"]]:
            la=l["attributes"]; locale=la.get("locale") or ""; desc=la.get("description") or ""
            key="ar" if locale.startswith("ar") else "en"; sent=sent_map[key]
            if sent in desc: continue
            new_desc=insert_sentence(desc,sent)
            assert len(new_desc)<=4000,(locale,len(new_desc))
            st,d=http("PATCH",f"{AB}/v1/appStoreVersionLocalizations/{l['id']}",AT,{"data":{"type":"appStoreVersionLocalizations","id":l["id"],"attributes":{"description":new_desc}}})
            print("ASC_PATCH_DESC",v["attributes"].get("versionString"),locale,st,json.dumps(d)[:400] if st!=200 else "")
            assert st==200,d; changed+=1
    print("APPLE_CHANGED_LOCS",changed)
    return True
# ---------- RevenueCat ----------
def rc_state(tag):
    key=os.environ.get("REVENUECAT_DEV_KEY","").strip()
    if not key: print(tag,"RC_NO_KEY"); return
    projects,url=[],"https://api.revenuecat.com/v2/projects?limit=100"
    while url:
        st,d=http("GET",url,key)
        if st>=400: print(tag,"RC_PROJECTS_FAILED",st,json.dumps(d)[:300]); return
        projects+=d.get("items",[]); url=d.get("next_page")
    proj=next((p for p in projects if (p.get("name") or "").strip().lower()=="phonewallpaper"),None)
    print(tag,"RC_PROJECT",proj["id"] if proj else None,proj.get("name") if proj else None,"of",len(projects))
    if not proj: return
    pid=proj["id"]
    st,d=http("GET",f"https://api.revenuecat.com/v2/projects/{pid}/apps?limit=100",key)
    for a in d.get("items",[]):
        det=a.get("app_store") or a.get("play_store") or {}
        print(tag,"RC_APP",a["id"],a.get("type"),a.get("name"),det.get("bundle_id") or det.get("package_name"))
    st,d=http("GET",f"https://api.revenuecat.com/v2/projects/{pid}/products?limit=100",key)
    for p in d.get("items",[]):
        print(tag,"RC_PRODUCT",p.get("app_id"),p.get("store_identifier"),p.get("type"),p["id"],p.get("state"))
    st,d=http("GET",f"https://api.revenuecat.com/v2/projects/{pid}/entitlements?limit=100",key)
    for e in d.get("items",[]):
        st2,att=http("GET",f"https://api.revenuecat.com/v2/projects/{pid}/entitlements/{e['id']}/products?limit=100",key)
        print(tag,"RC_ENTITLEMENT",e.get("lookup_key"),[(p.get("app_id"),p.get("store_identifier")) for p in att.get("items",[])])
    st,d=http("GET",f"https://api.revenuecat.com/v2/projects/{pid}/offerings?limit=100",key)
    for o in d.get("items",[]):
        st2,pkgs=http("GET",f"https://api.revenuecat.com/v2/projects/{pid}/offerings/{o['id']}/packages?limit=100",key)
        for pk in pkgs.get("items",[]):
            st3,att=http("GET",f"https://api.revenuecat.com/v2/projects/{pid}/packages/{pk['id']}/products?limit=100",key)
            refs=[((p.get("product") or p).get("app_id"),(p.get("product") or p).get("store_identifier") or p.get("product_id")) for p in att.get("items",[])]
            print(tag,"RC_PACKAGE",o.get("lookup_key"),pk.get("lookup_key"),refs)
print("MODE",MODE,"PKG",PKG,"sent_locales",len(SENT))
if MODE=="inspect":
    play_products("INSPECT"); play_listings("INSPECT"); apple_state("INSPECT"); rc_state("INSPECT")
elif MODE=="apply":
    prods=play_products("BEFORE"); play_apply(prods)
    aid,versions,ver_locs,iaps=apple_state("BEFORE")
    apple_apply(aid,versions,ver_locs,iaps)
    print("=== READBACK ===")
    play_products("READBACK"); listings,_=play_listings("READBACK")
    bad=[l["language"] for l in listings if SENT[l["language"]] not in (l.get("fullDescription") or "")]
    print("PLAY_READBACK_SENT_MISSING",bad); assert not bad
    apple_state("READBACK"); rc_state("READBACK")
elif MODE=="verify":
    play_products("VERIFY"); listings,_=play_listings("VERIFY")
    bad=[l["language"] for l in listings if SENT[l["language"]] not in (l.get("fullDescription") or "")]
    print("PLAY_VERIFY_SENT_MISSING",bad); assert not bad
    apple_state("VERIFY"); rc_state("VERIFY")
print("RESULT",MODE,"OK")
