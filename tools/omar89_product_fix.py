#!/usr/bin/env python3
"""omar2-audit #89 remainder: localize disable_ads product listings (15 langs).
Guarded: exact package/product, ACTIVE only, updateMask=listings only,
purchaseOptions compared before/after, independent read-back. No price change."""
import sys, json, copy
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http=R.http; PB="https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
ptok=R.play_token(); assert ptok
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
def get_prod():
    st,d=http("GET",f"{PB}/{pkg}/oneTimeProducts?pageSize=50",ptok)
    assert st==200,(st,d)
    return [p for p in d["oneTimeProducts"] if p["productId"]=="disable_ads"][0]
prod=get_prod()
assert prod["purchaseOptions"][0]["state"]=="ACTIVE", prod["purchaseOptions"]
before_po=copy.deepcopy(prod["purchaseOptions"])
print("BEFORE_LISTINGS",sorted(x["languageCode"] for x in prod.get("listings",[])),flush=True)
print("REGIONS_VERSION",prod.get("regionsVersion"),flush=True)
prod["listings"]=[{"languageCode":k,"title":v[0],"description":v[1]} for k,v in PROD.items()]
st,d=http("POST",f"{PB}/{pkg}/oneTimeProducts:batchUpdate",ptok,
          {"requests":[{"oneTimeProduct":prod,"updateMask":"listings",
                        "regionsVersion":prod.get("regionsVersion"),"allowMissing":False}]})
print("PRODUCT_BATCHUPDATE",st,json.dumps(d,ensure_ascii=False)[:1000],flush=True)
assert st==200,(st,d)
rb=get_prod()
langs=sorted(x["languageCode"] for x in rb.get("listings",[]))
print("PRODUCT_LISTINGS_READBACK",langs,flush=True)
assert langs==sorted(PROD.keys()),langs
for x in rb["listings"]:
    assert (x["title"],x["description"])==PROD[x["languageCode"]],x
assert rb["purchaseOptions"]==before_po,"purchaseOptions changed!"
assert rb["purchaseOptions"][0]["state"]=="ACTIVE"
print("RESULT ok listings=15 purchaseOptions_unchanged=1 state=ACTIVE",flush=True)
