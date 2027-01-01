#!/usr/bin/env python3
"""omar2-audit #98/#99: verify live; fix freelancecontracts Play disclosure + name all 27; anxiety verify clean."""
import sys, json, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http=R.http; PB="https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
ptok=R.play_token(); assert ptok

def open_edit(pkg):
    for a in range(6):
        st,edit=http("POST",f"{PB}/{pkg}/edits",ptok,{})
        if st==200: return edit["id"]
        time.sleep(10)
    raise AssertionError(edit)

def products(pkg):
    st,subs=http("GET",f"{PB}/{pkg}/subscriptions?pageSize=50",ptok)
    print("SUBS",pkg,st,flush=True)
    out={}
    for s in (subs.get("subscriptions") or []) if isinstance(subs,dict) else []:
        us=None; state=None
        for bp in s.get("basePlans") or []:
            state=bp.get("state")
            for rc in bp.get("regionalConfigs") or []:
                if rc.get("regionCode")=="US":
                    p=rc["price"]; us=int(p.get("units",0))+int(p.get("nanos",0))/1e9
        out[s["productId"]]=(state,us); print("SUB",pkg,s["productId"],state,us,flush=True)
    st,otps=http("GET",f"{PB}/{pkg}/oneTimeProducts?pageSize=50",ptok)
    print("OTPS",pkg,st,flush=True); assert st==200,otps
    for p in otps.get("oneTimeProducts") or []:
        print("OTP",pkg,p["productId"],[x.get("languageCode") for x in p.get("listings") or []],flush=True)
    return out

def listings(pkg):
    eid=open_edit(pkg)
    st,det=http("GET",f"{PB}/{pkg}/edits/{eid}/details",ptok)
    assert det.get("contactEmail")=="info@roidnet.com",det
    st,lst=http("GET",f"{PB}/{pkg}/edits/{eid}/listings",ptok); assert st==200,lst
    for it in lst["listings"]:
        full=it.get("fullDescription") or ""
        print("LISTING",pkg,it["language"],repr(it.get("title")),len(full),
              "subscription",full.lower().count("subscription"),"renew",full.lower().count("renew"),
              "اشتراك",full.count("اشتراك"),"تجديد",full.count("تجديد"),flush=True)
    return eid,lst["listings"]

# anxiety #99 verify clean, no write
asubs=products("com.roidnet.anxietytoolkit")
assert not asubs, asubs
eid,al=listings("com.roidnet.anxietytoolkit")
http("DELETE",f"{PB}/com.roidnet.anxietytoolkit/edits/{eid}",ptok)
print("ANXIETY_CLEAN_VERIFIED",flush=True)

# freelance #98
fsubs=products("com.roidnet.freelancecontracts")
assert fsubs.get("pro_yearly")==("ACTIVE",19.99),fsubs
assert fsubs.get("pro_yearly_discount")==("ACTIVE",9.99),fsubs
pkg="com.roidnet.freelancecontracts"
eid,items=listings(pkg)
new={}
for it in items:
    lang=it["language"]; full=it.get("fullDescription") or ""
    if lang=="en-US":
        if "model release, accessibility audit, and account handover" not in full:
            old="and a one-page change order that stops free extra work."
            assert old in full; full=full.replace(old,"a one-page change order that stops free extra work, model release, accessibility audit, and account handover.")
        if "yearly subscription (19.99 USD/year" not in full:
            old="Pro opens the full library and removes all ads."
            assert old in full
            full=full.replace(old,old+" Pro is available as a yearly subscription (19.99 USD/year; a discounted yearly offer may be shown at 9.99 USD/year) that renews automatically until cancelled in your store account settings, or as a one-time lifetime purchase (49.99 USD; discounted 29.99 USD) that does not renew. Prices may vary by country; the store shows your local price before you pay.")
        assert "subscription" in full.lower() and "renews automatically" in full
    elif lang=="ar":
        if "تسليم الحسابات" not in full:
            old="وأمر تغيير من صفحة واحدة يوقف العمل الإضافي المجاني."
            assert old in full; full=full.replace(old,"وأمر تغيير من صفحة واحدة يوقف العمل الإضافي المجاني، وإقرار استخدام صورة أو صوت، وتدقيق إمكانية الوصول، وتسليم الحسابات.")
        if "اشتراك سنوي" not in full:
            old="ويفتح Pro المكتبة كاملة ويزيل جميع الإعلانات."
            assert old in full
            full=full.replace(old,old+" ويتوفر Pro باشتراك سنوي (19.99 دولارًا في السنة، وقد يظهر عرض سنوي مخفض بسعر 9.99 دولارًا في السنة) يتجدد تلقائيًا حتى تلغيه من إعدادات حسابك في المتجر، أو بدفعة واحدة مدى الحياة (49.99 دولارًا، والمخفضة 29.99 دولارًا) لا تتجدد. وقد تختلف الأسعار حسب البلد، ويعرض المتجر سعرك المحلي قبل الدفع.")
        assert "اشتراك سنوي" in full and "يتجدد تلقائيًا" in full
    else: raise AssertionError(lang)
    assert len(full)<=4000,(lang,len(full))
    new[lang]=full
    st,d=http("PUT",f"{PB}/{pkg}/edits/{eid}/listings/{lang}",ptok,
              {"language":lang,"title":it.get("title"),"shortDescription":it.get("shortDescription"),"fullDescription":full})
    print("PUT",lang,st,len(full),flush=True); assert st==200,d
st,d=http("POST",f"{PB}/{pkg}/edits/{eid}:validate",ptok,{}); print("VALIDATE",st,flush=True); assert st==200,d
for a in range(6):
    st,d=http("POST",f"{PB}/{pkg}/edits/{eid}:commit?changesNotSentForReview=false",ptok,{})
    print("COMMIT_SEND",st,a,flush=True)
    if st==200: break
    time.sleep(15)
assert st==200,d
eid2,items2=listings(pkg)
for it in items2: assert (it.get("fullDescription") or "")==new[it["language"]],it["language"]
http("DELETE",f"{PB}/{pkg}/edits/{eid2}",ptok)
print("FREELANCE_READBACK_OK FIX_OK",flush=True)
