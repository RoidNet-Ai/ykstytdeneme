#!/usr/bin/env python3
import os, json
import requests
PKG="com.roidnet.bedtimestories"
from google.oauth2 import service_account
from google.auth.transport.requests import Request as GReq
creds=service_account.Credentials.from_service_account_info(json.loads(os.environ["PLAY_SA_JSON"]),
    scopes=["https://www.googleapis.com/auth/androidpublisher"])
creds.refresh(GReq()); h={"Authorization":f"Bearer {creds.token}"}
base=f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}"
rr=requests.get(base+"/oneTimeProducts?pageSize=50",headers=h,timeout=60)
print("PLAY oneTimeProducts",rr.status_code)
for p in rr.json().get("oneTimeProducts",[]):
    print("PLAY otp",p.get("productId"),"listings",[(l.get("languageCode"),l.get("title")) for l in p.get("listings",[])])
    for po in p.get("purchaseOptions",[]):
        regs=po.get("regionalPricingAndAvailabilityConfigs",[])
        us=[r for r in regs if r.get("regionCode")=="US"]
        print("PLAY otp option",po.get("purchaseOptionId"),po.get("state"),
              "regions",len(regs),"US",json.dumps(us)[:400],
              "newRegions",json.dumps(po.get("newRegionsConfig"))[:300])
print("PROBE4_DONE")
