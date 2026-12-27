import os, time, json, requests, jwt
key=os.environ["ASC_KEY_P8"].replace("\\n","\n")
tok=jwt.encode({"iss":os.environ["ASC_ISSUER_ID"],"iat":int(time.time()),"exp":int(time.time())+900,"aud":"appstoreconnect-v1"},key,algorithm="ES256",headers={"kid":os.environ["ASC_KEY_ID"],"typ":"JWT"})
H={"Authorization":"Bearer "+tok}
B="https://api.appstoreconnect.apple.com"
r=requests.get(B+"/v1/apps/6848823969/inAppPurchasesV2?limit=50",headers=H,timeout=60)
print("IAPS",r.status_code)
for iap in r.json().get("data",[]):
    pid=iap["attributes"].get("productId"); iid=iap["id"]
    r2=requests.get(f"{B}/v2/inAppPurchases/{iid}/iapPriceSchedule?include=manualPrices,automaticPrices,baseTerritory",headers=H,timeout=60)
    print("IAP",pid,iid,"schedule",r2.status_code)
    d=r2.json(); print("SCHED",pid,json.dumps(d)[:1500])
    for inc in d.get("included",[]):
        if inc["type"]=="inAppPurchasePrices":
            pp=(inc.get("relationships",{}).get("inAppPurchasePricePoint",{}).get("data") or {}).get("id")
            terr=(inc.get("relationships",{}).get("territory",{}).get("data") or {}).get("id")
            if terr in ("USA",None) and pp:
                r3=requests.get(f"{B}/v1/inAppPurchasePricePoints/{pp}",headers=H,timeout=60)
                print(" PRICE",pid,terr,r3.status_code,json.dumps(r3.json().get("data",{}).get("attributes",{}))[:300])
    # territories of version
r=requests.get(B+"/v1/appStoreVersions/ee530c2d-acf6-4f66-be6e-b759585fb252/appStoreVersionLocalizations?limit=10",headers=H,timeout=60)
print("LOCS",r.status_code,[x["attributes"].get("locale") for x in r.json().get("data",[])])
r=requests.get(B+"/v1/apps/6848823969/appAvailabilities?include=territoryAvailabilities&limit=200",headers=H,timeout=60)
print("AVAIL",r.status_code)
d=r.json()
tas=[x for x in d.get("included",[]) if x["type"]=="territoryAvailabilities"]
print("TERRITORIES total",len(tas),"available",sum(1 for x in tas if x["attributes"].get("available")))
