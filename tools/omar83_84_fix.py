#!/usr/bin/env python3
"""omar2-audit #83/#84 + store phone unification. Exact packages only.
Rule (Muhammad 2026-12-30): store contact phone Turkish +905510185488;
Syrian number in-app only. Istanbul: official-source links + non-affiliation
in every listing, fix broken section, add tr-TR/ar listings.
Secretcodes: Arabic title hamza fix, add tr-TR listing. Explicit send +
independent read-back; production draft never sent for metadata."""
import sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import regional_prices_standard as R
http=R.http; PB="https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
ptok=R.play_token(); assert ptok
PHONE="+905510185488"
EN_DIS="\n\nOfficial information sources: Istanbul Airport https://www.istanbulairport.com and Şehir Hatları ferries https://sehirhatlari.istanbul . This app is not affiliated with Istanbul Airport, Şehir Hatları, Istanbul Metropolitan Municipality, or any official body. Always check official sources for current times."
ZH_DIS="\n\n官方信息来源：伊斯坦布尔机场 https://www.istanbulairport.com ，渡轮 https://sehirhatlari.istanbul 。本应用与伊斯坦布尔机场、Şehir Hatları、伊斯坦布尔市政府或任何官方机构无关。最新时间请以官方来源为准。"
TR_IST_FULL="""İstanbul'u kolayca keşfedin: havalimanı bilgileri, vapur hatları ve şehir rehberi tek uygulamada.

Neler var?
✅ İstanbul Havalimanı terminal ve kapı bilgileri
✅ Vapur hatları ve sefer saatleri
✅ Gezilecek yerler ve pratik ipuçları
✅ Akıllı asistanla sorularınıza cevaplar

Destek: info@roidnet.com

Resmî bilgi kaynakları: İstanbul Havalimanı https://www.istanbulairport.com ve Şehir Hatları https://sehirhatlari.istanbul . Bu uygulama İstanbul Havalimanı, Şehir Hatları, İstanbul Büyükşehir Belediyesi veya herhangi bir resmî kurumla bağlantılı değildir. Güncel saatler için resmî kaynakları kontrol edin.

Gizlilik: https://roidnet.com/links/app-privacy.html
Şartlar: https://roidnet.com/links/app-terms.html"""
AR_IST_FULL="""اكتشف إسطنبول بسهولة: معلومات المطار وخطوط العبّارات ودليل المدينة في تطبيق واحد.

ماذا ستجد؟
✅ معلومات صالات وبوابات مطار إسطنبول
✅ خطوط العبّارات ومواعيد الرحلات
✅ أماكن تستحق الزيارة ونصائح عملية
✅ مساعد ذكي يجيب عن أسئلتك

للدعم: info@roidnet.com

المصادر الرسمية للمعلومات: مطار إسطنبول https://www.istanbulairport.com وعبّارات Şehir Hatları https://sehirhatlari.istanbul . هذا التطبيق غير تابع لمطار إسطنبول ولا لشركة العبّارات ولا لبلدية إسطنبول الكبرى ولا لأي جهة رسمية. تحقق دائمًا من المصادر الرسمية للمواعيد الحالية.

سياسة الخصوصية: https://roidnet.com/links/app-privacy.html
الشروط والأحكام: https://roidnet.com/links/app-terms.html"""
TR_SEC_FULL="""Telefonunuz için arama kodları ve temel cihaz bilgileri tek yerde.

Neler var?
✅ Üreticilerin ve operatörlerin yayımladığı arama kodları listesi
✅ Cihazınız hakkında temel bilgiler
✅ Sade ve hızlı arama

Kodlar marka, model, Android sürümü ve operatöre göre değişir; bazı kodlar her cihazda çalışmayabilir. Bu uygulama gizli özellik açmaz, sistem ayarlarını değiştirmez ve telefonu hızlandırmaz.

Destek: info@roidnet.com

Bu uygulama Google, Samsung veya herhangi bir telefon üreticisi ya da operatörle bağlantılı değildir.

Gizlilik: https://roidnet.com/links/app-privacy.html
Şartlar: https://roidnet.com/links/app-terms.html"""
for t in (TR_IST_FULL,AR_IST_FULL,TR_SEC_FULL): assert len(t)<=4000

def open_edit(pkg):
    for a in range(6):
        st,e=http("POST",f"{PB}/{pkg}/edits",ptok,{})
        if st==200: return e["id"]
        print("EDIT_RETRY",pkg,st,a,flush=True); time.sleep(10)
    raise AssertionError((pkg,e))

def process(pkg,transform=None):
    eid=open_edit(pkg)
    st,det=http("GET",f"{PB}/{pkg}/edits/{eid}/details",ptok)
    print("DETAILS",pkg,st,det.get("contactEmail"),det.get("contactPhone"),flush=True)
    if det.get("contactEmail")!="info@roidnet.com":
        print("SKIP_EMAIL_GUARD",pkg,flush=True); http("DELETE",f"{PB}/{pkg}/edits/{eid}",ptok); return "skipped"
    changed=False
    if det.get("contactPhone")!=PHONE:
        body=dict(det); body["contactPhone"]=PHONE
        st,d=http("PATCH",f"{PB}/{pkg}/edits/{eid}/details",ptok,body)
        print("PATCH_PHONE",pkg,st,flush=True); assert st==200,d; changed=True
    if transform:
        st,lst=http("GET",f"{PB}/{pkg}/edits/{eid}/listings",ptok)
        items={x["language"]:x for x in (lst.get("listings") or [])}
        print("LANGS",pkg,sorted(items),flush=True)
        for lang,title,short,full in transform(items):
            st,d=http("PUT",f"{PB}/{pkg}/edits/{eid}/listings/{lang}",ptok,
                      {"language":lang,"title":title,"shortDescription":short,"fullDescription":full})
            print("PUT",pkg,lang,st,flush=True); assert st==200,(lang,d); changed=True
    if not changed:
        http("DELETE",f"{PB}/{pkg}/edits/{eid}",ptok); print("NOCHANGE",pkg,flush=True); return "nochange"
    st,tr=http("GET",f"{PB}/{pkg}/edits/{eid}/tracks",ptok)
    draft=any(t.get("track")=="production" and r.get("status")=="draft"
              for t in (tr.get("tracks") or []) for r in t.get("releases",[]))
    st,d=http("POST",f"{PB}/{pkg}/edits/{eid}:validate",ptok,{})
    print("VALIDATE",pkg,st,"draft",draft,flush=True); assert st==200,d
    st,d=http("POST",f"{PB}/{pkg}/edits/{eid}:commit?changesNotSentForReview={'true' if draft else 'false'}",ptok,{})
    if st==400 and "must not be set" in str(d):
        st,d=http("POST",f"{PB}/{pkg}/edits/{eid}:commit",ptok,{}); draft=False
    print("COMMIT",pkg,st,"not_sent",draft,flush=True); assert st==200,d
    eid2=open_edit(pkg)
    st,det2=http("GET",f"{PB}/{pkg}/edits/{eid2}/details",ptok)
    st,lst2=http("GET",f"{PB}/{pkg}/edits/{eid2}/listings",ptok)
    langs={x["language"]:x for x in (lst2.get("listings") or [])}
    print("READBACK",pkg,"phone",det2.get("contactPhone"),"langs",sorted(langs),flush=True)
    assert det2.get("contactPhone")==PHONE
    http("DELETE",f"{PB}/{pkg}/edits/{eid2}",ptok)
    return langs

def ist_transform(items):
    out=[]
    for lang,x in items.items():
        full=x.get("fullDescription") or ""
        full=full.replace("🔹 Istanbul Airport Map & Flight Info\nget personalized tips from the AI assistant.",
            "🔹 Istanbul Airport Map & Flight Info\nSee the airport map, terminals and gates, and check flight information before you travel.")
        if "istanbulairport.com" not in full:
            full=full.rstrip()+(ZH_DIS if lang=="zh-CN" else EN_DIS)
        assert len(full)<=4000,(lang,len(full))
        out.append((lang,x.get("title"),x.get("shortDescription"),full))
    if "tr-TR" not in items:
        out.append(("tr-TR","İstanbul Gezi Rehberi AI","Havalimanı, vapur saatleri ve İstanbul rehberi tek uygulamada",TR_IST_FULL))
    if "ar" not in items:
        out.append(("ar","دليل إسطنبول السياحي","المطار ومواعيد العبّارات ودليل إسطنبول في تطبيق واحد",AR_IST_FULL))
    return out

def sec_transform(items):
    out=[]
    ar=items.get("ar"); assert ar
    out.append(("ar","أكواد الهواتف ومعلومات الجهاز",ar.get("shortDescription"),ar.get("fullDescription")))
    if "tr-TR" not in items:
        out.append(("tr-TR","Gizli Kodlar & Cihaz Bilgisi","Arama kodları ve temel cihaz bilgileri tek yerde",TR_SEC_FULL))
    return out

langs=process("com.roidnet.Istanbul.Travel.Smart.Guide",ist_transform)
assert isinstance(langs,dict) and "tr-TR" in langs and "ar" in langs
assert all("istanbulairport.com" in (x.get("fullDescription") or "") for x in langs.values())
langs=process("com.roidnet.secretcodes.deviceinfo",sec_transform)
assert langs["ar"]["title"]=="أكواد الهواتف ومعلومات الجهاز" and "tr-TR" in langs
for pkg in ["com.roidnet.airesumebuilder.atscv","com.roidnet.phonewallpaper",
            "com.roidnet.pregnancytrackerdaybydaycalculator",
            "com.roidnet.masarif.MoneyManager.SpendingTracker"]:
    process(pkg)
print("FIX_OK",flush=True)
