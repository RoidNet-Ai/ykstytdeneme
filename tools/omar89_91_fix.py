#!/usr/bin/env python3
"""omar2-audit #87-#91 follow-up: title/short AI unification, subscription/ads disclosure, Fusha fixes. Exact packages, explicit send, read-back."""
import sys, time, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http=R.http; PB="https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
ptok=R.play_token(); assert ptok

def repl(text,pairs):
    for old,new in pairs:
        assert old in text, f"missing: {old[:70]}"
        text=text.replace(old,new)
    return text

SUB_EN="\n\nSubscription: An optional premium subscription is available for $1.99 per month or $14.99 per year (prices may vary by country). The subscription renews automatically unless you cancel it in Google Play before the renewal date. You can manage or cancel your subscription at any time in your Google Play account settings."
SUB_AR="\n\nالاشتراك: يتوفر اشتراك مميز اختياري بسعر 1.99 دولار شهريًا أو 14.99 دولار سنويًا، وقد تختلف الأسعار حسب البلد. يتجدد الاشتراك تلقائيًا ما لم تلغه في Google Play قبل موعد التجديد. يمكنك إدارة الاشتراك أو إلغاؤه في أي وقت من إعدادات حسابك في Google Play."

def fix_trans_en(lang,title,short,full):
    if lang=="ar":
        title=title.replace("ترجمة ai","ترجمة AI")
    else:
        title="Arabic English Translator | AI"
        full=repl(full,[("This language translator ai is designed","This AI language translator is designed")])
    return title,short,full

def fix_trans_tr(lang,title,short,full):
    if lang=="ar":
        title=title.replace("ترجمة ai","ترجمة AI")
        short=short.replace("ترجمة ai","ترجمة AI")
        full=full.replace("ترجمة ai","ترجمة AI")
        assert " ai" not in full and " ai" not in title
    else:
        title="Arapça Çeviri Uygulaması | AI"
        short=short.replace("arapça","Arapça")
        full=repl(full,[("Arapça çeviri uygulaması | Ai hızlı","Arapça çeviri uygulaması | AI hızlı"),
                        ("Tek dokunuşla kopyala, paylaş veya kaydet","Tek dokunuşla kopyala, paylaş veya favorilere kaydet")])
        assert "favori" in full
    return title,short,full

def fix_rose(lang,title,short,full):
    if lang=="ar":
        full=repl(full,[("خلفيات وردي رقيقة تناسب شاشات البنات","خلفيات وردية رقيقة تناسب شاشات الفتيات"),
                        ("صورخلفيات زهور","صور خلفيات زهور"),
                        ("صور زهور جميله","صور زهور جميلة")])
        full=full.replace("\n\n✉️ للدعم",SUB_AR+"\n\n✉️ للدعم")
        assert "اشتراك" in full
    else:
        full=repl(full,[("Simple, one-tap setup for both home and lock screens.",
                         "Simple, one-tap setup for both home and lock screens.\nOffline access: browse and set wallpapers without an internet connection.")])
        full=full.replace("\n\n✉️ For support",SUB_EN+"\n\n✉️ For support")
        assert "subscription" in full.lower() and "offline" in full.lower()
    return title,short,full

def fix_hearts(lang,title,short,full):
    if lang=="ar":
        short=short.replace("وكيوت","ولطيفة")
        full=repl(full,[("خلفيات قلوب كيوت","خلفيات قلوب لطيفة"),
                        ("خلفيات قلوب كول","خلفيات قلوب عصرية"),
                        ("خلفيات قلوب روعة جديدة","خلفيات قلوب رائعة جديدة"),
                        ("خلفيات قلوب بنفسجيه","خلفيات قلوب بنفسجية"),
                        ("اجمل الصور القلوب والورود","أجمل صور القلوب والورود"),
                        ("اجمل صور قلوب الحب","أجمل صور قلوب الحب"),
                        ("اجمل قلوب الحب","أجمل قلوب الحب"),
                        ("اجمل الصور قلوب وورود","أجمل صور القلوب والورود")])
        full=full.replace("\n\n💡 كيفية",SUB_AR+"\n\n💡 كيفية")
        assert "اشتراك" in full and "كيوت" not in full and "كول" not in full
    else:
        full=full.replace("\u2011","-")
        assert "\u2011" not in full
        full=full.replace("\n\n💡 How to Use",SUB_EN+"\n\n💡 How to Use")
        assert "subscription" in full.lower()
    return title,short,full

ADS={
 "ar":"\n\nالإعلانات: يعرض التطبيق إعلانات. يمكنك إزالتها بشراء واحد بسعر 0.49 دولار.",
 "en":"\n\nAds: This app shows ads. You can remove them with a one-time purchase of $0.49.",
 "tr":"\n\nReklamlar: Bu uygulama reklam gösterir. Reklamları 0.49 ABD doları tutarında tek seferlik bir satın alma ile kaldırabilirsiniz.",
 "da":"\n\nAnnoncer: Denne app viser annoncer. Du kan fjerne dem med et engangskøb på 0.49 USD.",
 "fr":"\n\nPublicités : cette application affiche des publicités. Vous pouvez les supprimer avec un achat unique de 0.49 USD.",
 "de":"\n\nWerbung: Diese App zeigt Werbung. Sie können sie mit einem einmaligen Kauf für 0.49 USD entfernen.",
 "hi":"\n\nविज्ञापन: यह ऐप विज्ञापन दिखाता है। आप 0.49 USD की एक बार की खरीद से उन्हें हटा सकते हैं।",
 "sv":"\n\nAnnonser: Den här appen visar annonser. Du kan ta bort dem med ett engångsköp på 0.49 USD.",
}
def fix_cars(lang,title,short,full):
    base=lang.split("-")[0]
    if lang=="ar":
        full=repl(full,[
         ("وخاصة سيارات حديثه منها","وخاصة السيارات الحديثة منها"),
         ("يمكنك البحث عن صور السيارات بسهولة وتحميل سيارات حلوه بنقرة واحدة","يمكنك البحث عن صور السيارات بسهولة وتحميل الخلفيات الجميلة بنقرة واحدة"),
         ("بسهولة ابحث عن سيارات تفحيط من خلال تطبيقنا","بسهولة، وابحث أيضًا عن خلفيات سيارات التفحيط في تطبيقنا"),
         ("هنا، راح تشوف مجموعة من صور السيارات الجميلة اللي تخليك مذهول","هنا ستشاهد مجموعة من صور السيارات الجميلة التي ستدهشك"),
         ("وحتى الكلاسيكيات اللي تذكرك بأيام زمان وكذلك سيارات سباق و سيارات تفحيط و سيارات اطفال و سيارات تفحيط هجوله و سيارات ثري دي","وحتى السيارات الكلاسيكية التي تذكرك بالماضي، إضافة إلى سيارات السباق والتفحيط وسيارات الأطفال والسيارات ثلاثية الأبعاد"),
         ("نحرص على توفير تجربة مستخدم سهلة ومريحة بأعلى مستوى ويصلح سيارات بدون نت","نحرص على توفير تجربة استخدام سهلة ومريحة بأعلى مستوى"),
         ("في المملكة، نعتز بروح المشاركة والتواصل","نعتز بروح المشاركة والتواصل"),
         ("راح تقدر تشارك اهتماماتك","ستتمكن من مشاركة اهتماماتك"),
         ("اختر الصورة اللي تبيها واضغط زر المشاركة عشان تسعد الناس اللي حواليك","اختر الصورة التي تعجبك واضغط زر المشاركة لإسعاد من حولك"),
         ("نعرف قد ايش تهوا السيارات","نعرف كم تحب السيارات"),
         ("اعط هاتفك لمعة جديدة مع أحلى الصور","امنح هاتفك لمعة جديدة مع أجمل الصور"),
         ("وماذا ايضاً","وماذا أيضًا"),
         ("واضافة صور سيارات جديدة","وإضافة صور سيارات جديدة"),
        ])
        assert "راح " not in full and "عشان" not in full and "في المملكة" not in full
    elif base=="en":
        title="Car Wallpapers: Photo App"
        full=repl(full,[("In the Kingdom, we take pride","We take pride")])
        import re as _re
        full=_re.sub(r"cars wallpapers hd 4k offline,\s*cars wallpapers hd 4k live","offline and live car wallpapers in HD 4K",full)
    elif lang=="tr-TR":
        full=repl(full,[("drifing arabaları","drift arabaları"),
                        ("Krallıkta, paylaşım","Paylaşım"),
                        ("Sorular ve sorular için","Sorularınız için")])
    elif lang=="de-DE":
        title="Beste Hintergrundbilder Autos"
        short=short.replace("beste hintergrundbilder autos","Beste Hintergrundbilder Autos")
    elif lang=="da-DK":
        title="Bilbaggrunde 4K: Biler"
        short=short.replace('Billæk: Bilbaggrunde 4K"','Bilbaggrunde 4K')
    elif base=="fr":
        title="Fonds d'écran de voiture"
        full=full.replace(" Choisissez parmi nos designs modernes et partagez-les facilement avec ceux que vous aimez.","")
        full=full.replace("Si vous avez des questions ou des demandes, n'hésitez pas à nous contacter par e-mail à l'adresse suivante : info@roidnet.com.","Contact : info@roidnet.com")
    if ADS[base].strip().split(":")[0] not in full:
        # insert before contact/privacy block if possible, else append
        full=full.rstrip()+ADS[base]+"\n"
    return title,short,full

# --- cars product listings localization first ---
PROD={
 "ar":("إزالة الإعلانات","شكرًا لدعمكم التطبيق. يزيل هذا الشراء الإعلانات ويمنحكم تجربة دون إعلانات."),
 "en-US":("Remove Ads","Thank you for supporting the app. This purchase removes ads for an ad-free experience."),
 "en-GB":("Remove Ads","Thank you for supporting the app. This purchase removes ads for an ad-free experience."),
 "en-AU":("Remove Ads","Thank you for supporting the app. This purchase removes ads for an ad-free experience."),
 "en-CA":("Remove Ads","Thank you for supporting the app. This purchase removes ads for an ad-free experience."),
 "en-IN":("Remove Ads","Thank you for supporting the app. This purchase removes ads for an ad-free experience."),
 "en-SG":("Remove Ads","Thank you for supporting the app. This purchase removes ads for an ad-free experience."),
 "en-ZA":("Remove Ads","Thank you for supporting the app. This purchase removes ads for an ad-free experience."),
 "tr-TR":("Reklamları Kaldır","Uygulamayı desteklediğiniz için teşekkürler. Bu satın alma reklamları kaldırır."),
 "da-DK":("Fjern annoncer","Tak for din støtte til appen. Dette køb fjerner annoncer."),
 "fr-FR":("Supprimer les publicités","Merci de soutenir l'application. Cet achat supprime les publicités."),
 "fr-CA":("Supprimer les publicités","Merci de soutenir l'application. Cet achat supprime les publicités."),
 "de-DE":("Werbung entfernen","Vielen Dank für Ihre Unterstützung der App. Dieser Kauf entfernt die Werbung."),
 "hi-IN":("विज्ञापन हटाएँ","ऐप का समर्थन करने के लिए धन्यवाद। यह खरीद विज्ञापन हटाती है।"),
 "sv-SE":("Ta bort annonser","Tack för att du stöder appen. Det här köpet tar bort annonser."),
}
pkg="com.roidnet.carswallpapers"
st,d=http("GET",f"{PB}/{pkg}/oneTimeProducts?pageSize=50",ptok)
assert st==200,d
prod=[p for p in d["oneTimeProducts"] if p["productId"]=="disable_ads"][0]
assert prod["purchaseOptions"][0]["state"]=="ACTIVE"
prod["listings"]=[{"languageCode":k,"title":v[0],"description":v[1]} for k,v in PROD.items()]
st,d=http("POST",f"{PB}/{pkg}/monetization/oneTimeProducts:batchUpdate",ptok,
          {"requests":[{"oneTimeProduct":prod,"updateMask":"listings","regionsVersion":{"version":"2025/03"}}]})
print("PRODUCT_BATCHUPDATE",st,json.dumps(d,ensure_ascii=False)[:800],flush=True)
st,d=http("GET",f"{PB}/{pkg}/oneTimeProducts?pageSize=50",ptok)
langs=sorted(x["languageCode"] for x in d["oneTimeProducts"][0]["listings"])
print("PRODUCT_LISTINGS_READBACK",langs,flush=True)
if langs!=sorted(PROD.keys()):
    st,iap=http("GET",f"{PB}/{pkg}/inappproducts/disable_ads",ptok)
    print("IAP_GET",st,json.dumps(iap,ensure_ascii=False)[:800],flush=True)
    if st==200:
        iap["listings"]={k:{"title":v[0],"description":v[1]} for k,v in PROD.items()}
        st,d=http("PUT",f"{PB}/{pkg}/inappproducts/disable_ads",ptok,iap)
        print("IAP_PUT",st,json.dumps(d,ensure_ascii=False)[:800],flush=True)
    st,d=http("GET",f"{PB}/{pkg}/oneTimeProducts?pageSize=50",ptok)
    print("PRODUCT_LISTINGS_READBACK2",sorted(x["languageCode"] for x in d["oneTimeProducts"][0]["listings"]),flush=True)

for pkg,fix in (("com.roidnet.carswallpapers",fix_cars),):
    def open_edit():
        for a in range(6):
            st,edit=http("POST",f"{PB}/{pkg}/edits",ptok,{})
            if st==200: return edit["id"]
            time.sleep(10)
        raise AssertionError(edit)
    eid=open_edit()
    st,det=http("GET",f"{PB}/{pkg}/edits/{eid}/details",ptok)
    assert det.get("contactEmail")=="info@roidnet.com",(pkg,det)
    st,lst=http("GET",f"{PB}/{pkg}/edits/{eid}/listings",ptok)
    new={}
    for it in lst.get("listings") or []:
        t,s,f=fix(it["language"],it.get("title") or "",it.get("shortDescription") or "",it.get("fullDescription") or "")
        assert len(t)<=30,(pkg,it["language"],t,len(t))
        assert len(s)<=80,(pkg,it["language"],s,len(s))
        assert len(f)<=4000,(pkg,it["language"],len(f))
        new[it["language"]]=(t,s,f)
        st,d=http("PUT",f"{PB}/{pkg}/edits/{eid}/listings/{it['language']}",ptok,
                  {"language":it["language"],"title":t,"shortDescription":s,"fullDescription":f})
        print(pkg,it["language"],"PUT",st,"title",t,flush=True); assert st==200,d
    st,d=http("POST",f"{PB}/{pkg}/edits/{eid}:validate",ptok,{}); print(pkg,"VALIDATE",st,flush=True); assert st==200,d
    for a in range(6):
        st,d=http("POST",f"{PB}/{pkg}/edits/{eid}:commit?changesNotSentForReview=false",ptok,{})
        print(pkg,"COMMIT_SEND",st,a,flush=True)
        if st==200: break
        time.sleep(15)
    assert st==200,d
    eid2=open_edit()
    st,lst2=http("GET",f"{PB}/{pkg}/edits/{eid2}/listings",ptok)
    for it in lst2.get("listings") or []:
        t,s,f=new[it["language"]]
        assert it.get("title")==t and it.get("shortDescription")==s and (it.get("fullDescription") or "")==f,(pkg,it["language"])
        print(pkg,it["language"],"READBACK_OK",flush=True)
    http("DELETE",f"{PB}/{pkg}/edits/{eid2}",ptok)
print("FIX_OK",flush=True)
