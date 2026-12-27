import os, time, json, requests, jwt
key=os.environ["ASC_KEY_P8"].replace("\\n","\n")
tok=jwt.encode({"iss":os.environ["ASC_ISSUER_ID"],"iat":int(time.time()),"exp":int(time.time())+900,"aud":"appstoreconnect-v1"},key,algorithm="ES256",headers={"kid":os.environ["ASC_KEY_ID"],"typ":"JWT"})
H={"Authorization":"Bearer "+tok}
B="https://api.appstoreconnect.apple.com"
r=requests.get(B+"/v1/apps/6848823969/inAppPurchasesV2?limit=50",headers=H,timeout=60)
for iap in r.json().get("data",[]):
    pid=iap["attributes"].get("productId"); iid=iap["id"]
    r2=requests.get(f"{B}/v1/inAppPurchasePriceSchedules/{iid}/manualPrices?include=inAppPurchasePricePoint,territory",headers=H,timeout=60)
    print("IAP",pid,"manual",r2.status_code,json.dumps(r2.json())[:1200],flush=True)
