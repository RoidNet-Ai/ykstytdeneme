#!/usr/bin/env python3
"""omar2-audit #103-106 fix, guarded to 4 worked com.roidnet.* apps only.
Play: disclosure realestate/security (en/ar/es), ekpss tr disclaimer translation
+ ar short + ar/tr product listings; asvab verify clean no write.
Explicit commit send (changesNotSentForReview=false) + independent read-back.
Apple checked in audit run: realestate/security WAITING_FOR_REVIEW (locked,
prepared text in tools/omar103_106_apple_prepared.md), ekpss tr clean.
No price/state changes. 429 hard stop via helper."""
import sys, json, copy, time, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http=R.http; PB="https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
ptok=R.play_token(); assert ptok
ALLOWED={"com.roidnet.realestateprep","com.roidnet.asvabprep","com.roidnet.securityplusprep","com.roidnet.ekpssprep"}

EN="Subscriptions renew automatically unless cancelled at least 24 hours before the period ends; manage or cancel in your store account. Lifetime is a one-time purchase and does not renew."
AR="الاشتراكات تتجدد تلقائيًا ما لم تُلغَ قبل 24 ساعة على الأقل من نهاية الفترة؛ أدرها أو ألغها من حساب المتجر. مدى الحياة شراء لمرة واحدة ولا يتجدد."
ES="Las suscripciones se renuevan automáticamente salvo cancelación al menos 24 horas antes del fin del período; gestiónalas o cancélalas en tu cuenta de la tienda. De por vida es una compra única y no se renueva."

def open_edit(pkg):
    assert pkg in ALLOWED
    for a in range(6):
        st,edit=http("POST",f"{PB}/{pkg}/edits",ptok,{})
        if st==200: return edit["id"]
        print("EDIT_RETRY",pkg,st,a,flush=True); time.sleep(10)
    raise AssertionError(edit)

def get_listings(pkg):
    eid=open_edit(pkg)
    st,det=http("GET",f"{PB}/{pkg}/edits/{eid}/details",ptok)
    assert det.get("contactEmail")=="info@roidnet.com",det
    print("DETAILS_OK",pkg,det.get("contactEmail"),det.get("contactPhone"),flush=True)
    st,tr=http("GET",f"{PB}/{pkg}/edits/{eid}/tracks",ptok)
    prod=[t for t in tr.get("tracks") or [] if t.get("track")=="production"]
    statuses=[r.get("status") for r in (prod[0].get("releases") or [])] if prod else []
    print("TRACK_BEFORE",pkg,statuses,flush=True)
    st,lst=http("GET",f"{PB}/{pkg}/edits/{eid}/listings",ptok); assert st==200,lst
    return eid,lst["listings"],statuses

def commit_send(pkg,eid):
    st,d=http("POST",f"{PB}/{pkg}/edits/{eid}:validate",ptok,{})
    print("VALIDATE",pkg,st,flush=True); assert st==200,json.dumps(d)[:800]
    for a in range(6):
        st,d=http("POST",f"{PB}/{pkg}/edits/{eid}:commit?changesNotSentForReview=false",ptok,{})
        print("COMMIT_SEND",pkg,st,a,flush=True)
        if st==200: return
        if st==429: raise AssertionError("429 hard stop")
        time.sleep(15)
    raise AssertionError(json.dumps(d)[:800])

def fix_listings(pkg, transform):
    eid,items,statuses=get_listings(pkg)
    assert statuses==["completed"],(pkg,statuses)
    new={}
    for it in items:
        lang=it["language"]; title=it.get("title"); short=it.get("shortDescription") or ""; full=it.get("fullDescription") or ""
        nshort,nfull=transform(lang,short,full)
        assert len(nshort)<=80 and len(nfull)<=4000,(pkg,lang,len(nshort),len(nfull))
        new[lang]=(title,nshort,nfull)
        if (nshort,nfull)!=(short,full):
            st,d=http("PUT",f"{PB}/{pkg}/edits/{eid}/listings/{lang}",ptok,
                      {"language":lang,"title":title,"shortDescription":nshort,"fullDescription":nfull})
            print("PUT",pkg,lang,st,"short",len(nshort),"full",len(nfull),flush=True); assert st==200,json.dumps(d,ensure_ascii=False)[:800]
        else:
            print("PUT_SKIP_UNCHANGED",pkg,lang,flush=True)
    commit_send(pkg,eid)
    eid2,items2,statuses2=get_listings(pkg)
    for it in items2:
        lang=it["language"]
        assert (it.get("title"),it.get("shortDescription") or "",it.get("fullDescription") or "")==new[lang],(pkg,lang)
        print("READBACK_OK",pkg,lang,"short",len(new[lang][1]),"full",len(new[lang][2]),flush=True)
    http("DELETE",f"{PB}/{pkg}/edits/{eid2}",ptok)
    return new

# ---- #104 asvab verify clean, no write ----
eid,items,_=get_listings("com.roidnet.asvabprep")
by={it["language"]:(it.get("fullDescription") or "") for it in items}
assert set(by)=={"en-US","ar","es-419"},set(by)
assert EN in by["en-US"] and AR in by["ar"] and ES in by["es-419"]
assert "https://www.officialasvab.com" in by["en-US"] and "https://www.officialasvab.com" in by["ar"] and "https://www.officialasvab.com" in by["es-419"]
assert "does not represent a government entity" in by["en-US"]
print("ASVAB_CLEAN_VERIFIED disclosure3 official3 disclaimer",flush=True)
http("DELETE",f"{PB}/com.roidnet.asvabprep/edits/{eid}",ptok)

# ---- #103 realestate ----
def real_transform(lang,short,full):
    assert lang=="en-US",lang
    if EN not in full:
        anchor="Free tier with ads; Pro (weekly, monthly, yearly or lifetime) unlocks unlimited mock exams and supports ongoing development."
        assert anchor in full
        full=full.replace(anchor,anchor+" "+EN)
    assert EN in full
    return short,full
fix_listings("com.roidnet.realestateprep",real_transform)
print("REALESTATE_FIX_OK",flush=True)

# ---- #105 securityplus ----
def sec_transform(lang,short,full):
    if lang=="en-US":
        if EN not in full:
            anchor="Pro unlocks the full question bank and all mock exams, and removes all ads."
            assert anchor in full
            full=full.replace(anchor,anchor+" "+EN)
            if len(full)>4000:
                # remove redundant duplicated practice-session block to fit disclosure
                m=re.search(r"\n[^\n]*Choose a practice session for the time you have\n.*?\n\n(?=[^\n]*Study in English)",full,re.S)
                assert m,"trim block not found"
                print("SEC_EN_TRIM",len(m.group(0)),flush=True)
                full=full[:m.start()]+"\n\n"+full[m.end():]
        assert EN in full
    elif lang=="ar":
        if AR not in full:
            anchor="النسخة الكاملة تفتح كل الأسئلة وكل الاختبارات، وتزيل جميع الإعلانات."
            assert anchor in full
            full=full.replace(anchor,anchor+" "+AR)
        assert AR in full
    elif lang=="es-ES":
        if ES not in full:
            anchor="Pro abre todo el banco de preguntas y todos los exámenes, y elimina todos los anuncios."
            assert anchor in full
            full=full.replace(anchor,anchor+" "+ES)
        assert ES in full
    else: raise AssertionError(lang)
    return short,full
fix_listings("com.roidnet.securityplusprep",sec_transform)
print("SECURITY_FIX_OK",flush=True)

# ---- #106 ekpss listings ----
NEW_AR_SHORT="تدرب على أسئلة EKPSS بالتركية مع شرح عربي واختبارات تجريبية وبطاقات"
assert len(NEW_AR_SHORT)<=80
def ek_transform(lang,short,full):
    if lang=="tr-TR":
        full=full.replace(
            "This app does not represent a government entity and is not affiliated with any government agency or exam authority.",
            "Bu uygulama bir devlet kurumunu temsil etmez ve herhangi bir devlet kurumuna veya sınav otoritesine bağlı değildir.")
        full=full.replace("Official source: https://www.osym.gov.tr","Resmî kaynak: https://www.osym.gov.tr")
        assert "does not represent a government entity" not in full
        assert "Official source:" not in full
        assert "Resmî kaynak: https://www.osym.gov.tr" in full
        assert "devlet kurumunu temsil etmez" in full
    elif lang=="ar":
        if len(short)<60:
            short=NEW_AR_SHORT
        assert len(short)>=60,(short,len(short))
    elif lang=="en-US":
        pass
    else: raise AssertionError(lang)
    return short,full
fix_listings("com.roidnet.ekpssprep",ek_transform)
print("EKPSS_LISTING_FIX_OK",flush=True)

# ---- #106 ekpss product listings ar/tr ----
NAMES={
 "pro_weekly":("Pro أسبوعي","Pro Haftalık"),
 "pro_monthly":("Pro شهري","Pro Aylık"),
 "pro_yearly":("Pro سنوي","Pro Yıllık"),
 "pro_yrdisc":("Pro سنوي - عرض خاص","Pro Yıllık (Özel Teklif)"),
 "pro_lifetime":("Pro مدى الحياة","Pro Ömür Boyu"),
 "pro_lifetime_discount":("Pro مدى الحياة - عرض خاص","Pro Ömür Boyu (Özel Teklif)"),
}
DESC_AR="يفتح كل المحتوى ويزيل جميع الإعلانات."
DESC_TR="Tüm içeriği açar ve tüm reklamları kaldırır."
pkg="com.roidnet.ekpssprep"
st,subs=http("GET",f"{PB}/{pkg}/subscriptions?pageSize=50",ptok); assert st==200,subs
for s in subs.get("subscriptions") or []:
    pid=s["productId"]; key=pid.rsplit(".",1)[-1]; assert key in NAMES,pid
    before_bp=copy.deepcopy(s.get("basePlans"))
    have={x["languageCode"]:x for x in s.get("listings") or []}
    print("PRODUCT_BEFORE",pid,sorted(have),flush=True)
    merged=list(s.get("listings") or [])
    changed=False
    for lang,title,desc in (("ar",NAMES[key][0],DESC_AR),("tr-TR",NAMES[key][1],DESC_TR)):
        if lang not in have:
            merged.append({"languageCode":lang,"title":title,"description":desc}); changed=True
        else:
            assert have[lang].get("title")==title,(pid,lang,have[lang])
    if changed:
        rv=(s.get("regionsVersion") or {}).get("version","2026/01")
        st,d=http("PATCH",f"{PB}/{pkg}/subscriptions/{pid}?updateMask=listings&regionsVersion.version={rv}",
                  ptok,{"productId":pid,"listings":merged})
        print("PRODUCT_PATCH",pid,st,flush=True); assert st==200,json.dumps(d,ensure_ascii=False)[:800]
    st,rb=http("GET",f"{PB}/{pkg}/subscriptions/{pid}",ptok); assert st==200,rb
    langs=sorted(x["languageCode"] for x in rb.get("listings") or [])
    print("PRODUCT_READBACK",pid,langs,flush=True)
    assert langs==["ar","en-US","tr-TR"],langs
    assert rb.get("basePlans")==before_bp,pid
st,otps=http("GET",f"{PB}/{pkg}/oneTimeProducts?pageSize=50",ptok); assert st==200,otps
for p in otps.get("oneTimeProducts") or []:
    pid=p["productId"]; key=pid.rsplit(".",1)[-1]; assert key in NAMES,pid
    before_po=copy.deepcopy(p.get("purchaseOptions"))
    have={x["languageCode"]:x for x in p.get("listings") or []}
    print("PRODUCT_BEFORE",pid,sorted(have),flush=True)
    merged=list(p.get("listings") or []); changed=False
    for lang,title,desc in (("ar",NAMES[key][0],DESC_AR),("tr-TR",NAMES[key][1],DESC_TR)):
        if lang not in have:
            merged.append({"languageCode":lang,"title":title,"description":desc}); changed=True
        else:
            assert have[lang].get("title")==title,(pid,lang,have[lang])
    if changed:
        p2=copy.deepcopy(p); p2["listings"]=merged
        st,d=http("POST",f"{PB}/{pkg}/oneTimeProducts:batchUpdate",ptok,
                  {"requests":[{"oneTimeProduct":p2,"updateMask":"listings","regionsVersion":p.get("regionsVersion"),"allowMissing":False}]})
        print("PRODUCT_BATCHUPDATE",pid,st,flush=True); assert st==200,json.dumps(d,ensure_ascii=False)[:800]
    st,allrb=http("GET",f"{PB}/{pkg}/oneTimeProducts?pageSize=50",ptok)
    rb=[x for x in allrb["oneTimeProducts"] if x["productId"]==pid][0]
    langs=sorted(x["languageCode"] for x in rb.get("listings") or [])
    print("PRODUCT_READBACK",pid,langs,flush=True)
    assert langs==["ar","en-US","tr-TR"],langs
    assert rb.get("purchaseOptions")==before_po,pid
print("EKPSS_PRODUCTS_FIX_OK FIX_OK",flush=True)
