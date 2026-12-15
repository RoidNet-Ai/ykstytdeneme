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
for path in ["/oneTimeProducts","/oneTimeProducts?pageSize=50"]:
    rr=requests.get(base+path,headers=h,timeout=60)
    print("PLAY GET",path,rr.status_code,rr.text[:3000])
# RC package detail
rh={"Authorization":f"Bearer {os.environ['REVENUECAT_DEV_KEY']}"}
rb="https://api.revenuecat.com/v2/projects/proj887309d9"
for path in ["/offerings/ofrng1ad60e619f/packages/pkge12f339e866",
             "/products/prod1b925446b3"]:
    rr=requests.get(rb+path,headers=rh,timeout=60)
    print("RC GET",path,rr.status_code,rr.text[:1500])
print("PROBE3_DONE")
